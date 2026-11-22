"""Capa: lógica (regla, sin IA). Calendario de las listas de bajada y listas por día y familia (D-038).

La tienda ya hace una lista al día por familia; lo que pide desde la PDA se suma a la lista que toca, en vez de
llegar al almacén suelto:
- Cada día de apertura, la lista se cierra a las 20:00 (incluidas) y se baja a la mañana siguiente de apertura.
- La víspera de un sábado abierto, la lista se cierra a las 18:00 y se prepara esa misma tarde.
- Lo pedido después del cierre, en un día cerrado o en festivo, va a la lista del siguiente día de apertura.
"""

from collections import defaultdict
from collections.abc import Iterable
from datetime import date, datetime, time, timedelta
from enum import StrEnum

from comun.modelo import Articulo, ModeloInmutable
from demos.demo_03_aviso_llegadas.modelo import (
    SABADO,
    Calendario,
    LineaBajada,
    ListaBajada,
    Respuesta,
    RespuestaTienda,
)

VIERNES = 4
DIAS_MAXIMOS_DE_BUSQUEDA = 366
"""Un calendario sin un solo día de apertura en un año es un error de configuración, no algo que esperar."""
SIN_FAMILIA = "Sin familia"
ORDEN_DE_TALLAS_DE_LETRA = ("XXS", "XS", "S", "M", "L", "XL", "XXL", "XXXL")


class MomentoBajada(StrEnum):
    MANANA = "mañana"
    TARDE = "tarde"


class Bajada(ModeloInmutable):
    """Cuándo baja el almacén una lista."""

    dia: date
    momento: MomentoBajada


def es_dia_de_apertura(dia: date, calendario: Calendario) -> bool:
    if dia in calendario.festivos:
        return False
    if dia.weekday() == SABADO:
        return dia in calendario.sabados_abiertos
    return dia.weekday() < SABADO


def _abre_el_sabado_siguiente(dia: date, calendario: Calendario) -> bool:
    return dia.weekday() == VIERNES and es_dia_de_apertura(dia + timedelta(days=1), calendario)


def hora_de_cierre(dia: date, calendario: Calendario) -> time:
    if _abre_el_sabado_siguiente(dia, calendario):
        return calendario.hora_cierre_vispera_sabado
    return calendario.hora_cierre


def _siguiente_dia_de_apertura(dia: date, calendario: Calendario) -> date:
    """El primer día de apertura estrictamente posterior a `dia`."""
    for salto in range(1, DIAS_MAXIMOS_DE_BUSQUEDA + 1):
        candidato = dia + timedelta(days=salto)
        if es_dia_de_apertura(candidato, calendario):
            return candidato
    raise ValueError(f"El calendario no tiene ningún día de apertura en el año siguiente al {dia}")


def lista_de(momento: datetime, calendario: Calendario) -> date:
    """Día de la lista en que entra una petición hecha en `momento`. El cierre es «hasta las 20:00», incluidas."""
    dia = momento.date()
    if es_dia_de_apertura(dia, calendario) and momento.time() <= hora_de_cierre(dia, calendario):
        return dia
    return _siguiente_dia_de_apertura(dia, calendario)


def bajada_de(dia: date, calendario: Calendario) -> Bajada:
    """Cuándo se baja la lista de `dia`: a la mañana siguiente de apertura, o esa tarde si el sábado se abre."""
    if not es_dia_de_apertura(dia, calendario):
        raise ValueError(f"El {dia} la tienda no abre: no tiene lista")
    if _abre_el_sabado_siguiente(dia, calendario):
        return Bajada(dia=dia, momento=MomentoBajada.TARDE)
    return Bajada(dia=_siguiente_dia_de_apertura(dia, calendario), momento=MomentoBajada.MANANA)


def orden_de_talla(talla: str) -> tuple[int, int, str]:
    """Las tallas de letra en su orden (XS, S, M, L…), después las numéricas de menor a mayor y al final el resto."""
    if talla in ORDEN_DE_TALLAS_DE_LETRA:
        return (0, ORDEN_DE_TALLAS_DE_LETRA.index(talla), "")
    if talla.isascii() and talla.isdecimal():
        return (1, int(talla), "")
    return (2, 0, talla)


def _orden_de_linea(articulo: Articulo) -> tuple[str, str, str, tuple[int, int, str]]:
    """Modelo por descripción (y por código si dos modelos se llaman igual), color y talla en su orden natural."""
    return (articulo.descripcion, articulo.modelo or articulo.ref_interna, articulo.color, orden_de_talla(articulo.talla))


def listas_de_bajada(
    respuestas: Iterable[RespuestaTienda], articulos: Iterable[Articulo], calendario: Calendario
) -> tuple[ListaBajada, ...]:
    """Las peticiones «lo pido», sumadas por lista (día y familia) y variante. Sin peticiones no hay lista."""
    por_ref = {a.ref_interna: a for a in articulos}
    cantidades: dict[tuple[date, str], dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for respuesta in respuestas:
        if respuesta.respuesta != Respuesta.LO_PIDO:
            continue
        dia = lista_de(respuesta.fecha, calendario)
        for linea in respuesta.lineas:
            if linea.ref_interna not in por_ref:
                raise ValueError(f"Se pide un artículo que no está en el catálogo: {linea.ref_interna}")
            familia = por_ref[linea.ref_interna].familia or SIN_FAMILIA
            cantidades[(dia, familia)][linea.ref_interna] += linea.cantidad
    return tuple(
        ListaBajada(
            dia=dia,
            familia=familia,
            lineas=tuple(_linea(por_ref[ref], cantidad) for ref, cantidad in _ordenadas(cantidades[(dia, familia)], por_ref)),
        )
        for dia, familia in sorted(cantidades)
    )


def _ordenadas(cantidades: dict[str, int], por_ref: dict[str, Articulo]) -> list[tuple[str, int]]:
    return sorted(cantidades.items(), key=lambda par: _orden_de_linea(por_ref[par[0]]))


def _linea(articulo: Articulo, cantidad: int) -> LineaBajada:
    return LineaBajada(
        modelo=articulo.modelo or articulo.ref_interna,
        ref_interna=articulo.ref_interna,
        talla=articulo.talla,
        color=articulo.color,
        cantidad=cantidad,
    )
