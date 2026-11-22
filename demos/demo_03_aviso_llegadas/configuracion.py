"""Capa: integración. Lee de CSV lo que la herramienta necesita y no es del ERP.

- `familias.csv`: mínimo por familia (configuración de la herramienta).
- `calendario.csv`: sábados abiertos y festivos (D-038). Las horas de cierre son las de `Calendario`.
- `herramienta.csv`: desde cuándo avisa la herramienta.
- `respuestas.csv`: lo que ha contestado la tienda, una fila por variante. En la Fase 3 lo guardará la web app.
"""

import csv
from datetime import date, datetime
from pathlib import Path

from comun.modelo import ModeloInmutable
from demos.demo_03_aviso_llegadas.modelo import Calendario, LineaPeticion, Respuesta, RespuestaTienda

SEPARADOR = ";"
TIPOS_DE_DIA = {"sabado_abierto", "festivo"}


class Configuracion(ModeloInmutable):
    minimos: dict[str, int]
    calendario: Calendario
    puesta_en_marcha: datetime


def _filas(ruta: Path) -> list[dict[str, str]]:
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        return list(csv.DictReader(archivo, delimiter=SEPARADOR))


def _leer_minimos(ruta: Path) -> dict[str, int]:
    minimos = {}
    for fila in _filas(ruta):
        try:
            minimos[fila["familia"]] = int(fila["minimo"])
        except ValueError as error:
            raise ValueError(f"El mínimo de {fila['familia']} no es un número entero: «{fila['minimo']}»") from error
    return minimos


def _leer_calendario(ruta: Path) -> Calendario:
    dias: dict[str, set[date]] = {tipo: set() for tipo in TIPOS_DE_DIA}
    for fila in _filas(ruta):
        if fila["tipo"] not in TIPOS_DE_DIA:
            raise ValueError(f"Tipo de día desconocido en el calendario: «{fila['tipo']}»")
        dias[fila["tipo"]].add(date.fromisoformat(fila["fecha"]))
    return Calendario(sabados_abiertos=frozenset(dias["sabado_abierto"]), festivos=frozenset(dias["festivo"]))


def _leer_puesta_en_marcha(ruta: Path) -> datetime:
    valores = {f["clave"]: f["valor"] for f in _filas(ruta)}
    return datetime.fromisoformat(valores["puesta_en_marcha"])


def leer(carpeta: Path) -> Configuracion:
    return Configuracion(
        minimos=_leer_minimos(carpeta / "familias.csv"),
        calendario=_leer_calendario(carpeta / "calendario.csv"),
        puesta_en_marcha=_leer_puesta_en_marcha(carpeta / "herramienta.csv"),
    )


def leer_respuestas(ruta: Path) -> tuple[tuple[str, RespuestaTienda], ...]:
    """Modelo y respuesta. Las filas seguidas con la misma hora, modelo y respuesta son una sola respuesta."""
    grupos: list[tuple[tuple[str, str, str], list[dict[str, str]]]] = []
    for fila in _filas(ruta):
        clave = (fila["fecha"], fila["modelo"], fila["respuesta"])
        if grupos and grupos[-1][0] == clave:
            grupos[-1][1].append(fila)
        else:
            grupos.append((clave, [fila]))
    return tuple(
        (
            modelo,
            RespuestaTienda(
                respuesta=Respuesta(respuesta),
                fecha=datetime.fromisoformat(fecha),
                variantes=tuple(f["ref_interna"] for f in filas),
                lineas=tuple(
                    LineaPeticion(ref_interna=f["ref_interna"], cantidad=f["cantidad"])
                    for f in filas
                    if respuesta == Respuesta.LO_PIDO
                ),
            ),
        )
        for (fecha, modelo, respuesta), filas in grupos
    )
