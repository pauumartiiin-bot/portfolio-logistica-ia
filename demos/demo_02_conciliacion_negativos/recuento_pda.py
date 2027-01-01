"""Capa: integración. Lee de la base local de la PDA (`app_pda`) el recuento terminado de una hoja de negativos.

Abre el archivo SQLite en solo lectura: ni lo crea ni lo cambia. Un recuento a medias no se devuelve, para que la
oficina no valide algo sin acabar. La PDA y la oficina tienen que estar en el mismo ordenador.
"""

import os
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from pydantic import NaiveDatetime

from comun.modelo import HojaNegativos, ModeloInmutable

ARCHIVO_PDA = Path(__file__).parents[2] / "app_pda" / "datos" / "pda.sqlite3"
VARIABLE_BASE_PDA = "PDA_BASE_DATOS"
"""La misma variable con la que se le dice a la PDA dónde guardar."""
TABLAS = {"conteos", "recuentos_terminados"}


class ErrorBasePda(RuntimeError):
    """La base de la PDA existe, pero no se puede leer."""


class RecuentoPda(ModeloInmutable):
    terminado: NaiveDatetime
    fecha: NaiveDatetime
    """La del último número guardado en la PDA."""
    cantidades: dict[str, dict[str, int]]
    """Por artículo y zona. Una zona que no está es que se dejó vacía, que no es 0."""


def leer(hoja: HojaNegativos, ruta: Path | None = None) -> RecuentoPda | None:
    """`None` si la PDA no se ha usado nunca o si esa hoja no está terminada."""
    ruta = ruta or Path(os.getenv(VARIABLE_BASE_PDA, str(ARCHIVO_PDA)))
    if not ruta.exists():
        return None
    clave = (hoja.nombre, hoja.fecha_exportacion.isoformat())
    try:
        with closing(sqlite3.connect(f"{ruta.resolve().as_uri()}?mode=ro", uri=True)) as conexion:
            conexion.execute("BEGIN")  # las consultas ven la misma foto, aunque la PDA guarde entre medias
            tablas = {nombre for (nombre,) in conexion.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
            if not TABLAS <= tablas:
                return None  # una PDA de antes del módulo «Recuento»
            terminado = conexion.execute(
                "SELECT fecha FROM recuentos_terminados WHERE hoja = ? AND exportada = ?", clave
            ).fetchone()
            filas = conexion.execute(
                "SELECT codigo, zona, cantidad, fecha FROM conteos WHERE hoja = ? AND exportada = ?", clave
            ).fetchall()
    except sqlite3.Error as error:
        raise ErrorBasePda(str(error)) from error
    if terminado is None or not filas:
        return None
    cantidades: dict[str, dict[str, int]] = {}
    for codigo, zona, cantidad, _ in filas:
        cantidades.setdefault(codigo, {})[zona] = cantidad
    return RecuentoPda(
        terminado=datetime.fromisoformat(terminado[0]),
        fecha=max(datetime.fromisoformat(fecha) for *_, fecha in filas),
        cantidades=cantidades,
    )
