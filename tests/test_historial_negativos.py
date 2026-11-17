"""Capa: evaluación. Punto de partida e historial de un artículo, con movimientos mínimos escritos a mano."""

from datetime import datetime, timedelta

from comun.modelo import TIPOS_QUE_RESTAN, Canal, EstadoMovimiento, MovimientoStock, TipoMovimiento
from demos.demo_02_conciliacion_negativos.historial import (
    OrigenPartida,
    RecuentoDeReferencia,
    construir_historial,
)

INICIO = datetime(2026, 3, 1, 10)
REF = "CAS-M-NEG"
COMPRA = TipoMovimiento.ENTRADA_COMPRA
VENTA = TipoMovimiento.SALIDA_VENTA
DEVOLUCION = TipoMovimiento.DEVOLUCION_CLIENTE
TRASPASO_ENTRADA = TipoMovimiento.TRASPASO_ENTRADA
TRASPASO_SALIDA = TipoMovimiento.TRASPASO_SALIDA
AJUSTE = TipoMovimiento.AJUSTE


def mov(dia, tipo, unidades, documento, *, canal=None, pendiente=False, base=None):
    """Las unidades van en positivo; el signo lo pone el tipo, salvo en los ajustes."""
    signo = -1 if tipo in TIPOS_QUE_RESTAN else 1
    return MovimientoStock(
        fecha=INICIO + timedelta(days=dia),
        ref_interna=REF,
        almacen="Central",
        tipo=tipo,
        cantidad=signo * unidades,
        documento=documento,
        estado=EstadoMovimiento.PENDIENTE if pendiente else EstadoMovimiento.HECHO,
        canal=canal,
        documento_base=base,
    )


def test_se_parte_de_cero_si_el_primer_movimiento_es_una_compra():
    historial = construir_historial(
        REF,
        (
            mov(0, COMPRA, 10, "ENT/1"),
            mov(5, VENTA, 3, "WEB/1", canal=Canal.WEB),
            mov(10, VENTA, 9, "TPV/1", canal=Canal.TIENDA),
        ),
    )

    assert historial.punto_de_partida.origen == OrigenPartida.CERO_ANTES_DE_LA_PRIMERA_ENTRADA
    assert historial.punto_de_partida.cantidad == 0
    assert historial.punto_de_partida.fecha == INICIO
    assert historial.acumulado == -2
    assert historial.paso_a_negativo.documento == "TPV/1"


def test_un_traspaso_de_entrada_tambien_vale_como_primera_entrada():
    historial = construir_historial(REF, (mov(0, TRASPASO_ENTRADA, 4, "TRE/1"), mov(2, VENTA, 1, "WEB/1", canal=Canal.WEB)))

    assert historial.punto_de_partida.origen == OrigenPartida.CERO_ANTES_DE_LA_PRIMERA_ENTRADA
    assert historial.acumulado == 3


def test_sin_punto_de_partida_si_el_primer_movimiento_es_una_salida():
    historial = construir_historial(REF, (mov(0, VENTA, 2, "WEB/1", canal=Canal.WEB), mov(3, COMPRA, 1, "ENT/1")))

    assert historial.punto_de_partida.origen == OrigenPartida.SIN_PUNTO_FIABLE
    assert historial.punto_de_partida.es_fiable is False
    assert historial.acumulado is None
    assert historial.paso_a_negativo is None
    assert len(historial.movimientos) == 2


def test_una_devolucion_como_primer_movimiento_no_vale_de_punto_de_partida():
    """Si lo primero es una devolución, antes se vendió: el artículo ya tenía stock."""
    historial = construir_historial(REF, (mov(0, DEVOLUCION, 1, "DEV/1"),))

    assert historial.punto_de_partida.origen == OrigenPartida.SIN_PUNTO_FIABLE


def test_sin_movimientos_no_hay_punto_de_partida():
    assert construir_historial(REF, ()).punto_de_partida.origen == OrigenPartida.SIN_PUNTO_FIABLE


def test_un_recuento_validado_manda_sobre_las_demas_reglas():
    referencia = RecuentoDeReferencia(fecha=INICIO + timedelta(days=3), cantidad=4)

    historial = construir_historial(
        REF,
        (
            mov(0, VENTA, 2, "WEB/1", canal=Canal.WEB),
            mov(1, COMPRA, 5, "ENT/1"),
            mov(5, VENTA, 2, "TPV/1", canal=Canal.TIENDA),
        ),
        referencia,
    )

    assert historial.punto_de_partida.origen == OrigenPartida.RECUENTO_VALIDADO
    assert historial.punto_de_partida.cantidad == 4
    assert historial.acumulado == 2
    assert [m.documento for m in historial.movimientos] == ["TPV/1"]


