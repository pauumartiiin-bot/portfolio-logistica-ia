"""Capa: integración. Registro local de la PDA en SQLite: lo único que guarda la web app.

Guarda las respuestas de la tienda, las listas marcadas como bajadas, lo contado en cada hoja de negativos y algún
ajuste (la hora de la demo). Los avisos y los veredictos no se guardan: se recalculan con las reglas (D-039). Nada
de esto va al ERP (regla 3).

Las tablas, con SQL escrito a mano para ver qué pasa:
- `respuestas`: una fila por respuesta (hora, modelo, tipo).
- `lineas_respuesta`: una fila por variante respondida; `cantidad` solo si es «lo pido». Es la relación de
  cabecera y líneas, como un pedido y sus líneas en el ERP.
- `conteos`: una fila por artículo y zona contada; una zona sin fila es que no se ha escrito nada, que no es 0.
- `recuentos_terminados`: una fila por hoja cerrada. La hoja se identifica por su nombre y su exportación: la
  de «Cascos» del mes que viene es otra.
- `bajadas` y `ajustes`: lo demás.
Todas las consultas van con parámetros (`?`): un dato nunca se ejecuta como SQL.
"""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

from demos.demo_03_aviso_llegadas.modelo import LineaPeticion, Respuesta, RespuestaTienda

ESQUEMA = """
CREATE TABLE IF NOT EXISTS respuestas (
    id INTEGER PRIMARY KEY,
    fecha TEXT NOT NULL,
    modelo TEXT NOT NULL,
    respuesta TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS lineas_respuesta (
    respuesta_id INTEGER NOT NULL REFERENCES respuestas(id) ON DELETE CASCADE,
    posicion INTEGER NOT NULL,
    ref_interna TEXT NOT NULL,
    cantidad INTEGER,
    PRIMARY KEY (respuesta_id, posicion)
);
CREATE TABLE IF NOT EXISTS bajadas (
    dia TEXT NOT NULL,
    familia TEXT NOT NULL,
    marcada TEXT NOT NULL,
    PRIMARY KEY (dia, familia)
);
CREATE TABLE IF NOT EXISTS conteos (
    hoja TEXT NOT NULL,
    exportada TEXT NOT NULL,
    codigo TEXT NOT NULL,
    zona TEXT NOT NULL,
    cantidad INTEGER NOT NULL CHECK (cantidad >= 0),
    fecha TEXT NOT NULL,
    PRIMARY KEY (hoja, exportada, codigo, zona)
);
CREATE TABLE IF NOT EXISTS recuentos_terminados (
    hoja TEXT NOT NULL,
    exportada TEXT NOT NULL,
    fecha TEXT NOT NULL,
    PRIMARY KEY (hoja, exportada)
);
CREATE TABLE IF NOT EXISTS ajustes (
    clave TEXT PRIMARY KEY,
    valor TEXT NOT NULL
);
"""


