"""Capa: evaluación. Lectura del historial de un almacén para la demo 02, con respuestas de Odoo simuladas."""

from datetime import datetime

import pytest

from comun.adaptadores import odoo_adapter
from comun.modelo import Canal, EstadoMovimiento, TipoMovimiento

DESDE = datetime(2026, 3, 1)
UNIDAD = 1
CAJA = 2

ALBARANES = (
    # id, nombre, tipo de operación, fecha prevista
    (60, "ENT/1", 1, "2026-03-01 09:00:00"),
    (61, "WEB/1", 3, "2026-03-04 08:00:00"),
    (62, "TPV/1", 4, "2026-03-07 08:00:00"),
    (63, "TRE/1", 1, "2026-10-22 15:00:00"),
    (64, "TRS/1", 2, "2026-06-25 16:00:00"),
    (65, "DEV/1", 1, "2026-04-14 17:00:00"),
    (66, "ENT/2", 1, "2026-10-20 10:00:00"),
    (67, "ZON/1", 2, "2026-05-01 10:00:00"),
    (68, "ENT/0", 1, "2025-10-15 10:00:00"),
    (69, "TRE/2", 1, "2026-07-01 10:00:00"),
    (70, "DVP/1", 2, "2026-05-10 10:00:00"),
    (71, "ENT/3", 1, "2025-12-01 10:00:00"),
    (72, "ENT/4", 1, False),
    (73, "IN2/1", 1, "2026-06-01 10:00:00"),
    (74, "IN2/2", 1, "2026-06-01 11:00:00"),
)
MOVIMIENTOS = (
    # id, albarán, cantidad pedida, cantidad hecha, origen, destino, fecha, estado, línea de pedido, referencia
    (1, 60, 10, 10, 4, 8, "2026-03-02 10:00:00", "done", 500, "ENT/1"),
    (2, 61, 3, 3, 8, 5, "2026-03-04 09:00:00", "done", False, "WEB/1"),
    (3, 62, 2, 2, 8, 5, "2026-03-07 12:00:00", "done", False, "TPV/1"),
    (4, 63, 5, 0, 6, 8, "2026-11-05 08:00:00", "assigned", False, "TRE/1"),
    (5, 64, 2, 2, 8, 6, "2026-06-25 16:00:00", "done", False, "TRS/1"),
    (6, 65, 1, 1, 5, 8, "2026-04-14 17:00:00", "done", False, "DEV/1"),
    (7, 66, 7, 3, 4, 8, "2026-11-05 08:00:00", "confirmed", 500, "ENT/2"),
    (8, 67, 4, 4, 8, 10, "2026-05-01 10:00:00", "done", False, "ZON/1"),
    (9, 68, 6, 6, 4, 8, "2025-10-15 10:00:00", "done", False, "ENT/0"),
    (10, 60, 9, 0, 4, 8, "2026-03-02 10:00:00", "cancel", False, "ENT/1"),
    (11, False, 2, 2, 11, 8, "2026-08-01 10:00:00", "done", False, "Ajuste de inventario"),
    (12, 69, 3, 3, 9, 8, "2026-07-01 10:00:00", "done", False, "TRE/2"),
    (13, False, 5, 5, 4, 9, "2026-07-02 10:00:00", "done", False, "TDA/IN/1"),
    (14, 70, 2, 2, 8, 4, "2026-05-10 10:00:00", "done", False, "DVP/1"),
    (15, 71, 4, 0, 4, 8, "2026-11-05 08:00:00", "assigned", False, "ENT/3"),
    (16, 72, 3, 0, 4, 8, "2026-10-30 08:00:00", "assigned", False, "ENT/4"),
    (17, False, 1, 1, 8, 11, "2026-09-01 10:00:00", "done", False, "Merma: visera rota"),
    (18, 73, 4, 4, 4, 12, "2026-06-01 10:00:00", "done", False, "IN2/1"),
    (19, 74, 4, 4, 12, 8, "2026-06-01 11:00:00", "done", False, "IN2/2"),
)


