"""Capa: evaluación. Adaptador de Odoo probado sin conexión, con respuestas de Odoo simuladas."""

import pytest

from comun.adaptadores import odoo_adapter
from comun.modelo import EstadoEntrada

TABLAS = {
    "res.partner": [{"id": 7, "ref": "ALFA", "name": "Proveedor Demo Alfa S.L."}],
    "product.template": [{"id": 3, "name": "Tejano moto Demo Ruta"}],
    "product.attribute": [{"id": 1, "name": "Talla"}, {"id": 2, "name": "Color"}],
    "product.template.attribute.value": [
        {"id": 31, "name": "38", "attribute_id": 1},
        {"id": 32, "name": "Negro", "attribute_id": 2},
        {"id": 33, "name": "Azul", "attribute_id": 2},
    ],
    "product.product": [
        {"id": 100, "default_code": "TEJ-38-NEG", "barcode": "2000000000015", "product_tmpl_id": 3, "product_template_attribute_value_ids": [31, 32]},
        {"id": 101, "default_code": "TEJ-38-AZU", "barcode": False, "product_tmpl_id": 3, "product_template_attribute_value_ids": [31, 33]},
    ],
    "product.supplierinfo": [
        {"id": 1, "product_id": False, "product_tmpl_id": 3, "partner_id": 7, "product_code": "ALFA-T", "sequence": 5},
        {"id": 2, "product_id": 100, "product_tmpl_id": 3, "partner_id": 7, "product_code": "ALFA-0001", "sequence": 9},
    ],
    "stock.warehouse": [{"id": 1, "name": "MotoDemo Central"}],
    "stock.location": [
        {"id": 8, "complete_name": "WH/Stock", "warehouse_id": 1, "usage": "internal"},
        {"id": 4, "complete_name": "Partners/Vendors", "warehouse_id": False, "usage": "supplier"},
    ],
    "stock.picking.type": [{"id": 1, "warehouse_id": 1}],
    "purchase.order": [{"id": 50, "name": "PC-DEMO-003", "partner_id": 7, "picking_type_id": 1, "state": "purchase"}],
    "purchase.order.line": [
        {"id": 500, "order_id": 50, "product_id": 100, "product_qty": 12.0},
        {"id": 501, "order_id": 50, "product_id": False, "product_qty": 0.0},
    ],
    "stock.picking": [
        {"id": 60, "name": "ENT-DEMO-003", "state": "assigned", "date_done": False},
        {"id": 61, "name": "WH/IN/00009", "state": "assigned", "date_done": False},
        {"id": 62, "name": "ENT-DEMO-002", "state": "done", "date_done": "2026-11-04 19:10:00"},
    ],
    "stock.move": [
        {"picking_id": 60, "product_id": 100, "quantity": 0.0, "picked": False, "location_dest_id": 8, "purchase_line_id": 500},
        {"picking_id": 60, "product_id": 101, "quantity": 12.0, "picked": True, "location_dest_id": 8, "purchase_line_id": False},
        {"picking_id": 61, "product_id": 100, "quantity": 8.0, "picked": False, "location_dest_id": 8, "purchase_line_id": 500},
        {"picking_id": 62, "product_id": 100, "quantity": 5.0, "picked": True, "location_dest_id": 8, "purchase_line_id": False},
    ],
    "stock.quant": [
        {"product_id": 100, "location_id": 8, "quantity": 20.0},
        {"product_id": 100, "location_id": 8, "quantity": 5.0},
        {"product_id": 101, "location_id": 8, "quantity": 0.0},
    ],
    "stock.move.line": [
        {"id": 1, "picking_id": False, "product_id": 100, "quantity_product_uom": 20.0, "location_id": 4, "location_dest_id": 8, "date": "2026-11-04 19:06:00"},
        {"id": 2, "picking_id": 62, "product_id": 100, "quantity_product_uom": 5.0, "location_id": 4, "location_dest_id": 8, "date": "2026-11-04 19:09:59"},
        {"id": 3, "picking_id": 99, "product_id": 100, "quantity_product_uom": 3.0, "location_id": 4, "location_dest_id": 8, "date": "2026-11-04 19:10:00"},
        {"id": 4, "picking_id": 98, "product_id": 100, "quantity_product_uom": 7.0, "location_id": 4, "location_dest_id": 8, "date": "2026-11-04 19:11:00"},
    ],
}


