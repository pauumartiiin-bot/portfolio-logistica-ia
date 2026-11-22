"""Capa: lógica (regla, sin IA). Qué entrada validada avisa a la tienda y de qué tipo.

Cuentan las compras a proveedor y los traspasos que llegan de una franquicia; una devolución de cliente no avisa,
porque necesita revisión antes de volver a la venta (D-034). Para cada entrada, por variante:
- «nuevo»: es la primera entrada del modelo;
- «variante nueva»: el modelo ya había entrado, pero esta talla o color no;
- «reposición»: la variante ya había entrado y su stock antes de la entrada era menor que el mínimo de su familia
  (5 si la familia no tiene mínimo). Igual al mínimo no avisa.
Las entradas que no avisan se devuelven igual, con `tipo` vacío: pueden sumar unidades a un aviso pendiente (D-038).

El stock de antes es el stock actual menos lo hecho desde la entrada, ella incluida (D-035): no necesita conocer el
stock de partida. Lo hecho en el mismo segundo se ordena como llega en los datos (el orden del ERP o del CSV).
Una sola pasada en orden: con decenas de miles de movimientos tarda menos de un segundo.
"""

from bisect import bisect_left
from collections import defaultdict
from collections.abc import Mapping
from datetime import datetime
from itertools import accumulate

from pydantic import NaiveDatetime

from comun.modelo import Articulo, DatosErp, EstadoMovimiento, ModeloInmutable, MovimientoStock, NumeroFinito, TipoMovimiento
from demos.demo_03_aviso_llegadas.modelo import TipoAviso

MINIMO_POR_DEFECTO = 5
ENTRADAS_QUE_AVISAN = frozenset({TipoMovimiento.ENTRADA_COMPRA, TipoMovimiento.TRASPASO_ENTRADA})


class Llegada(ModeloInmutable):
    """Lo que entra de una variante en un documento, con lo necesario para decidir si avisa."""

    fecha: NaiveDatetime
    documento: str
    ref_interna: str
    modelo: str
    unidades: NumeroFinito
    stock_antes: NumeroFinito
    tipo: TipoAviso | None
    """Vacío si por sí sola no avisa."""


def _modelo(articulo: Articulo) -> str:
    return articulo.modelo or articulo.ref_interna


def _minimo(articulo: Articulo, minimos: Mapping[str, int]) -> int:
    return minimos.get(articulo.familia or "", MINIMO_POR_DEFECTO)


def _entradas(hechos: list[MovimientoStock]) -> list[tuple[int, datetime, str, str, float]]:
    """Posición, fecha, documento, variante y unidades de cada entrada que puede avisar, sumando líneas repetidas.

    `hechos` ya va en orden; la posición es la de la primera línea de la entrada.
    """
    unidades: dict[tuple[str, str], float] = defaultdict(float)
    primera: dict[tuple[str, str], tuple[int, datetime]] = {}
    for posicion, m in enumerate(hechos):
        if m.tipo in ENTRADAS_QUE_AVISAN:
            unidades[(m.documento, m.ref_interna)] += m.cantidad
            primera.setdefault((m.documento, m.ref_interna), (posicion, m.fecha))
    return sorted((*primera[clave], *clave, unidades[clave]) for clave in unidades)


class _Posterior:
    """Suma de lo hecho por cada variante desde una posición, ella incluida, con sumas acumuladas por variante."""

    def __init__(self, hechos: list[MovimientoStock]) -> None:
        posiciones: dict[str, list[int]] = defaultdict(list)
        cantidades: dict[str, list[float]] = defaultdict(list)
        for posicion, m in enumerate(hechos):
            posiciones[m.ref_interna].append(posicion)
            cantidades[m.ref_interna].append(m.cantidad)
        self._posiciones = dict(posiciones)
        self._desde = {ref: list(accumulate(reversed(c)))[::-1] + [0.0] for ref, c in cantidades.items()}

    def desde(self, ref: str, posicion: int) -> float:
        return self._desde[ref][bisect_left(self._posiciones[ref], posicion)]


def _tipo(stock_antes: float, ya_entro_el_modelo: bool, ya_entro_la_variante: bool, minimo: int) -> TipoAviso | None:
    if not ya_entro_el_modelo:
        return TipoAviso.NUEVO
    if not ya_entro_la_variante:
        return TipoAviso.VARIANTE_NUEVA
    if stock_antes < minimo:
        return TipoAviso.REPOSICION
    return None


def llegadas(datos: DatosErp, minimos: Mapping[str, int]) -> tuple[Llegada, ...]:
    """Todas las entradas que pueden avisar, en orden de fecha, con su tipo o sin él si no avisan.

    Necesita el historial desde la primera entrada de cada artículo para saber si es «nuevo». Se detiene si un
    movimiento es de un artículo que no está en el catálogo: daría un aviso sin descripción ni familia.
    """
    articulos = {a.ref_interna: a for a in datos.articulos}
    hechos = sorted((m for m in datos.movimientos if m.estado == EstadoMovimiento.HECHO), key=lambda m: m.fecha)
    if desconocidos := sorted({m.ref_interna for m in hechos} - set(articulos)):
        raise ValueError(f"Movimientos de artículos que no están en el catálogo: {', '.join(desconocidos)}")
    stock_actual: dict[str, float] = defaultdict(float)
    for linea in datos.stock:
        stock_actual[linea.ref_interna] += linea.cantidad
    posterior = _Posterior(hechos)
    documentos_del_modelo: dict[str, set[str]] = defaultdict(set)
    variantes_vistas: set[str] = set()
    resultado = []
    for posicion, fecha, documento, ref, unidades in _entradas(hechos):
        articulo = articulos[ref]
        modelo = _modelo(articulo)
        stock_antes = stock_actual[ref] - posterior.desde(ref, posicion)
        tipo = _tipo(
            stock_antes,
            bool(documentos_del_modelo[modelo] - {documento}),
            ref in variantes_vistas,
            _minimo(articulo, minimos),
        )
        resultado.append(
            Llegada(
                fecha=fecha,
                documento=documento,
                ref_interna=ref,
                modelo=modelo,
                unidades=unidades,
                stock_antes=stock_antes,
                tipo=tipo,
            )
        )
        documentos_del_modelo[modelo].add(documento)
        variantes_vistas.add(ref)
    return tuple(resultado)
