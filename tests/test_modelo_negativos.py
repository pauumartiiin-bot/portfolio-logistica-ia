"""Capa: evaluación. El modelo común de la demo 02 rechaza datos que no pueden ser verdad."""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from comun.modelo import (
    TIPOS_QUE_RESTAN,
    TIPOS_QUE_SUMAN,
    Canal,
    DatosErp,
    EstadoMovimiento,
    HojaNegativos,
    LineaHojaNegativos,
    LineaRecuento,
    MovimientoStock,
    Recuento,
    TipoMovimiento,
)

FECHA = datetime(2026, 3, 14, 10, 30)


def _movimiento(**cambios) -> MovimientoStock:
    datos = {
        "fecha": FECHA,
        "ref_interna": "CAS-M-NEG",
        "almacen": "WH",
        "tipo": TipoMovimiento.ENTRADA_COMPRA,
        "cantidad": 7,
        "documento": "WH/IN/00001",
    }
    return MovimientoStock(**(datos | cambios))


def test_una_entrada_suma_y_esta_hecha_por_defecto():
    movimiento = _movimiento()

    assert movimiento.cantidad == 7
    assert movimiento.estado == EstadoMovimiento.HECHO
    assert movimiento.canal is None


@pytest.mark.parametrize(
    "tipo",
    [TipoMovimiento.ENTRADA_COMPRA, TipoMovimiento.TRASPASO_ENTRADA, TipoMovimiento.DEVOLUCION_CLIENTE],
)
def test_lo_que_entra_no_puede_restar(tipo):
    with pytest.raises(ValidationError, match="tiene que sumar"):
        _movimiento(tipo=tipo, cantidad=-7)


@pytest.mark.parametrize("tipo", [TipoMovimiento.SALIDA_VENTA, TipoMovimiento.TRASPASO_SALIDA])
def test_lo_que_sale_no_puede_sumar(tipo):
    with pytest.raises(ValidationError, match="tiene que restar"):
        _movimiento(tipo=tipo, cantidad=7)


@pytest.mark.parametrize("cantidad", [-3, 3])
def test_un_ajuste_puede_sumar_o_restar(cantidad):
    assert _movimiento(tipo=TipoMovimiento.AJUSTE, cantidad=cantidad).cantidad == cantidad


def test_un_movimiento_de_cero_unidades_no_existe():
    with pytest.raises(ValidationError, match="cero"):
        _movimiento(tipo=TipoMovimiento.AJUSTE, cantidad=0)


def test_una_venta_puede_llevar_canal_o_no_traerlo():
    con_canal = _movimiento(tipo=TipoMovimiento.SALIDA_VENTA, cantidad=-2, canal=Canal.WEB)
    sin_canal = _movimiento(tipo=TipoMovimiento.SALIDA_VENTA, cantidad=-2)

    assert con_canal.canal == Canal.WEB
    assert sin_canal.canal is None


def test_solo_las_ventas_tienen_canal():
    with pytest.raises(ValidationError, match="canal"):
        _movimiento(canal=Canal.TIENDA)


def test_un_movimiento_pendiente_guarda_su_documento_base():
    pendiente = _movimiento(estado=EstadoMovimiento.PENDIENTE, documento_base="PC-118")

    assert pendiente.estado == EstadoMovimiento.PENDIENTE
    assert pendiente.documento_base == "PC-118"


def test_la_hoja_de_negativos_acepta_un_codigo_que_el_erp_no_conoce():
    hoja = HojaNegativos(
        nombre="Cascos",
        almacen="WH",
        fecha_exportacion=FECHA,
        lineas=(LineaHojaNegativos(codigo="NO-EXISTE", descripcion="Casco sin ficha", stock_actual=-7),),
    )

    assert hoja.lineas[0].codigo == "NO-EXISTE"
    assert hoja.lineas[0].stock_actual == -7


def test_el_recuento_va_por_zona_fisica():
    recuento = Recuento(
        hoja="Cascos",
        fecha=FECHA,
        lineas=(
            LineaRecuento(codigo="CAS-M-NEG", zona="almacén", cantidad=2),
            LineaRecuento(codigo="CAS-M-NEG", zona="devoluciones", cantidad=1),
        ),
    )

    assert sum(linea.cantidad for linea in recuento.lineas) == 3


def test_no_se_pueden_contar_unidades_negativas():
    with pytest.raises(ValidationError):
        LineaRecuento(codigo="CAS-M-NEG", zona="tienda", cantidad=-1)


def test_los_datos_de_la_demo_01_siguen_valiendo_sin_movimientos():
    datos = DatosErp(proveedores=(), articulos=(), ubicaciones=(), pedidos=(), entradas=(), stock=())

    assert datos.movimientos == ()


@pytest.mark.parametrize("cantidad", [float("nan"), float("inf"), float("-inf")])
def test_una_cantidad_que_no_es_un_numero_se_rechaza(cantidad):
    with pytest.raises(ValidationError):
        _movimiento(tipo=TipoMovimiento.AJUSTE, cantidad=cantidad)
    with pytest.raises(ValidationError):
        LineaHojaNegativos(codigo="CAS-M-NEG", descripcion="Casco", stock_actual=cantidad)
    with pytest.raises(ValidationError):
        LineaRecuento(codigo="CAS-M-NEG", zona="tienda", cantidad=cantidad)


def test_una_fecha_con_zona_horaria_se_rechaza():
    con_zona = FECHA.replace(tzinfo=timezone.utc)

    with pytest.raises(ValidationError):
        _movimiento(fecha=con_zona)
    with pytest.raises(ValidationError):
        HojaNegativos(nombre="Cascos", almacen="WH", fecha_exportacion=con_zona, lineas=())
    with pytest.raises(ValidationError):
        Recuento(hoja="Cascos", fecha=con_zona, lineas=())


@pytest.mark.parametrize("campo", ["ref_interna", "almacen", "documento"])
def test_un_movimiento_sin_codigo_se_rechaza(campo):
    with pytest.raises(ValidationError):
        _movimiento(**{campo: ""})


def test_una_linea_sin_codigo_o_sin_zona_se_rechaza():
    with pytest.raises(ValidationError):
        LineaHojaNegativos(codigo="", descripcion="Casco", stock_actual=-7)
    with pytest.raises(ValidationError):
        LineaRecuento(codigo="", zona="tienda", cantidad=1)
    with pytest.raises(ValidationError):
        LineaRecuento(codigo="CAS-M-NEG", zona="", cantidad=1)


def test_todos_los_tipos_de_movimiento_tienen_signo_definido():
    assert not TIPOS_QUE_SUMAN & TIPOS_QUE_RESTAN
    assert TIPOS_QUE_SUMAN | TIPOS_QUE_RESTAN | {TipoMovimiento.AJUSTE} == set(TipoMovimiento)


def test_los_datos_sin_movimientos_son_iguales_a_los_de_antes():
    partes = {"proveedores": (), "articulos": (), "ubicaciones": (), "pedidos": (), "entradas": (), "stock": ()}

    assert DatosErp(**partes) == DatosErp(**partes, movimientos=())
    assert set(DatosErp(**partes).model_dump()) - {"movimientos"} == set(partes)


def test_una_hoja_con_un_codigo_repetido_se_rechaza():
    linea = LineaHojaNegativos(codigo="CAS-M-NEG", descripcion="Casco", stock_actual=-7)

    with pytest.raises(ValidationError, match="CAS-M-NEG"):
        HojaNegativos(nombre="Cascos", almacen="WH", fecha_exportacion=FECHA, lineas=(linea, linea))
