"""Capa: evaluación. Regla del disparador: qué entrada avisa, de qué tipo y con qué stock de antes."""

from collections import defaultdict
from datetime import datetime

import pytest

from comun.modelo import Articulo, DatosErp, EstadoMovimiento, MovimientoStock, StockUbicacion, TipoMovimiento
from datos_ficticios.llegadas import escenario
from demos.demo_03_aviso_llegadas import disparador
from demos.demo_03_aviso_llegadas.modelo import TipoAviso

COMPRA, VENTA = TipoMovimiento.ENTRADA_COMPRA, TipoMovimiento.SALIDA_VENTA
DEVOLUCION, TRASPASO = TipoMovimiento.DEVOLUCION_CLIENTE, TipoMovimiento.TRASPASO_ENTRADA
MINIMOS = {"Cascos": 2, "Chaquetas": 5}
ARTICULOS = (
    Articulo(ref_interna="CHQ-M-NEG", descripcion="Chaqueta", talla="M", color="Negro", modelo="CHQ", familia="Chaquetas"),
    Articulo(ref_interna="CHQ-L-NEG", descripcion="Chaqueta", talla="L", color="Negro", modelo="CHQ", familia="Chaquetas"),
    Articulo(ref_interna="CHQ-M-ROJ", descripcion="Chaqueta", talla="M", color="Rojo", modelo="CHQ", familia="Chaquetas"),
    Articulo(ref_interna="CAS-M-NEG", descripcion="Casco", talla="M", color="Negro", modelo="CAS", familia="Cascos"),
    Articulo(ref_interna="GUA-M-NEG", descripcion="Guantes", talla="M", color="Negro", modelo="GUA", familia="Guantes"),
    Articulo(ref_interna="RAR-U-NEG", descripcion="Raro", talla="U", color="Negro", modelo="RAR"),
)
HISTORIA = datetime(2026, 9, 1, 10)
LLEGADA = datetime(2026, 11, 16, 8, 30)


def _mov(ref: str, cantidad: float, documento: str, fecha: datetime = LLEGADA, tipo=COMPRA, **otros) -> MovimientoStock:
    return MovimientoStock(fecha=fecha, ref_interna=ref, almacen="Central", tipo=tipo, cantidad=cantidad, documento=documento, **otros)


def _datos(*movimientos: MovimientoStock) -> DatosErp:
    """El stock actual es la suma de lo hecho, como en el ERP."""
    stock: dict[str, float] = defaultdict(float)
    for m in movimientos:
        if m.estado == EstadoMovimiento.HECHO:
            stock[m.ref_interna] += m.cantidad
    return DatosErp(
        proveedores=(),
        articulos=ARTICULOS,
        ubicaciones=(),
        pedidos=(),
        entradas=(),
        stock=tuple(StockUbicacion(ref_interna=r, ubicacion="WH/Stock", cantidad=c) for r, c in stock.items()),
        movimientos=movimientos,
    )


def _una(datos: DatosErp, documento: str = "ENT/2", ref: str = "CHQ-M-NEG") -> disparador.Llegada:
    return next(l for l in disparador.llegadas(datos, MINIMOS) if l.documento == documento and l.ref_interna == ref)


def test_la_primera_entrada_de_un_modelo_es_nuevo():
    llegadas = disparador.llegadas(_datos(_mov("CHQ-M-NEG", 4, "ENT/1"), _mov("CHQ-L-NEG", 3, "ENT/1")), MINIMOS)

    assert [(l.ref_interna, l.tipo, l.stock_antes, l.unidades) for l in llegadas] == [
        ("CHQ-M-NEG", TipoAviso.NUEVO, 0, 4),
        ("CHQ-L-NEG", TipoAviso.NUEVO, 0, 3),
    ]


def test_un_color_que_entra_por_primera_vez_de_un_modelo_que_ya_habia_entrado_es_variante_nueva():
    datos = _datos(_mov("CHQ-M-NEG", 9, "ENT/1", HISTORIA), _mov("CHQ-M-ROJ", 4, "ENT/2"))

    assert _una(datos, ref="CHQ-M-ROJ").tipo == TipoAviso.VARIANTE_NUEVA


@pytest.mark.parametrize(("antes", "tipo"), [(0, TipoAviso.REPOSICION), (3, TipoAviso.REPOSICION), (-2, TipoAviso.REPOSICION), (5, None), (8, None)])
def test_una_variante_que_ya_habia_entrado_avisa_si_tenia_menos_del_minimo(antes, tipo):
    historia = [_mov("CHQ-M-NEG", 10, "ENT/1", HISTORIA)]
    if antes != 10:
        historia.append(_mov("CHQ-M-NEG", antes - 10, "VEN/1", datetime(2026, 10, 1), VENTA))
    llegada = _una(_datos(*historia, _mov("CHQ-M-NEG", 6, "ENT/2")))

    assert llegada.stock_antes == antes
    assert llegada.tipo == tipo


@pytest.mark.parametrize(("antes", "tipo"), [(1, TipoAviso.REPOSICION), (2, None)])
def test_los_cascos_tienen_su_propio_minimo(antes, tipo):
    datos = _datos(
        _mov("CAS-M-NEG", 6, "ENT/1", HISTORIA),
        _mov("CAS-M-NEG", antes - 6, "VEN/1", datetime(2026, 10, 1), VENTA),
        _mov("CAS-M-NEG", 3, "ENT/2"),
    )

    assert _una(datos, ref="CAS-M-NEG").tipo == tipo


