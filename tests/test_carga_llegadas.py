"""Capa: evaluación. Las piezas sin Odoo de la carga de la demo 03: destino, rutas, tipos de operación y familias."""

from datetime import datetime

import pytest

from comun.adaptadores.odoo_adapter import TIPO_SEGUN_UBICACIONES
from comun.modelo import TipoMovimiento
from datos_ficticios import cliente_odoo
from datos_ficticios.llegadas import cargar_odoo, escenario, verificar_carga
from datos_ficticios.negativos.escenario import Documento

ENTORNO = cargar_odoo.Entorno(stock=6, clientes=2, proveedores=1, transito=4, tipo_recepcion=10, tipo_entrega=20)
USOS = {6: "internal", 2: "customer", 1: "supplier", 4: "transit"}
TIPOS_DE_SERIE = [
    {"id": 10, "code": "incoming", "sequence_code": "WH/IN/"},
    {"id": 20, "code": "outgoing", "sequence_code": "WH/OUT/"},
    {"id": 25, "code": "internal", "sequence_code": "WH/INT/"},
]


def _documento(tipo: TipoMovimiento) -> Documento:
    return Documento(numero="X/00001", fecha=datetime(2026, 11, 16, 8, 30), tipo=tipo, lineas=(("CIR-M-NEG", 1),))


def test_el_cargador_de_la_demo_03_solo_admite_su_base():
    cliente_odoo.comprobar_destino("http://127.0.0.1:8069", "motodemo03", cliente_odoo.BASE_DEMO_03)
    for otra in ("motodemo", "motodemo02"):
        with pytest.raises(ValueError, match="motodemo03"):
            cliente_odoo.comprobar_destino("http://localhost:8069", otra, cliente_odoo.BASE_DEMO_03)


def test_el_destino_de_las_demos_01_y_02_rechaza_la_base_de_la_demo_03():
    with pytest.raises(ValueError):
        cliente_odoo.comprobar_destino("http://localhost:8069", "motodemo03")
    with pytest.raises(ValueError):
        cliente_odoo.comprobar_destino("http://localhost:8069", "motodemo03", cliente_odoo.BASE_DEMO_02)


def test_carga_y_verificacion_usan_las_variables_de_la_demo_03():
    assert cargar_odoo.VARIABLE_BASE == "ODOO_DB_LLEGADAS"
    assert cargar_odoo.VARIABLE_CLAVE == "ODOO_API_KEY_CARGA_LLEGADAS"
    assert verificar_carga.VARIABLE_CLAVE == "ODOO_API_KEY_LECTURA_LLEGADAS"


@pytest.mark.parametrize(
    "tipo", [TipoMovimiento.ENTRADA_COMPRA, TipoMovimiento.SALIDA_VENTA, TipoMovimiento.DEVOLUCION_CLIENTE, TipoMovimiento.TRASPASO_ENTRADA]
)
def test_cada_tipo_de_movimiento_va_por_unas_ubicaciones_que_el_lector_reconoce(tipo):
    """La ida (carga) y la vuelta (lectura) tienen que coincidir: si no, la verificación no cuadraría."""
    _, origen, destino = cargar_odoo.ruta(_documento(tipo), ENTORNO)

    assert TIPO_SEGUN_UBICACIONES[(USOS[origen], USOS[destino])] == tipo


def test_las_ventas_salen_por_la_entrega_de_serie_y_lo_demas_entra_por_la_recepcion():
    assert cargar_odoo.ruta(_documento(TipoMovimiento.SALIDA_VENTA), ENTORNO)[0] == 20
    assert cargar_odoo.ruta(_documento(TipoMovimiento.DEVOLUCION_CLIENTE), ENTORNO)[0] == 10


def test_un_tipo_de_movimiento_que_el_escenario_no_usa_se_rechaza():
    with pytest.raises(ValueError, match="traspaso_salida"):
        cargar_odoo.ruta(_documento(TipoMovimiento.TRASPASO_SALIDA), ENTORNO)


def test_se_eligen_la_recepcion_y_la_entrega_de_serie():
    assert cargar_odoo.elegir_tipos(TIPOS_DE_SERIE) == (10, 20)


def test_si_el_almacen_no_tiene_los_tipos_de_serie_se_dice():
    with pytest.raises(ValueError, match="de serie"):
        cargar_odoo.elegir_tipos([{"id": 25, "code": "internal", "sequence_code": "WH/INT/"}])


def test_la_verificacion_tambien_ve_los_albaranes_en_borrador_y_cancelados():
    """Un albarán duplicado y atascado en borrador sería un fallo de la carga."""
    assert {"draft", "cancel", "waiting", "confirmed", "assigned"} <= set(verificar_carga.ESTADOS_NO_HECHOS)


def test_se_crean_las_cuatro_familias_del_escenario():
    assert cargar_odoo.familias() == ("Cascos", "Chaquetas", "Guantes", "Pantalones")


def test_cada_articulo_tiene_su_coste():
    costes = cargar_odoo.costes_por_articulo()

    assert set(costes) == {a.ref_interna for a in escenario.articulos()}
    assert costes["CIR-M-NEG"] == 130.0


# --- Fechas en UTC (D-041)


def test_la_carga_escribe_en_odoo_la_hora_de_la_tienda_pasada_a_utc():
    documento = Documento(numero="ENT/00007", fecha=datetime(2026, 11, 16, 8, 30), tipo=TipoMovimiento.ENTRADA_COMPRA, lineas=())

    assert cargar_odoo.en_utc(documento).fecha == datetime(2026, 11, 16, 7, 30)
    assert cargar_odoo.en_utc(documento).numero == "ENT/00007"


def test_la_correccion_solo_cambia_los_albaranes_con_la_fecha_mal():
    from datos_ficticios.llegadas import corregir_fechas

    albaranes = [
        {"id": 1, "name": "ENT/00007", "date_done": "2026-11-16 08:30:00"},  # cargado como si fuera UTC: mal
        {"id": 2, "name": "ENT/00001", "date_done": "2026-09-01 08:00:00"},  # ya en UTC (10:00 en verano): bien
        {"id": 3, "name": "OTRO/1", "date_done": "2026-11-16 08:30:00"},  # no es del escenario: no se toca
    ]

    assert corregir_fechas.fechas_a_corregir(albaranes) == [(1, "ENT/00007", "2026-11-16 08:30:00", "2026-11-16 07:30:00")]


def test_la_correccion_dice_si_falta_algun_albaran_del_escenario():
    from datos_ficticios.llegadas import corregir_fechas

    with pytest.raises(ValueError, match="ENT/00001"):
        corregir_fechas.fechas_a_corregir([{"id": 1, "name": "ENT/00007", "date_done": "2026-11-16 08:30:00"}], completo=True)
