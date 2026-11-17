"""Capa: lógica. Punto de partida e historial de un artículo, sin IA y sin saber de dónde vienen los datos.

El punto de partida sigue la regla aceptada por Pau el 14 de noviembre (D-024):
1. Si hay un recuento validado del artículo, se parte de él.
2. Si no, y el primer movimiento del periodo es una entrada (compra o traspaso), se parte de 0 justo antes.
3. Si no, no hay punto de partida fiable y manda el recuento físico.

Sin un punto de partida conocido, sumar movimientos no da el stock real: por eso, en el caso 3,
el historial se enseña entero pero no se calcula el acumulado.

Desde un recuento validado, los movimientos con los que la persona corrigió después el ERP (dar entrada a lo
que explicaba la diferencia, registrar la devolución o el ajuste) no cuentan: el material ya estaba contado.
"""

from collections.abc import Iterable
from enum import StrEnum

from pydantic import Field, NaiveDatetime

from comun.modelo import Canal, EstadoMovimiento, ModeloInmutable, MovimientoStock, NumeroFinito, TipoMovimiento

TOLERANCIA = 1e-9
"""Margen para comparar cantidades con decimales."""
TIPOS_DE_ENTRADA = frozenset({TipoMovimiento.ENTRADA_COMPRA, TipoMovimiento.TRASPASO_ENTRADA})
"""Lo que vale como primera entrada. Una devolución no: si se devuelve algo, antes se vendió."""
GRUPO_TRASPASOS = "traspasos"
GRUPO_DEVOLUCIONES_A_PROVEEDOR = "devoluciones a proveedor"
GRUPO_SIN_CANAL = "sin canal"
ORDEN_DE_GRUPOS = (Canal.WEB.value, Canal.TIENDA.value, GRUPO_TRASPASOS, GRUPO_DEVOLUCIONES_A_PROVEEDOR, GRUPO_SIN_CANAL)
TIPOS_DE_SALIDA = frozenset(
    {TipoMovimiento.SALIDA_VENTA, TipoMovimiento.TRASPASO_SALIDA, TipoMovimiento.DEVOLUCION_PROVEEDOR}
)
TIPOS_DE_REGULARIZACION = frozenset({TipoMovimiento.AJUSTE, TipoMovimiento.DEVOLUCION_CLIENTE})


class OrigenPartida(StrEnum):
    RECUENTO_VALIDADO = "recuento_validado"
    CERO_ANTES_DE_LA_PRIMERA_ENTRADA = "cero_antes_de_la_primera_entrada"
    SIN_PUNTO_FIABLE = "sin_punto_fiable"


class RecuentoDeReferencia(ModeloInmutable):
    """Un recuento ya validado por la persona: lo que había de verdad en esa fecha."""

    fecha: NaiveDatetime
    cantidad: NumeroFinito = Field(ge=0)
    documentos_regularizados: tuple[str, ...] = ()
    """Los documentos pendientes que explicaban la diferencia: cuando se les dé entrada, no son material nuevo."""
    por_regularizar: NumeroFinito = 0
    """Lo que la diferencia pedía corregir en el ERP sin documento (con signo): el ajuste o la devolución que vendrán."""


class PuntoDePartida(ModeloInmutable):
    origen: OrigenPartida
    fecha: NaiveDatetime | None = None
    cantidad: float | None = None

    @property
    def es_fiable(self) -> bool:
        return self.origen != OrigenPartida.SIN_PUNTO_FIABLE


class GrupoSalidas(ModeloInmutable):
    """Salidas de un mismo canal. Las unidades van en positivo, para leerlas como «salieron 3»."""

    grupo: str
    unidades: float
    movimientos: tuple[MovimientoStock, ...]


class Historial(ModeloInmutable):
    """Lo que ha pasado con un artículo desde su punto de partida.

    `movimientos` son los hechos desde el punto de partida, en orden; el resto de listas los reparte.
    Sin punto fiable se enseña todo el periodo, y `acumulado` y `paso_a_negativo` quedan vacíos.
    """

    ref_interna: str
    punto_de_partida: PuntoDePartida
    movimientos: tuple[MovimientoStock, ...] = ()
    entradas: tuple[MovimientoStock, ...] = ()
    devoluciones: tuple[MovimientoStock, ...] = ()
    salidas: tuple[GrupoSalidas, ...] = ()
    ajustes: tuple[MovimientoStock, ...] = ()
    pendientes: tuple[MovimientoStock, ...] = ()
    regularizaciones: tuple[MovimientoStock, ...] = ()
    """Desde un recuento validado: lo que se registró para corregir ese recuento. Se enseña, pero no suma."""
    acumulado: float | None = None
    paso_a_negativo: MovimientoStock | None = None
    """El movimiento con el que empezó el último tramo en negativo, si el acumulado acaba en negativo."""


def en_orden(movimientos: Iterable[MovimientoStock]) -> tuple[MovimientoStock, ...]:
    return tuple(sorted(movimientos, key=lambda m: (m.fecha, m.documento, m.ref_interna, m.tipo, m.cantidad)))


