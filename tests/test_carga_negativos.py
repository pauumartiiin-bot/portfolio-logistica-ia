"""Capa: evaluación. Las piezas sin Odoo de la carga de la demo 02: destino, fechas, rutas y tipos de operación."""

from datetime import datetime

import pytest

from comun.modelo import Canal, EstadoMovimiento, TipoMovimiento
from datos_ficticios import cliente_odoo
from datos_ficticios.negativos import cargar_odoo
from datos_ficticios.negativos.escenario import Documento

ENTORNO = cargar_odoo.Entorno(
    stock=6,
    clientes=2,
    proveedores=1,
    transito=4,
    tipo_recepcion=10,
    tipo_entrega=20,
    tipos_de_canal={Canal.WEB: 30, Canal.TIENDA: 40},
)
TIPOS_DE_SERIE = [
    {"id": 10, "code": "incoming", "sequence_code": "WH/IN/"},
    {"id": 20, "code": "outgoing", "sequence_code": "WH/OUT/"},
    {"id": 25, "code": "internal", "sequence_code": False},
]


def _documento(tipo: TipoMovimiento, canal: Canal | None = None) -> Documento:
    return Documento(numero="X/00001", fecha=datetime(2026, 3, 14, 10, 30), tipo=tipo, lineas=(("CIN-M-NEG", 1),), canal=canal)


def test_cada_cargador_admite_solo_su_base():
    cliente_odoo.comprobar_destino("http://localhost:8069", "motodemo")
    cliente_odoo.comprobar_destino("http://127.0.0.1:8069", "motodemo02", cliente_odoo.BASE_DEMO_02)


def test_el_cargador_de_la_demo_01_no_puede_escribir_en_la_base_de_la_demo_02():
    with pytest.raises(ValueError, match="motodemo02"):
        cliente_odoo.comprobar_destino("http://localhost:8069", "motodemo02")
    with pytest.raises(ValueError, match="motodemo02"):
        cliente_odoo.ClienteOdoo("http://localhost:8069", "motodemo02", "clave-de-prueba")


def test_el_cargador_de_la_demo_02_no_puede_escribir_en_la_base_de_la_demo_01():
    with pytest.raises(ValueError, match="motodemo02"):
        cliente_odoo.comprobar_destino("http://localhost:8069", "motodemo", cliente_odoo.BASE_DEMO_02)


@pytest.mark.parametrize(
    "url",
    [
        "https://erp.example.com",
        "https://localhost:8069",
        "http://usuario:secreto@localhost:8069",
        "http://[::1]:8069",
    ],
)
def test_el_cliente_rechaza_otro_servidor_y_no_repite_la_direccion_en_el_error(url):
    with pytest.raises(ValueError) as error:
        cliente_odoo.comprobar_destino(url, "motodemo")
    assert "secreto" not in str(error.value)


def test_un_tipo_de_canal_que_no_es_una_entrega_se_rechaza():
    """Al crearlo a mano es fácil dejarlo como recepción, que es lo que Odoo propone."""
    filas = [*TIPOS_DE_SERIE, {"id": 30, "code": "incoming", "sequence_code": "WEB"}, {"id": 40, "code": "outgoing", "sequence_code": "TPV"}]

    with pytest.raises(ValueError, match="Ventas web") as error:
        cargar_odoo.elegir_tipos(filas)
    assert "Entrega" in str(error.value)
    assert "Ventas tienda" not in str(error.value)


def test_si_el_almacen_no_tiene_los_tipos_de_serie_se_dice():
    filas = [{"id": 30, "code": "outgoing", "sequence_code": "WEB"}, {"id": 40, "code": "outgoing", "sequence_code": "TPV"}]

    with pytest.raises(ValueError, match="de serie"):
        cargar_odoo.elegir_tipos(filas)


def test_el_coste_de_cada_articulo_es_el_de_su_modelo():
    costes = cargar_odoo.costes_por_articulo()

    assert costes["CIN-M-NEG"] == 95.0
    assert costes["PTV-42-AZU"] == 50.0
    assert len(costes) == 27


