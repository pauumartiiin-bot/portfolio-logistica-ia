"""Capa: evaluación. Lee la base de la demo 03 con la clave de lectura y la compara con el escenario, sin escribir nada.

Uso, desde la raíz del repositorio, después de cargar:
    .venv\\Scripts\\python -m datos_ficticios.llegadas.verificar_carga
"""

import sys
from collections import defaultdict

import httpx

from datos_ficticios.cliente_odoo import BASE_DEMO_03, ClienteOdoo, ErrorOdoo
from datos_ficticios.llegadas import escenario
from comun.adaptadores.odoo_adapter import ZONA_DE_LA_TIENDA, hora_utc
from datos_ficticios.llegadas.cargar_odoo import VARIABLE_BASE
from datos_ficticios.negativos.cargar_odoo import fecha_odoo
# Ayudantes de lectura de la demo 02, reutilizados tal cual (D-037)
from datos_ficticios.negativos.verificar_carga import _albaranes, _referencias, _tipo, _usos
from datos_ficticios.verificar_carga import informar

VARIABLE_CLAVE = "ODOO_API_KEY_LECTURA_LLEGADAS"
ESTADOS_NO_HECHOS = ("draft", "waiting", "confirmed", "assigned", "cancel")
"""Todo lo que no está validado, también un borrador o un cancelado que hubiera dejado una carga a medias."""


def comprobar_articulos(odoo: ClienteOdoo) -> bool:
    """Referencia, EAN, descripción y familia: la familia es la categoría de la plantilla."""
    variantes = odoo.buscar("product.product", [], ["default_code", "barcode", "product_tmpl_id"])
    plantillas = {p["id"]: p for p in odoo.buscar("product.template", [], ["id", "name", "categ_id"])}
    categorias = {c["id"]: c["name"] for c in odoo.buscar("product.category", [], ["id", "name"])}
    return informar(
        "artículos (ref., EAN, descripción y familia)",
        [(a.ref_interna, a.ean, a.descripcion, a.familia) for a in escenario.articulos()],
        [
            (
                v["default_code"],
                v["barcode"],
                plantillas[v["product_tmpl_id"]]["name"],
                categorias[plantillas[v["product_tmpl_id"]]["categ_id"]],
            )
            for v in variantes
        ],
    )


def comprobar_movimientos(odoo: ClienteOdoo) -> bool:
    """Documento, artículo, cantidad, tipo y fecha: la del escenario pasada a UTC (D-041), no la de la carga."""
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
            (m.documento, m.ref_interna, abs(m.cantidad), m.tipo.value, fecha_odoo(hora_utc(m.fecha, ZONA_DE_LA_TIENDA)))
            for m in escenario.movimientos()
        ],
        [
            (albaranes[m["picking_id"]]["name"], referencias[m["product_id"]], m["quantity"], _tipo(m, usos), m["date"])
            for m in movimientos
        ],
    )


def comprobar_sin_pendientes(odoo: ClienteOdoo) -> bool:
    """En esta demo todo está validado: un albarán sin validar o cancelado sería un fallo de la carga."""
    return informar("albaranes sin validar", [], [(a["name"],) for a in _albaranes(odoo, ESTADOS_NO_HECHOS).values()])


def comprobar_proveedores(odoo: ClienteOdoo) -> bool:
    socios = odoo.buscar("res.partner", [["supplier_rank", ">", 0]], ["ref", "name"])
    return informar(
        "proveedores", [(p.codigo, p.nombre) for p in escenario.proveedores()], [(s["ref"], s["name"]) for s in socios]
    )


def comprobar_stock(odoo: ClienteOdoo) -> bool:
    """El stock de Odoo tiene que ser la suma de los movimientos del escenario, negativos incluidos."""
    referencias = _referencias(odoo)
    ubicaciones = {
        u["id"]: u["complete_name"]
        for u in odoo.buscar("stock.location", [["usage", "=", "internal"]], ["id", "complete_name"])
    }
    totales: dict[tuple[str, str], float] = defaultdict(float)
    quants = odoo.buscar("stock.quant", [["location_id", "in", list(ubicaciones)]], ["product_id", "location_id", "quantity"])
    for quant in quants:
        totales[(referencias[quant["product_id"]], ubicaciones[quant["location_id"]])] += quant["quantity"]
    return informar(
        "stock por artículo (sin los que están a cero)",
        [(s.ref_interna, s.ubicacion, s.cantidad) for s in escenario.stock_actual() if s.cantidad],
        [(ref, ubicacion, cantidad) for (ref, ubicacion), cantidad in totales.items() if cantidad],
    )


def main() -> int:
    comprobaciones = (comprobar_proveedores, comprobar_articulos, comprobar_movimientos, comprobar_sin_pendientes, comprobar_stock)
    try:
        with ClienteOdoo.desde_env(VARIABLE_CLAVE, VARIABLE_BASE, BASE_DEMO_03) as odoo:
            resultados = [comprobacion(odoo) for comprobacion in comprobaciones]
    except (ErrorOdoo, ValueError, KeyError, httpx.HTTPError) as error:
        print(f"Verificación detenida: {error}")
        return 1
    print("Resultado: todo correcto" if all(resultados) else "Resultado: hay fallos")
    return 0 if all(resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