def punto_de_partida(hechos: tuple[MovimientoStock, ...], referencia: RecuentoDeReferencia | None = None) -> PuntoDePartida:
    """`hechos` tiene que ir en orden de fecha."""
    if referencia is not None:
        return PuntoDePartida(origen=OrigenPartida.RECUENTO_VALIDADO, fecha=referencia.fecha, cantidad=referencia.cantidad)
    if hechos and hechos[0].tipo in TIPOS_DE_ENTRADA:
        return PuntoDePartida(origen=OrigenPartida.CERO_ANTES_DE_LA_PRIMERA_ENTRADA, fecha=hechos[0].fecha, cantidad=0.0)
    return PuntoDePartida(origen=OrigenPartida.SIN_PUNTO_FIABLE)


def _grupo(movimiento: MovimientoStock) -> str:
    if movimiento.tipo == TipoMovimiento.TRASPASO_SALIDA:
        return GRUPO_TRASPASOS
    if movimiento.tipo == TipoMovimiento.DEVOLUCION_PROVEEDOR:
        return GRUPO_DEVOLUCIONES_A_PROVEEDOR
    return movimiento.canal.value if movimiento.canal else GRUPO_SIN_CANAL


def agrupar_salidas(salidas: Iterable[MovimientoStock]) -> tuple[GrupoSalidas, ...]:
    """Ventas por canal y traspasos de salida aparte, siempre en el mismo orden."""
    por_grupo: dict[str, list[MovimientoStock]] = {}
    for movimiento in salidas:
        por_grupo.setdefault(_grupo(movimiento), []).append(movimiento)
    return tuple(
        GrupoSalidas(grupo=grupo, unidades=-sum(m.cantidad for m in por_grupo[grupo]), movimientos=tuple(por_grupo[grupo]))
        for grupo in ORDEN_DE_GRUPOS
        if grupo in por_grupo
    )


def _paso_a_negativo(inicial: float, hechos: tuple[MovimientoStock, ...]) -> MovimientoStock | None:
    saldo, inicio_del_tramo = inicial, None
    for movimiento in hechos:
        anterior, saldo = saldo, saldo + movimiento.cantidad
        if anterior >= 0 > saldo:
            inicio_del_tramo = movimiento
        elif saldo >= 0:
            inicio_del_tramo = None
    return inicio_del_tramo if saldo < 0 else None


def _regularizaciones(posteriores: tuple[MovimientoStock, ...], referencia: RecuentoDeReferencia) -> tuple[MovimientoStock, ...]:
    """Los movimientos posteriores a un recuento validado con los que se corrigió ese mismo recuento en el ERP."""
    documentos = set(referencia.documentos_regularizados)
    por_regularizar = referencia.por_regularizar
    elegidos = []
    for movimiento in posteriores:
        if movimiento.documento in documentos:
            elegidos.append(movimiento)
        elif (
            movimiento.tipo in TIPOS_DE_REGULARIZACION
            and movimiento.cantidad * por_regularizar > 0
            and abs(movimiento.cantidad) <= abs(por_regularizar) + TOLERANCIA
        ):
            elegidos.append(movimiento)
            por_regularizar -= movimiento.cantidad
    return tuple(elegidos)


def construir_historial(
    ref_interna: str, movimientos: Iterable[MovimientoStock], referencia: RecuentoDeReferencia | None = None
) -> Historial:
    """`movimientos` son los del artículo en un almacén, hechos y pendientes, en cualquier orden."""
    ordenados = en_orden(movimientos)
    hechos = tuple(m for m in ordenados if m.estado == EstadoMovimiento.HECHO)
    pendientes = tuple(m for m in ordenados if m.estado == EstadoMovimiento.PENDIENTE)
    punto = punto_de_partida(hechos, referencia)
    regularizaciones: tuple[MovimientoStock, ...] = ()
    if referencia is not None:
        posteriores = tuple(m for m in hechos if m.fecha > referencia.fecha)
        regularizaciones = _regularizaciones(posteriores, referencia)
        excluidos = {id(m) for m in regularizaciones}
        hechos = tuple(m for m in posteriores if id(m) not in excluidos)
    fiable = punto.es_fiable
    return Historial(
        ref_interna=ref_interna,
        punto_de_partida=punto,
        movimientos=hechos,
        entradas=tuple(m for m in hechos if m.tipo in TIPOS_DE_ENTRADA),
        devoluciones=tuple(m for m in hechos if m.tipo == TipoMovimiento.DEVOLUCION_CLIENTE),
        salidas=agrupar_salidas(m for m in hechos if m.tipo in TIPOS_DE_SALIDA),
        ajustes=tuple(m for m in hechos if m.tipo == TipoMovimiento.AJUSTE),
        pendientes=pendientes,
        regularizaciones=regularizaciones,
        acumulado=punto.cantidad + sum(m.cantidad for m in hechos) if fiable else None,
        paso_a_negativo=_paso_a_negativo(punto.cantidad, hechos) if fiable else None,
    )