class Registro:
    def __init__(self, ruta: Path) -> None:
        self._ruta = ruta
        ruta.parent.mkdir(parents=True, exist_ok=True)
        with self._conexion() as conexion:
            conexion.executescript(ESQUEMA)

    @contextmanager
    def _conexion(self) -> Iterator[sqlite3.Connection]:
        """Una conexión por operación: confirma si todo va bien y deshace si algo falla (una transacción)."""
        conexion = sqlite3.connect(self._ruta)
        try:
            conexion.execute("PRAGMA foreign_keys = ON")
            with conexion:
                yield conexion
        finally:
            conexion.close()

    def _insertar_lineas(self, conexion: sqlite3.Connection, respuesta_id: int, respuesta: RespuestaTienda) -> None:
        cantidades = {l.ref_interna: l.cantidad for l in respuesta.lineas}
        conexion.executemany(
            "INSERT INTO lineas_respuesta (respuesta_id, posicion, ref_interna, cantidad) VALUES (?, ?, ?, ?)",
            [(respuesta_id, n, ref, cantidades.get(ref)) for n, ref in enumerate(respuesta.variantes)],
        )

    def guardar_respuesta(self, modelo: str, respuesta: RespuestaTienda) -> None:
        """Cabecera y líneas en la misma transacción: o se guarda todo o nada."""
        with self._conexion() as conexion:
            cursor = conexion.execute(
                "INSERT INTO respuestas (fecha, modelo, respuesta) VALUES (?, ?, ?)",
                (respuesta.fecha.isoformat(), modelo, respuesta.respuesta.value),
            )
            self._insertar_lineas(conexion, cursor.lastrowid, respuesta)

    def respuestas(self) -> tuple[tuple[str, RespuestaTienda], ...]:
        """Modelo y respuesta, en orden de hora y, a la misma hora, de llegada."""
        with self._conexion() as conexion:
            cabeceras = conexion.execute("SELECT id, fecha, modelo, respuesta FROM respuestas ORDER BY fecha, id").fetchall()
            lineas = conexion.execute(
                "SELECT respuesta_id, ref_interna, cantidad FROM lineas_respuesta ORDER BY respuesta_id, posicion"
            ).fetchall()
        por_respuesta: dict[int, list[tuple[str, int | None]]] = {}
        for respuesta_id, ref, cantidad in lineas:
            por_respuesta.setdefault(respuesta_id, []).append((ref, cantidad))
        return tuple(
            (
                modelo,
                RespuestaTienda(
                    respuesta=Respuesta(tipo),
                    fecha=datetime.fromisoformat(fecha),
                    variantes=tuple(ref for ref, _ in por_respuesta.get(id_, [])),
                    lineas=tuple(
                        LineaPeticion(ref_interna=ref, cantidad=cantidad)
                        for ref, cantidad in por_respuesta.get(id_, [])
                        if cantidad is not None
                    ),
                ),
            )
            for id_, fecha, modelo, tipo in cabeceras
        )

    def marcar_bajada(self, dia: date, familia: str, momento: datetime) -> None:
        with self._conexion() as conexion:
            conexion.execute(
                "INSERT OR REPLACE INTO bajadas (dia, familia, marcada) VALUES (?, ?, ?)",
                (dia.isoformat(), familia, momento.isoformat()),
            )

    def bajadas_marcadas(self) -> dict[tuple[date, str], datetime]:
        with self._conexion() as conexion:
            filas = conexion.execute("SELECT dia, familia, marcada FROM bajadas").fetchall()
        return {(date.fromisoformat(d), f): datetime.fromisoformat(m) for d, f, m in filas}

    def guardar_conteo(
        self, hoja: str, exportada: datetime, codigo: str, momento: datetime, cantidades: dict[str, int]
    ) -> None:
        """Sustituye lo contado del artículo, en una transacción. Sin cantidades, queda sin contar."""
        with self._conexion() as conexion:
            conexion.execute(
                "DELETE FROM conteos WHERE hoja = ? AND exportada = ? AND codigo = ?", (hoja, exportada.isoformat(), codigo)
            )
            conexion.executemany(
                "INSERT INTO conteos (hoja, exportada, codigo, zona, cantidad, fecha) VALUES (?, ?, ?, ?, ?, ?)",
                [(hoja, exportada.isoformat(), codigo, z, n, momento.isoformat()) for z, n in cantidades.items()],
            )

    def conteos(self, hoja: str, exportada: datetime) -> dict[str, tuple[datetime, dict[str, int]]]:
        """Por artículo: cuándo se contó y cuánto hay en cada zona escrita."""
        with self._conexion() as conexion:
            filas = conexion.execute(
                "SELECT codigo, zona, cantidad, fecha FROM conteos WHERE hoja = ? AND exportada = ?",
                (hoja, exportada.isoformat()),
            ).fetchall()
        resultado: dict[str, tuple[datetime, dict[str, int]]] = {}
        for codigo, zona, cantidad, fecha in filas:
            resultado.setdefault(codigo, (datetime.fromisoformat(fecha), {}))[1][zona] = cantidad
        return resultado

    def ultimo_conteo(self) -> datetime | None:
        with self._conexion() as conexion:
            fecha = conexion.execute("SELECT MAX(fecha) FROM conteos").fetchone()[0]
        return datetime.fromisoformat(fecha) if fecha else None

    def terminar_recuento(self, hoja: str, exportada: datetime, momento: datetime) -> None:
        with self._conexion() as conexion:
            conexion.execute(
                "INSERT INTO recuentos_terminados (hoja, exportada, fecha) VALUES (?, ?, ?)",
                (hoja, exportada.isoformat(), momento.isoformat()),
            )

    def recuentos_terminados(self) -> dict[tuple[str, datetime], datetime]:
        with self._conexion() as conexion:
            filas = conexion.execute("SELECT hoja, exportada, fecha FROM recuentos_terminados").fetchall()
        return {(h, datetime.fromisoformat(e)): datetime.fromisoformat(f) for h, e, f in filas}

    def leer_ajuste(self, clave: str) -> str | None:
        with self._conexion() as conexion:
            fila = conexion.execute("SELECT valor FROM ajustes WHERE clave = ?", (clave,)).fetchone()
        return fila[0] if fila else None

    def guardar_ajuste(self, clave: str, valor: str) -> None:
        with self._conexion() as conexion:
            conexion.execute("INSERT OR REPLACE INTO ajustes (clave, valor) VALUES (?, ?)", (clave, valor))

    def reiniciar(self) -> None:
        """Solo para la demo: deja la base como recién creada."""
        with self._conexion() as conexion:
            conexion.executescript(
                "DELETE FROM lineas_respuesta; DELETE FROM respuestas; DELETE FROM bajadas; DELETE FROM conteos; "
                "DELETE FROM recuentos_terminados; DELETE FROM ajustes;"
            )