class LectorFalso:
    """Imita la búsqueda de Odoo: aplica solo los filtros de fecha y estado que usa el adaptador."""

    def __init__(self, tablas=TABLAS):
        self.tablas = tablas

    def buscar(self, modelo, dominio, campos):
        filas = self.tablas[modelo]
        for campo, operador, valor in dominio:
            if operador == "<=":
                filas = [f for f in filas if f[campo] <= valor]
        return filas


@pytest.fixture(scope="module")
def datos():
    return odoo_adapter.leer(LectorFalso())


def test_articulos_con_talla_color_ean_y_referencia_del_proveedor(datos):
    negro, azul = sorted(datos.articulos, key=lambda a: a.ref_interna, reverse=True)
    assert (negro.ref_interna, negro.talla, negro.color, negro.ean, negro.ref_proveedor, negro.proveedor) == (
        "TEJ-38-NEG", "38", "Negro", "2000000000015", "ALFA-0001", "ALFA"
    )
    assert azul.ean is None
    assert azul.ref_proveedor == "ALFA-T", "si la variante no tiene referencia propia, vale la de la plantilla"
    assert negro.modelo == azul.modelo
    assert negro.descripcion == "Tejano moto Demo Ruta"


def test_pedido_con_su_proveedor_almacen_y_lineas(datos):
    (pedido,) = datos.pedidos
    assert (pedido.numero, pedido.proveedor, pedido.almacen) == ("PC-DEMO-003", "ALFA", "MotoDemo Central")
    assert [(l.ref_interna, l.cantidad) for l in pedido.lineas] == [("TEJ-38-NEG", 12.0)]


def test_toda_recepcion_sin_validar_o_validada_es_una_entrada_porque_odoo_no_distingue_si_se_conto(datos):
    assert {e.numero for e in datos.entradas} == {"ENT-DEMO-003", "WH/IN/00009", "ENT-DEMO-002"}
    pendiente = next(e for e in datos.entradas if e.numero == "WH/IN/00009")
    assert [(l.ref_interna, l.cantidad) for l in pendiente.lineas] == [("TEJ-38-NEG", 8.0)]


def test_entrada_en_borrador_con_su_pedido_y_solo_lo_registrado(datos):
    entrada = next(e for e in datos.entradas if e.numero == "ENT-DEMO-003")
    assert entrada.estado == EstadoEntrada.BORRADOR
    assert entrada.pedido_base == "PC-DEMO-003"
    assert [(l.ref_interna, l.cantidad, l.ubicacion) for l in entrada.lineas] == [("TEJ-38-AZU", 12.0, "WH/Stock")]


def test_entrada_contabilizada_sin_pedido(datos):
    entrada = next(e for e in datos.entradas if e.numero == "ENT-DEMO-002")
    assert entrada.estado == EstadoEntrada.CONTABILIZADA and entrada.pedido_base is None


def test_stock_sumado_por_variante_y_ubicacion_interna_sin_ceros(datos):
    assert [(s.ref_interna, s.ubicacion, s.cantidad) for s in datos.stock] == [("TEJ-38-NEG", "WH/Stock", 25.0)]


def test_solo_ubicaciones_internas_con_su_almacen(datos):
    assert [(u.codigo, u.almacen) for u in datos.ubicaciones] == [("WH/Stock", "MotoDemo Central")]


def test_stock_antes_de_cada_entrada_contabilizada_sin_la_propia_entrada():
    # La propia entrada (5) queda fuera aunque su hora sea anterior a la de validación; otra recepción del
    # mismo segundo (3) cuenta; una posterior (7), no
    antes = odoo_adapter.leer_stock_antes_de_entradas(LectorFalso())
    assert set(antes) == {"ENT-DEMO-002"}
    assert [(s.ref_interna, s.ubicacion, s.cantidad) for s in antes["ENT-DEMO-002"]] == [("TEJ-38-NEG", "WH/Stock", 23.0)]