def _movimiento(i, albaran, pedida, hecha, origen, destino, fecha, estado, linea, referencia, uom=UNIDAD, producto=100):
    tipos = {a[0]: a[2] for a in ALBARANES}
    return {
        "id": i, "picking_id": albaran, "picking_type_id": tipos.get(albaran, False), "product_id": producto,
        "uom_id": uom, "product_uom_qty": pedida, "quantity": hecha, "location_id": origen,
        "location_dest_id": destino, "date": fecha, "state": estado, "purchase_line_id": linea, "reference": referencia,
    }


TABLAS = {
    "res.partner": [{"id": 7, "ref": "ALFA", "name": "Proveedor Demo Alfa S.L."}],
    "product.template": [{"id": 3, "name": "Casco Demo"}],
    "product.attribute": [{"id": 1, "name": "Talla"}, {"id": 2, "name": "Color"}],
    "product.template.attribute.value": [
        {"id": 31, "name": "M", "attribute_id": 1},
        {"id": 32, "name": "Negro", "attribute_id": 2},
    ],
    "product.product": [
        {"id": 100, "default_code": "CAS-M-NEG", "barcode": False, "product_tmpl_id": 3, "product_template_attribute_value_ids": [31, 32], "uom_id": UNIDAD},
    ],
    "product.supplierinfo": [],
    "stock.warehouse": [{"id": 1, "name": "MotoDemo Central", "code": "WH"}, {"id": 2, "name": "MotoDemo Tienda", "code": "TDA"}],
    "stock.location": [
        {"id": 8, "complete_name": "WH/Stock", "warehouse_id": 1, "usage": "internal", "active": True},
        {"id": 10, "complete_name": "WH/Stock/Zona", "warehouse_id": 1, "usage": "internal", "active": True},
        {"id": 12, "complete_name": "WH/Entrada", "warehouse_id": 1, "usage": "internal", "active": False},
        {"id": 9, "complete_name": "TDA/Stock", "warehouse_id": 2, "usage": "internal", "active": True},
        {"id": 4, "complete_name": "Vendors", "warehouse_id": False, "usage": "supplier", "active": True},
        {"id": 5, "complete_name": "Customers", "warehouse_id": False, "usage": "customer", "active": True},
        {"id": 6, "complete_name": "Tránsito", "warehouse_id": False, "usage": "transit", "active": True},
        {"id": 11, "complete_name": "Inventory adjustment", "warehouse_id": False, "usage": "inventory", "active": True},
        {"id": 13, "complete_name": "Production", "warehouse_id": False, "usage": "production", "active": True},
    ],
    "stock.picking.type": [
        {"id": 1, "sequence_code": "WH/IN/"},
        {"id": 2, "sequence_code": "WH/OUT/"},
        {"id": 3, "sequence_code": "WEB"},
        {"id": 4, "sequence_code": "WH/TPV/"},
    ],
    "purchase.order": [{"id": 50, "name": "PC-118"}],
    "purchase.order.line": [{"id": 500, "order_id": 50}],
    "stock.picking": [
        {"id": i, "name": nombre, "picking_type_id": tipo, "scheduled_date": prevista} for i, nombre, tipo, prevista in ALBARANES
    ],
    "stock.move": [_movimiento(*fila) for fila in MOVIMIENTOS],
    "stock.quant": [
        {"product_id": 100, "location_id": 8, "quantity": 5.0},
        {"product_id": 100, "location_id": 10, "quantity": 1.0},
        {"product_id": 100, "location_id": 9, "quantity": 4.0},
    ],
}


