"""Capa: evaluación. Lee la base de la demo 02 con la clave de lectura y la compara con el escenario, sin escribir nada.

Uso, desde la raíz del repositorio, después de cargar:
    .venv\\Scripts\\python -m datos_ficticios.negativos.verificar_carga
"""

import sys
from collections import defaultdict

import httpx

from comun.modelo import EstadoMovimiento, TipoMovimiento
from datos_ficticios.cliente_odoo import BASE_DEMO_02, ClienteOdoo, ErrorOdoo
from datos_ficticios.negativos import escenario
from datos_ficticios.negativos.cargar_odoo import CODIGOS_DE_CANAL, VARIABLE_BASE, codigo_corto, fecha_odoo
from datos_ficticios.verificar_carga import informar

VARIABLE_CLAVE = "ODOO_API_KEY_LECTURA_NEGATIVOS"
ESTADOS_SIN_VALIDAR = ("confirmed", "assigned", "waiting")
TIPO_SEGUN_UBICACIONES = {
    ("supplier", "internal"): TipoMovimiento.ENTRADA_COMPRA,
    ("customer", "internal"): TipoMovimiento.DEVOLUCION_CLIENTE,
    ("internal", "customer"): TipoMovimiento.SALIDA_VENTA,
    ("internal", "transit"): TipoMovimiento.TRASPASO_SALIDA,
    ("transit", "internal"): TipoMovimiento.TRASPASO_ENTRADA,
}
"""De dónde sale y adónde va el material dice qué movimiento es; así lo leerá también el adaptador."""
TIPO_DESCONOCIDO = "desconocido"


def _referencias(odoo: ClienteOdoo) -> dict[int, str]:
    return {p["id"]: p["default_code"] for p in odoo.buscar("product.product", [], ["id", "default_code"])}


def _albaranes(odoo: ClienteOdoo, estados: tuple[str, ...]) -> dict[int, dict]:
    campos = ["id", "name", "picking_type_id", "scheduled_date"]
    return {f["id"]: f for f in odoo.buscar("stock.picking", [["state", "in", list(estados)]], campos)}


def _usos(odoo: ClienteOdoo) -> dict[int, str]:
    """Uso de cada ubicación, también de las archivadas."""
    filas = odoo.buscar("stock.location", [], ["id", "usage"], context={"active_test": False})
    return {f["id"]: f["usage"] for f in filas}


def _tipo(movimiento: dict, usos: dict[int, str]) -> str:
    tipo = TIPO_SEGUN_UBICACIONES.get((usos[movimiento["location_id"]], usos[movimiento["location_dest_id"]]))
    return tipo.value if tipo else TIPO_DESCONOCIDO


def comprobar_articulos(odoo: ClienteOdoo) -> bool:
    variantes = odoo.buscar("product.product", [], ["default_code", "barcode", "product_tmpl_id"])
    plantillas = {p["id"]: p["name"] for p in odoo.buscar("product.template", [], ["id", "name"])}
    return informar(
        "artículos (ref., EAN y descripción)",
        [(a.ref_interna, a.ean, a.descripcion) for a in escenario.articulos()],
        [(v["default_code"], v["barcode"], plantillas[v["product_tmpl_id"]]) for v in variantes],
    )


def comprobar_stock(odoo: ClienteOdoo) -> bool:
    """El stock de Odoo tiene que ser la suma de los movimientos del escenario, negativos incluidos."""
    referencias = _referencias(odoo)
    ubicaciones = {u["id"]: u["complete_name"] for u in odoo.buscar("stock.location", [["usage", "=", "internal"]], ["id", "complete_name"])}
    totales: dict[tuple[str, str], float] = defaultdict(float)
    for quant in odoo.buscar("stock.quant", [["location_id", "in", list(ubicaciones)]], ["product_id", "location_id", "quantity"]):
        totales[(referencias[quant["product_id"]], ubicaciones[quant["location_id"]])] += quant["quantity"]
    return informar(
        "stock por artículo (sin los que están a cero)",
        [(s.ref_interna, s.ubicacion, s.cantidad) for s in escenario.stock_actual() if s.cantidad],
        [(ref, ubicacion, cantidad) for (ref, ubicacion), cantidad in totales.items() if cantidad],
    )