def test_las_salidas_se_agrupan_por_canal_y_los_traspasos_aparte():
    historial = construir_historial(
        REF,
        (
            mov(0, COMPRA, 20, "ENT/1"),
            mov(1, VENTA, 1, "WEB/1", canal=Canal.WEB),
            mov(2, TRASPASO_SALIDA, 3, "TRS/1"),
            mov(3, VENTA, 1, "TPV/1", canal=Canal.TIENDA),
            mov(4, VENTA, 2, "WEB/2", canal=Canal.WEB),
        ),
    )

    resumen = [(g.grupo, g.unidades, [m.documento for m in g.movimientos]) for g in historial.salidas]
    assert resumen == [
        ("web", 3, ["WEB/1", "WEB/2"]),
        ("tienda", 1, ["TPV/1"]),
        ("traspasos", 3, ["TRS/1"]),
    ]


def test_una_venta_sin_canal_va_a_su_propio_grupo():
    historial = construir_historial(REF, (mov(0, COMPRA, 5, "ENT/1"), mov(1, VENTA, 2, "SAL/1")))

    assert [(g.grupo, g.unidades) for g in historial.salidas] == [("sin canal", 2)]


def test_entradas_devoluciones_y_ajustes_van_cada_uno_en_su_lista():
    historial = construir_historial(
        REF,
        (
            mov(0, COMPRA, 5, "ENT/1"),
            mov(1, TRASPASO_ENTRADA, 2, "TRE/1"),
            mov(2, DEVOLUCION, 1, "DEV/1"),
            mov(3, AJUSTE, -1, "AJU/1"),
        ),
    )

    assert [m.documento for m in historial.entradas] == ["ENT/1", "TRE/1"]
    assert [m.documento for m in historial.devoluciones] == ["DEV/1"]
    assert [m.documento for m in historial.ajustes] == ["AJU/1"]
    assert historial.acumulado == 7


def test_lo_pendiente_se_lista_aparte_y_no_suma_al_acumulado():
    historial = construir_historial(
        REF,
        (
            mov(0, COMPRA, 5, "ENT/1"),
            mov(1, VENTA, 7, "WEB/1", canal=Canal.WEB),
            mov(2, COMPRA, 7, "ENT/2", pendiente=True, base="PC-118"),
        ),
    )

    assert historial.acumulado == -2
    assert [(m.documento, m.documento_base) for m in historial.pendientes] == [("ENT/2", "PC-118")]
    assert "ENT/2" not in [m.documento for m in historial.entradas]


def test_el_paso_a_negativo_es_el_del_ultimo_tramo_en_negativo():
    historial = construir_historial(
        REF,
        (
            mov(0, COMPRA, 2, "ENT/1"),
            mov(1, VENTA, 3, "WEB/1", canal=Canal.WEB),
            mov(2, COMPRA, 5, "ENT/2"),
            mov(3, VENTA, 1, "WEB/2", canal=Canal.WEB),
            mov(4, VENTA, 6, "TPV/1", canal=Canal.TIENDA),
            mov(5, VENTA, 1, "WEB/3", canal=Canal.WEB),
        ),
    )

    assert historial.acumulado == -4
    assert historial.paso_a_negativo.documento == "TPV/1"


def test_si_el_acumulado_acaba_en_positivo_no_hay_paso_a_negativo():
    historial = construir_historial(
        REF, (mov(0, COMPRA, 2, "ENT/1"), mov(1, VENTA, 3, "WEB/1", canal=Canal.WEB), mov(2, COMPRA, 5, "ENT/2"))
    )

    assert historial.acumulado == 4
    assert historial.paso_a_negativo is None


def test_el_historial_va_en_orden_de_fecha_aunque_los_movimientos_lleguen_desordenados():
    historial = construir_historial(
        REF, (mov(5, VENTA, 2, "WEB/1", canal=Canal.WEB), mov(0, COMPRA, 3, "ENT/1"))
    )

    assert historial.punto_de_partida.origen == OrigenPartida.CERO_ANTES_DE_LA_PRIMERA_ENTRADA
    assert [m.documento for m in historial.movimientos] == ["ENT/1", "WEB/1"]


def test_desde_un_recuento_validado_no_suman_los_movimientos_que_lo_regularizaron():
    referencia = RecuentoDeReferencia(
        fecha=INICIO + timedelta(days=3), cantidad=3, documentos_regularizados=("ENT/9",), por_regularizar=5
    )

    historial = construir_historial(
        REF,
        (
            mov(4, COMPRA, 2, "ENT/9"),
            mov(5, AJUSTE, 5, "AJU/1"),
            mov(6, VENTA, 1, "WEB/1", canal=Canal.WEB),
            mov(7, AJUSTE, 4, "AJU/2"),
        ),
        referencia,
    )

    assert [m.documento for m in historial.regularizaciones] == ["ENT/9", "AJU/1"]
    assert [m.documento for m in historial.movimientos] == ["WEB/1", "AJU/2"]
    assert historial.acumulado == 6


def test_un_ajuste_de_signo_contrario_no_cuenta_como_regularizacion():
    referencia = RecuentoDeReferencia(fecha=INICIO, cantidad=3, por_regularizar=5)

    historial = construir_historial(REF, (mov(4, AJUSTE, -1, "AJU/1"),), referencia)

    assert historial.regularizaciones == ()
    assert historial.acumulado == 2