class LectorFalso:
    """Devuelve las tablas enteras: el adaptador tiene que filtrar por su cuenta. Guarda los dominios pedidos."""

    def __init__(self, tablas=TABLAS) -> None:
        self.tablas = tablas
        self.dominios: dict[str, list] = {}

    def buscar(self, modelo, dominio, campos):
        self.dominios[modelo] = dominio
        return [dict(fila) for fila in self.tablas[modelo]]


def _con_movimiento(**cambios):
    """Las tablas con un movimiento más, que debería detener la lectura."""
    extra = _movimiento(99, False, 2, 2, 4, 8, "2026-09-09 10:00:00", "done", False, "PROBLEMA")
    return {**TABLAS, "stock.move": [*TABLAS["stock.move"], {**extra, **cambios}]}


@pytest.fixture(scope="module")
def leido():
    return odoo_adapter.leer_negativos(LectorFalso(), DESDE)


def _por_documento(datos):
    return {m.documento: m for m in datos.movimientos}


def test_cada_movimiento_tiene_su_tipo_y_su_signo_segun_de_donde_viene_y_adonde_va(leido):
    resumen = {d: (m.tipo, m.cantidad) for d, m in _por_documento(leido).items()}

    assert resumen == {
        "ENT/1": (TipoMovimiento.ENTRADA_COMPRA, 10),
        "WEB/1": (TipoMovimiento.SALIDA_VENTA, -3),
        "TPV/1": (TipoMovimiento.SALIDA_VENTA, -2),
        "TRE/1": (TipoMovimiento.TRASPASO_ENTRADA, 5),
        "TRS/1": (TipoMovimiento.TRASPASO_SALIDA, -2),
        "DEV/1": (TipoMovimiento.DEVOLUCION_CLIENTE, 1),
        "ENT/2": (TipoMovimiento.ENTRADA_COMPRA, 7),
        "Ajuste de inventario": (TipoMovimiento.AJUSTE, 2),
        "TRE/2": (TipoMovimiento.TRASPASO_ENTRADA, 3),
        "DVP/1": (TipoMovimiento.DEVOLUCION_PROVEEDOR, -2),
        "ENT/3": (TipoMovimiento.ENTRADA_COMPRA, 4),
        "ENT/4": (TipoMovimiento.ENTRADA_COMPRA, 3),
        "Merma: visera rota": (TipoMovimiento.AJUSTE, -1),
        "IN2/1": (TipoMovimiento.ENTRADA_COMPRA, 4),
    }


def test_el_canal_sale_del_tipo_de_operacion_de_la_venta(leido):
    movimientos = _por_documento(leido)

    assert (movimientos["WEB/1"].canal, movimientos["TPV/1"].canal) == (Canal.WEB, Canal.TIENDA)
    assert movimientos["TRS/1"].canal is None


def test_lo_pendiente_lleva_la_cantidad_pedida_y_la_fecha_prevista(leido):
    movimientos = _por_documento(leido)

    assert movimientos["ENT/2"].estado == EstadoMovimiento.PENDIENTE
    assert movimientos["ENT/2"].cantidad == 7
    assert movimientos["TRE/1"].fecha == datetime(2026, 10, 22, 15)
    assert movimientos["ENT/1"].estado == EstadoMovimiento.HECHO
    assert movimientos["ENT/1"].fecha == datetime(2026, 3, 2, 10)


def test_un_pendiente_sin_fecha_prevista_usa_la_del_movimiento(leido):
    assert _por_documento(leido)["ENT/4"].fecha == datetime(2026, 10, 30, 8)


def test_un_pendiente_atrasado_sale_aunque_su_fecha_sea_anterior_al_periodo(leido):
    pendiente = _por_documento(leido)["ENT/3"]

    assert pendiente.estado == EstadoMovimiento.PENDIENTE
    assert pendiente.fecha < DESDE


def test_el_pedido_base_sale_de_la_linea_de_pedido(leido):
    movimientos = _por_documento(leido)

    assert (movimientos["ENT/1"].documento_base, movimientos["ENT/2"].documento_base) == ("PC-118", "PC-118")
    assert movimientos["DEV/1"].documento_base is None


