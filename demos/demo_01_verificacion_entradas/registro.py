"""Capa: lógica. Registro de las decisiones de la persona: un archivo local, una línea JSON por decisión.

La herramienta nunca escribe en el ERP (regla 3): la decisión se guarda aquí, y lo que haya que hacer en Odoo
lo hace la persona. La carpeta `registros/` está fuera de Git porque son datos de uso, no código.
"""

from datetime import datetime
from pathlib import Path

from pydantic import ValidationError

from comun.modelo import Decision, ModeloInmutable

ARCHIVO_REGISTRO = Path(__file__).parents[2] / "registros" / "decisiones.jsonl"


class RegistroDecision(ModeloInmutable):
    momento: datetime
    fuente: str | None = None
    pedido: str | None = None
    entrada: str | None = None
    albaran: str | None = None
    comparacion: str
    tipo: str
    linea: str
    decision: Decision


def guardar(registro: RegistroDecision, ruta: Path | None = None) -> None:
    """Añade la decisión al final; nunca reescribe las anteriores."""
    ruta = ruta or ARCHIVO_REGISTRO
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("a", encoding="utf-8") as archivo:
        archivo.write(registro.model_dump_json() + "\n")


def leer_con_avisos(ruta: Path | None = None) -> tuple[tuple[RegistroDecision, ...], int]:
    """Devuelve las decisiones legibles y cuántas líneas no se han podido leer (cortadas o editadas a mano)."""
    ruta = ruta or ARCHIVO_REGISTRO
    if not ruta.exists():
        return (), 0
    registros, ilegibles = [], 0
    with ruta.open(encoding="utf-8") as archivo:
        for linea in (l for l in archivo if l.strip()):
            try:
                registros.append(RegistroDecision.model_validate_json(linea))
            except ValidationError:
                ilegibles += 1
    return tuple(registros), ilegibles


def leer(ruta: Path | None = None) -> tuple[RegistroDecision, ...]:
    return leer_con_avisos(ruta)[0]
