"""Capa: lógica. La hora de la PDA: la real o, en modo demo, una simulada para recorrer la semana del escenario.

La hora simulada se guarda en el registro, así el móvil y el ordenador ven la misma.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

from app_pda.registro import Registro
from comun.adaptadores.odoo_adapter import ZONA_DE_LA_TIENDA

CLAVE = "reloj_simulado"


class RelojAtras(ValueError):
    """No se puede volver a una hora anterior a algo ya guardado: se habría contestado o contado antes de tiempo."""


class Reloj:
    def __init__(self, registro: Registro, modo_demo: bool, inicio_demo: datetime) -> None:
        self._registro = registro
        self.modo_demo = modo_demo
        self._inicio_demo = inicio_demo

    def ahora(self) -> datetime:
        if not self.modo_demo:
            # La hora de la tienda, aunque el ordenador esté en otra zona: las del ERP se leen en la de la tienda
            return datetime.now(ZoneInfo(ZONA_DE_LA_TIENDA)).replace(tzinfo=None, microsecond=0)
        guardado = self._registro.leer_ajuste(CLAVE)
        return datetime.fromisoformat(guardado) if guardado else self._inicio_demo

    def poner(self, momento: datetime) -> None:
        if not self.modo_demo:
            raise ValueError("La hora solo se puede cambiar en modo demo")
        if momento.tzinfo is not None:
            raise ValueError("La hora de la demo va sin zona horaria, como las del ERP")
        respuestas = self._registro.respuestas()
        if respuestas and momento < respuestas[-1][1].fecha:
            raise RelojAtras(
                f"Ya hay una respuesta del {respuestas[-1][1].fecha:%d/%m %H:%M}: para volver atrás, reinicia la demo."
            )
        conteo = self._registro.ultimo_conteo()
        if conteo is not None and momento < conteo:
            raise RelojAtras(f"Ya hay un recuento del {conteo:%d/%m %H:%M}: para volver atrás, reinicia la demo.")
        self._registro.guardar_ajuste(CLAVE, momento.replace(second=0, microsecond=0).isoformat())