def test_queda_fuera_lo_hecho_antes_de_la_fecha_lo_cancelado_y_lo_que_no_mueve_el_stock_del_almacen(leido):
    documentos = set(_por_documento(leido))

    assert "ENT/0" not in documentos  # hecho antes del periodo
    assert "ZON/1" not in documentos  # entre dos zonas del mismo almacén
    assert "TDA/IN/1" not in documentos  # en otro almacén
    assert len(leido.movimientos) == 14  # la línea cancelada de ENT/1 tampoco cuenta


def test_una_recepcion_en_dos_pasos_cuenta_una_sola_vez(leido):
    documentos = [m.documento for m in leido.movimientos]

    assert "IN2/1" in documentos
    assert "IN2/2" not in documentos


def test_otro_almacen_cuenta_como_traspaso(leido):
    assert _por_documento(leido)["TRE/2"].tipo == TipoMovimiento.TRASPASO_ENTRADA


def test_el_stock_y_las_ubicaciones_son_solo_las_del_almacen(leido):
    assert {(s.ubicacion, s.cantidad) for s in leido.stock} == {("WH/Stock", 5), ("WH/Stock/Zona", 1)}
    assert {u.codigo for u in leido.ubicaciones} == {"WH/Stock", "WH/Stock/Zona"}
    assert {m.almacen for m in leido.movimientos} == {"MotoDemo Central"}


def test_los_movimientos_van_en_orden_de_fecha(leido):
    fechas = [m.fecha for m in leido.movimientos]

    assert fechas == sorted(fechas)


def test_solo_se_piden_los_movimientos_del_almacen_y_del_periodo():
    lector = LectorFalso()

    odoo_adapter.leer_negativos(lector, DESDE)

    dominio = lector.dominios["stock.move"]
    assert ["location_id.warehouse_id", "=", 1] in dominio
    assert ["location_dest_id.warehouse_id", "=", 1] in dominio
    assert ["date", ">=", "2026-03-01 00:00:00"] in dominio
    assert lector.dominios["stock.picking"][0][:2] == ["id", "in"]


@pytest.mark.parametrize(
    ("cambios", "motivo"),
    [
        ({"location_id": 13}, "de production a internal"),
        ({"uom_id": CAJA}, "unidad distinta"),
        ({"product_id": 999}, "no ve"),
    ],
)
def test_un_movimiento_que_no_se_puede_traducir_sin_riesgo_detiene_la_lectura(cambios, motivo):
    with pytest.raises(odoo_adapter.ErrorOdoo, match=motivo):
        odoo_adapter.leer_negativos(LectorFalso(_con_movimiento(**cambios)), DESDE)


def test_un_almacen_que_no_existe_se_dice():
    with pytest.raises(odoo_adapter.ErrorOdoo, match="XX"):
        odoo_adapter.leer_negativos(LectorFalso(), DESDE, codigo_almacen="XX")


def test_el_lector_va_a_127_0_0_1_en_lugar_de_localhost():
    lector = odoo_adapter.LectorOdoo("http://localhost:8069", "motodemo02", "clave-de-prueba")

    assert str(lector._http.base_url).startswith("http://127.0.0.1:8069")


def test_sin_configuracion_el_lector_dice_que_variables_faltan(monkeypatch):
    monkeypatch.setattr(odoo_adapter, "load_dotenv", lambda *_: None)
    for variable in ("ODOO_URL", "ODOO_DB_PRUEBA", "ODOO_CLAVE_PRUEBA"):
        monkeypatch.delenv(variable, raising=False)

    with pytest.raises(odoo_adapter.ErrorOdoo, match="ODOO_DB_PRUEBA"):
        odoo_adapter.LectorOdoo.desde_env("ODOO_DB_PRUEBA", "ODOO_CLAVE_PRUEBA")