@pytest.mark.parametrize("ref", ["GUA-M-NEG", "RAR-U-NEG"])
@pytest.mark.parametrize(("antes", "tipo"), [(4, TipoAviso.REPOSICION), (5, None)])
def test_sin_minimo_para_su_familia_o_sin_familia_se_usa_5(ref, antes, tipo):
    datos = _datos(
        _mov(ref, 9, "ENT/1", HISTORIA), _mov(ref, antes - 9, "VEN/1", datetime(2026, 10, 1), VENTA), _mov(ref, 3, "ENT/2")
    )

    assert _una(datos, ref=ref).tipo == tipo


def test_el_stock_de_antes_no_cambia_por_lo_que_pasa_despues_de_la_entrada():
    """Una venta y otra compra posteriores no pueden mover el stock de antes."""
    datos = _datos(
        _mov("CHQ-M-NEG", 8, "ENT/1", HISTORIA),
        _mov("CHQ-M-NEG", 4, "ENT/2"),
        _mov("CHQ-M-NEG", -7, "VEN/2", datetime(2026, 11, 18), VENTA),
        _mov("CHQ-M-NEG", 2, "ENT/3", datetime(2026, 11, 19)),
    )

    assert _una(datos).stock_antes == 8
    assert _una(datos).tipo is None
    assert _una(datos, "ENT/3").stock_antes == 5


def test_una_devolucion_de_cliente_no_avisa_y_un_traspaso_de_franquicia_si():
    datos = _datos(
        _mov("CHQ-M-NEG", 6, "ENT/1", HISTORIA),
        _mov("CHQ-M-NEG", -6, "VEN/1", datetime(2026, 10, 1), VENTA),
        _mov("CHQ-M-NEG", 1, "DEV/1", tipo=DEVOLUCION),
        _mov("CHQ-M-NEG", 3, "TRE/1", datetime(2026, 11, 17), TRASPASO),
    )

    llegadas = disparador.llegadas(datos, MINIMOS)

    assert [l.documento for l in llegadas if l.fecha >= LLEGADA] == ["TRE/1"]
    assert _una(datos, "TRE/1").stock_antes == 1
    assert _una(datos, "TRE/1").tipo == TipoAviso.REPOSICION


def test_lo_pendiente_no_cuenta_como_llegada():
    datos = _datos(_mov("CHQ-M-NEG", 4, "ENT/1", estado=EstadoMovimiento.PENDIENTE))

    assert disparador.llegadas(datos, MINIMOS) == ()


def test_dos_lineas_de_la_misma_variante_en_una_entrada_son_una_sola_llegada():
    datos = _datos(_mov("CHQ-M-NEG", 2, "ENT/1"), _mov("CHQ-M-NEG", 3, "ENT/1"))

    (llegada,) = disparador.llegadas(datos, MINIMOS)

    assert llegada.unidades == 5
    assert llegada.stock_antes == 0


def test_un_movimiento_de_un_articulo_fuera_del_catalogo_detiene_la_regla():
    with pytest.raises(ValueError, match="NO-EXISTE"):
        disparador.llegadas(_datos(_mov("NO-EXISTE", 4, "ENT/1")), MINIMOS)


def test_con_el_escenario_cada_llegada_de_la_semana_tiene_el_tipo_y_el_stock_previstos():
    datos = DatosErp(
        proveedores=(),
        articulos=escenario.articulos(),
        ubicaciones=(),
        pedidos=(),
        entradas=(),
        stock=escenario.stock_actual(),
        movimientos=escenario.movimientos(),
    )
    semana = [l for l in disparador.llegadas(datos, escenario.MINIMOS_POR_FAMILIA) if l.fecha >= datetime(2026, 11, 16)]
    esperadas = {
        (v.documentos[0], v.ref_interna): (v.tipo, v.stock_antes) for a in escenario.avisos_esperados() for v in a.variantes
    }

    avisan = {(l.documento, l.ref_interna): (l.tipo, l.stock_antes) for l in semana if l.tipo is not None}
    no_avisan = {l.ref_interna for l in semana if l.tipo is None}

    assert avisan == esperadas
    assert no_avisan == {"PTR-L-NEG", "GTV-S-NEG", "GTV-L-NEG", "CIR-L-NEG", "PTV-42-AZU"}


def test_dos_entradas_de_la_misma_variante_en_el_mismo_segundo_se_ordenan_como_llegan():
    """La primera es la «nueva»; la segunda ya ve la primera, y su stock de antes la incluye."""
    datos = _datos(_mov("CHQ-M-NEG", 4, "ENT/1"), _mov("CHQ-M-NEG", 2, "ENT/2"))

    primera, segunda = disparador.llegadas(datos, MINIMOS)

    assert (primera.documento, primera.tipo, primera.stock_antes) == ("ENT/1", TipoAviso.NUEVO, 0)
    assert (segunda.documento, segunda.tipo, segunda.stock_antes) == ("ENT/2", TipoAviso.REPOSICION, 4)


def test_las_variantes_de_un_mismo_documento_son_todas_nuevas():
    datos = _datos(*(_mov(ref, 2, "ENT/1") for ref in ("CHQ-M-NEG", "CHQ-L-NEG", "CHQ-M-ROJ")))

    assert {l.tipo for l in disparador.llegadas(datos, MINIMOS)} == {TipoAviso.NUEVO}


def test_con_muchos_movimientos_la_regla_sigue_siendo_rapida():
    """Un año de un almacén real: decenas de miles de movimientos. Antes era cuadrático."""
    import time as reloj

    movimientos = [_mov("CHQ-M-NEG", 1, f"ENT/{n}", datetime(2026, 1, 1) + (datetime(2026, 1, 2) - datetime(2026, 1, 1)) * (n / 100)) for n in range(20_000)]
    inicio = reloj.perf_counter()

    assert len(disparador.llegadas(_datos(*movimientos), MINIMOS)) == 20_000
    assert reloj.perf_counter() - inicio < 10
