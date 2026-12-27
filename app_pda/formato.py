"""Capa: diseño. Fechas y textos en español para las pantallas, sin depender del idioma del sistema."""

from datetime import date, datetime

from comun.modelo import Gravedad
from demos.demo_02_conciliacion_negativos.conciliacion import Accion, Veredicto
from demos.demo_03_aviso_llegadas.bajada import Bajada, MomentoBajada
from demos.demo_03_aviso_llegadas.modelo import Respuesta, TipoAviso

DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
TIPOS = {TipoAviso.NUEVO: "Nuevo", TipoAviso.VARIANTE_NUEVA: "Variante nueva", TipoAviso.REPOSICION: "Reposición"}
RESPUESTAS = {Respuesta.LO_PIDO: "Pedido", Respuesta.YA_LO_TENGO: "Ya lo tiene", Respuesta.NO_LO_QUIERO: "No lo quiere"}
VEREDICTOS = {
    Veredicto.EXPLICADO: "Explicado",
    Veredicto.PARCIAL: "Parcialmente explicado",
    Veredicto.PATRON_CONOCIDO: "Patrón conocido",
    Veredicto.SIN_EXPLICAR: "Sin explicar",
    Veredicto.YA_RESUELTO: "Ya resuelto",
    Veredicto.RECUENTO_DUDOSO: "Recuento dudoso",
    Veredicto.SIN_CONTAR: "Sin contar",
    Veredicto.CODIGO_DESCONOCIDO: "Código desconocido",
}
ACCIONES = {
    Accion.DAR_ENTRADA: "Dar entrada a lo pendiente",
    Accion.RECIBIR_TRASPASO: "Recibir el traspaso",
    Accion.REGISTRAR_DEVOLUCION: "Registrar la devolución",
    Accion.REGISTRAR_SALIDA: "Registrar la salida",
    Accion.REVISAR_VARIANTE: "Revisar la talla o el color",
    Accion.INVESTIGAR: "Investigar y, si no aparece, proponer un ajuste",
    Accion.REPETIR_RECUENTO: "Repetir el recuento",
    Accion.REVISAR_CODIGO: "Revisar el código con la oficina",
    Accion.CONTAR: "Contarlo",
    Accion.NINGUNA: "Nada que hacer",
}
GRAVEDADES = {Gravedad.GRAVE: "grave", Gravedad.AVISO: "aviso", Gravedad.INFORMATIVA: "bien"}
"""La clase de estilo de cada gravedad. El texto del veredicto dice lo mismo: el color no va solo."""
MINUTOS_POR_HORA, HORAS_POR_DIA = 60, 24


def dia(valor: date) -> str:
    """«martes 17»"""
    return f"{DIAS[valor.weekday()]} {valor.day}"


def dia_con_mes(valor: date) -> str:
    """«martes 17 nov»"""
    return f"{dia(valor)} {MESES[valor.month - 1]}"


def reloj(valor: datetime) -> str:
    """«lunes 16 · 08:45»"""
    return f"{dia(valor)} · {valor:%H:%M}"


def hora(valor: datetime) -> str:
    return f"{valor:%H:%M}"


def hace(ahora: datetime, momento: datetime) -> str:
    minutos = int((ahora - momento).total_seconds() // 60)
    if minutos < 1:
        return "ahora mismo"
    if minutos < MINUTOS_POR_HORA:
        return f"hace {minutos} min"
    horas = minutos // MINUTOS_POR_HORA
    if horas < HORAS_POR_DIA:
        return f"hace {horas} h"
    dias = horas // HORAS_POR_DIA
    return "hace 1 día" if dias == 1 else f"hace {dias} días"


def bajada(valor: Bajada) -> str:
    """«martes 17 por la mañana»"""
    momento = "por la mañana" if valor.momento == MomentoBajada.MANANA else "por la tarde"
    return f"{dia(valor.dia)} {momento}"


def cantidad(valor: float) -> str:
    return str(int(valor)) if float(valor).is_integer() else f"{valor:g}"