def test_una_entrada_contabilizada_sin_fecha_de_validacion_es_un_error():
    tablas = {**TABLAS, "stock.picking": [{"id": 62, "name": "ENT-DEMO-002", "state": "done", "date_done": False}]}
    with pytest.raises(odoo_adapter.ErrorOdoo):
        odoo_adapter.leer_stock_antes_de_entradas(LectorFalso(tablas))


def test_una_linea_de_seccion_del_pedido_no_rompe_la_lectura(datos):
    assert len(datos.pedidos[0].lineas) == 1


def test_una_recepcion_con_lineas_de_dos_pedidos_toma_el_de_la_mayoria():
    tablas = {
        **TABLAS,
        "purchase.order": TABLAS["purchase.order"] + [{"id": 51, "name": "PC-DEMO-009", "partner_id": 7, "picking_type_id": 1, "state": "purchase"}],
        "purchase.order.line": TABLAS["purchase.order.line"]
        + [{"id": 510, "order_id": 51, "product_id": 101, "product_qty": 1.0}, {"id": 511, "order_id": 51, "product_id": 100, "product_qty": 1.0}],
        "stock.picking": [{"id": 63, "name": "WH/IN/00063", "state": "assigned", "date_done": False}],
        "stock.move": [
            {"picking_id": 63, "product_id": 100, "quantity": 1.0, "location_dest_id": 8, "purchase_line_id": 500},
            {"picking_id": 63, "product_id": 101, "quantity": 1.0, "location_dest_id": 8, "purchase_line_id": 510},
            {"picking_id": 63, "product_id": 100, "quantity": 1.0, "location_dest_id": 8, "purchase_line_id": 511},
        ],
    }
    (entrada,) = odoo_adapter.leer(LectorFalso(tablas)).entradas
    assert entrada.pedido_base == "PC-DEMO-009"


def test_el_lector_pide_tambien_lo_archivado():
    import httpx

    enviados = []

    def manejador(peticion):
        import json

        enviados.append(json.loads(peticion.content))
        return httpx.Response(200, json=[])

    http = httpx.Client(transport=httpx.MockTransport(manejador), base_url="http://localhost:8069")
    odoo_adapter.LectorOdoo("http://localhost:8069", "motodemo", "clave", http=http).buscar("product.product", [], ["id"])
    assert enviados[0]["context"] == {"active_test": False}


def test_el_lector_rechaza_cualquier_metodo_que_no_sea_de_lectura():
    lector = odoo_adapter.LectorOdoo("http://localhost:8069", "motodemo", "clave-de-prueba")
    for metodo in ("write", "create", "unlink", "button_validate", "action_apply_inventory"):
        with pytest.raises(PermissionError):
            lector.llamar("stock.picking", metodo, ids=[1])


def test_una_ubicacion_archivada_no_se_lista_pero_sirve_para_el_historial():
    archivada = {"id": 9, "complete_name": "WH/Entrada antigua", "warehouse_id": 1, "usage": "internal", "active": False}
    tablas = {**TABLAS, "stock.location": TABLAS["stock.location"] + [archivada]}
    tablas["stock.move.line"] = TABLAS["stock.move.line"] + [
        {"id": 5, "picking_id": False, "product_id": 100, "quantity_product_uom": 4.0, "location_id": 4, "location_dest_id": 9, "date": "2026-11-01 10:00:00"}
    ]
    assert [u.codigo for u in odoo_adapter.leer(LectorFalso(tablas)).ubicaciones] == ["WH/Stock"]
    antes = odoo_adapter.leer_stock_antes_de_entradas(LectorFalso(tablas))["ENT-DEMO-002"]
    assert ("TEJ-38-NEG", "WH/Entrada antigua", 4.0) in [(s.ref_interna, s.ubicacion, s.cantidad) for s in antes]