def test_la_fecha_va_en_el_formato_de_odoo():
    assert cargar_odoo.fecha_odoo(datetime(2026, 3, 14, 10, 30)) == "2026-03-14 10:30:00"


def test_los_movimientos_se_agrupan_por_cantidad_para_escribir_menos_veces():
    movimientos = [
        {"id": 1, "product_uom_qty": 2.0},
        {"id": 2, "product_uom_qty": 1.0},
        {"id": 3, "product_uom_qty": 2.0},
    ]

    assert cargar_odoo.agrupar_por_cantidad(movimientos) == {2.0: [1, 3], 1.0: [2]}


@pytest.mark.parametrize(
    ("tipo", "canal", "ruta"),
    [
        (TipoMovimiento.SALIDA_VENTA, Canal.WEB, (30, 6, 2)),
        (TipoMovimiento.SALIDA_VENTA, Canal.TIENDA, (40, 6, 2)),
        (TipoMovimiento.DEVOLUCION_CLIENTE, None, (10, 2, 6)),
        (TipoMovimiento.TRASPASO_SALIDA, None, (20, 6, 4)),
        (TipoMovimiento.TRASPASO_ENTRADA, None, (10, 4, 6)),
        (TipoMovimiento.ENTRADA_COMPRA, None, (10, 1, 6)),
    ],
)
def test_cada_tipo_de_movimiento_tiene_su_tipo_de_operacion_y_sus_ubicaciones(tipo, canal, ruta):
    assert cargar_odoo.ruta(_documento(tipo, canal), ENTORNO) == ruta


def test_se_reconocen_los_tipos_de_operacion_de_canal():
    # Odoo devuelve el prefijo entero; el que se teclea a mano puede venir con o sin almacén y barras
    filas = [*TIPOS_DE_SERIE, {"id": 30, "code": "outgoing", "sequence_code": "WEB"}, {"id": 40, "code": "outgoing", "sequence_code": "WH/TPV/"}]

    assert cargar_odoo.elegir_tipos(filas) == (10, 20, {Canal.WEB: 30, Canal.TIENDA: 40})


@pytest.mark.parametrize(
    ("prefijo", "codigo"),
    [("WH/OUT/", "OUT"), ("WEB", "WEB"), ("web/", "WEB"), ("WH/TPV/", "TPV"), (False, ""), ("", "")],
)
def test_el_codigo_corto_sale_del_prefijo_de_la_secuencia(prefijo, codigo):
    assert cargar_odoo.codigo_corto(prefijo) == codigo


def test_si_falta_un_tipo_de_canal_se_dice_cual_y_donde_crearlo():
    filas = [*TIPOS_DE_SERIE, {"id": 30, "code": "outgoing", "sequence_code": "WEB"}]

    with pytest.raises(ValueError, match="TPV") as error:
        cargar_odoo.elegir_tipos(filas)
    assert "odoo/README.md" in str(error.value)


def test_el_estado_pendiente_no_se_valida():
    pendiente = Documento("TRE/00002", datetime(2026, 10, 22, 15), TipoMovimiento.TRASPASO_ENTRADA, (("CHT-M-NEG", 5),), EstadoMovimiento.PENDIENTE)

    assert cargar_odoo.se_valida(pendiente) is False
    assert cargar_odoo.se_valida(_documento(TipoMovimiento.SALIDA_VENTA, Canal.WEB)) is True


@pytest.mark.parametrize(
    ("url", "esperada"),
    [
        ("http://localhost:8069", "http://127.0.0.1:8069"),
        ("http://127.0.0.1:8069", "http://127.0.0.1:8069"),
        ("http://localhost", "http://127.0.0.1"),
    ],
)
def test_el_cliente_evita_localhost_porque_en_windows_cada_llamada_tarda_dos_segundos(url, esperada):
    assert cliente_odoo.direccion_directa(url) == esperada