def comprobar_movimientos_hechos(odoo: ClienteOdoo) -> bool:
    """Documento, artículo, cantidad, tipo y fecha: la fecha tiene que ser la del escenario, no la de la carga."""
    referencias, usos = _referencias(odoo), _usos(odoo)
    albaranes = _albaranes(odoo, ("done",))
    movimientos = odoo.buscar(
        "stock.move",
        [["picking_id", "in", list(albaranes)]],
        ["picking_id", "product_id", "quantity", "date", "location_id", "location_dest_id"],
    )
    return informar(
        "movimientos hechos, con su tipo y su fecha",
        [
            (m.documento, m.ref_interna, abs(m.cantidad), m.tipo.value, fecha_odoo(m.fecha))
            for m in escenario.movimientos()
            if m.estado == EstadoMovimiento.HECHO
        ],
        [
            (albaranes[m["picking_id"]]["name"], referencias[m["product_id"]], m["quantity"], _tipo(m, usos), m["date"])
            for m in movimientos
        ],
    )


def comprobar_pendientes(odoo: ClienteOdoo) -> bool:
    """De lo pendiente se compara la cantidad pedida, no la reservada: esa la cambia el planificador de Odoo (D-027)."""
    referencias, usos = _referencias(odoo), _usos(odoo)
    albaranes = _albaranes(odoo, ESTADOS_SIN_VALIDAR)
    movimientos = odoo.buscar(
        "stock.move",
        [["picking_id", "in", list(albaranes)]],
        ["picking_id", "product_id", "product_uom_qty", "location_id", "location_dest_id"],
    )
    return informar(
        "pendientes de registrar, con su tipo y su fecha prevista",
        [
            (m.documento, m.ref_interna, abs(m.cantidad), m.tipo.value, fecha_odoo(m.fecha))
            for m in escenario.movimientos()
            if m.estado == EstadoMovimiento.PENDIENTE
        ],
        [
            (
                albaranes[m["picking_id"]]["name"],
                referencias[m["product_id"]],
                m["product_uom_qty"],
                _tipo(m, usos),
                albaranes[m["picking_id"]]["scheduled_date"],
            )
            for m in movimientos
        ],
    )


def comprobar_canales(odoo: ClienteOdoo) -> bool:
    """Cada venta tiene que estar en el tipo de operación de su canal."""
    tipos = odoo.buscar("stock.picking.type", [], ["id", "sequence_code"])
    codigos = {t["id"]: codigo_corto(t["sequence_code"]) for t in tipos}
    de_canal = set(CODIGOS_DE_CANAL.values())
    return informar(
        "ventas por canal",
        [(d.numero, CODIGOS_DE_CANAL[d.canal]) for d in escenario.documentos() if d.tipo == TipoMovimiento.SALIDA_VENTA],
        [
            (a["name"], codigos[a["picking_type_id"]])
            for a in _albaranes(odoo, ("done",)).values()
            if codigos[a["picking_type_id"]] in de_canal
        ],
    )


def comprobar_pedidos(odoo: ClienteOdoo) -> bool:
    socios = {s["id"]: s["ref"] for s in odoo.buscar("res.partner", [["ref", "!=", False]], ["ref"])}
    pedidos = odoo.buscar("purchase.order", [], ["id", "name", "partner_id", "state", "date_approve"])
    return informar(
        "pedidos de compra confirmados, con su fecha",
        [(p.numero, p.proveedor, "purchase", fecha_odoo(p.fecha_pedido)) for p in escenario.pedidos()],
        [(p["name"], socios[p["partner_id"]], p["state"], p["date_approve"]) for p in pedidos],
    )


def main() -> int:
    comprobaciones = (
        comprobar_articulos,
        comprobar_pedidos,
        comprobar_movimientos_hechos,
        comprobar_pendientes,
        comprobar_canales,
        comprobar_stock,
    )
    try:
        with ClienteOdoo.desde_env(VARIABLE_CLAVE, VARIABLE_BASE, BASE_DEMO_02) as odoo:
            resultados = [comprobacion(odoo) for comprobacion in comprobaciones]
    except (ErrorOdoo, ValueError, KeyError, httpx.HTTPError) as error:
        print(f"Verificación detenida: {error}")
        return 1
    print("Resultado: todo correcto" if all(resultados) else "Resultado: hay fallos")
    return 0 if all(resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
