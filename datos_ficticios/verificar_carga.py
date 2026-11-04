"""Capa: evaluación. Lee Odoo con la clave de lectura y lo compara con el catálogo, sin escribir nada.

Además comprueba que Odoo rechaza a esa clave modificar y borrar. Esas peticiones no cambian datos aunque
se aceptaran: `write` repite el valor actual, y `unlink` va contra un pedido confirmado, que Odoo protege de borrado.

Lanzarlo justo después de cargar: la recepción a mano del pedido PC-DEMO-008 cambia luego ese pedido y su stock.

Uso, desde la raíz del repositorio:
    .venv\\Scripts\\python -m datos_ficticios.verificar_carga
"""

import sys
from collections import Counter, defaultdict
from collections.abc import Iterable

from comun.modelo import EstadoEntrada
from datos_ficticios import catalogo
from datos_ficticios.cliente_odoo import ClienteOdoo, ErrorOdoo

ESTADOS_ODOO = {EstadoEntrada.BORRADOR: "assigned", EstadoEntrada.CONTABILIZADA: "done"}
DIFERENCIAS_A_MOSTRAR = 8
OPERACIONES = ("read", "write", "create", "unlink")
MODELOS_SOLO_LECTURA = ("purchase.order", "purchase.order.line", "stock.picking", "stock.move", "stock.quant")
MODELO_CON_ESCRITURA = "stock.move.line"


def informar(nombre: str, esperado: Iterable[tuple], real: Iterable[tuple]) -> bool:
    """Compara contando repeticiones: una fila duplicada en Odoo también es un fallo."""
    filas_esperadas, filas_reales = Counter(esperado), Counter(real)
    if filas_esperadas == filas_reales:
        print(f"  OK     {nombre}: {filas_esperadas.total()} coinciden")
        return True
    print(f"  FALLO  {nombre}")
    diferencias = (
        ("falta en Odoo", filas_esperadas - filas_reales),
        ("sobra en Odoo", filas_reales - filas_esperadas),
    )
    for titulo, filas in diferencias:
        for fila in sorted(filas.elements(), key=str)[:DIFERENCIAS_A_MOSTRAR]:
            print(f"         {titulo}: {fila}")
    return False


def _referencias(odoo: ClienteOdoo) -> dict[int, str]:
    return {p["id"]: p["default_code"] for p in odoo.buscar("product.product", [], ["id", "default_code"])}


def _ubicaciones(odoo: ClienteOdoo) -> dict[int, str]:
    return {u["id"]: u["complete_name"] for u in odoo.buscar("stock.location", [], ["id", "complete_name"])}


def comprobar_articulos(odoo: ClienteOdoo) -> bool:
    variantes = odoo.buscar("product.product", [], ["default_code", "barcode", "product_tmpl_id"])
    plantillas = {p["id"]: p["name"] for p in odoo.buscar("product.template", [], ["id", "name"])}
    return informar(
        "artículos (ref., EAN y descripción)",
        [(a.ref_interna, a.ean, a.descripcion) for a in catalogo.articulos()],
        [(v["default_code"], v["barcode"], plantillas[v["product_tmpl_id"]]) for v in variantes],
    )


def comprobar_proveedores(odoo: ClienteOdoo) -> bool:
    filas = odoo.buscar("res.partner", [["ref", "!=", False]], ["ref", "name"])
    referencias = _referencias(odoo)
    socios = {s["id"]: s["ref"] for s in filas}
    ref_proveedor = odoo.buscar("product.supplierinfo", [], ["partner_id", "product_id", "product_code"])
    return all(
        (
            informar(
                "proveedores",
                [(p.codigo, p.nombre) for p in catalogo.proveedores()],
                [(s["ref"], s["name"]) for s in filas],
            ),
            informar(
                "referencias de proveedor",
                [(a.proveedor, a.ref_interna, a.ref_proveedor) for a in catalogo.articulos()],
                [(socios[r["partner_id"]], referencias[r["product_id"]], r["product_code"]) for r in ref_proveedor],
            ),
        )
    )


def comprobar_pedidos(odoo: ClienteOdoo) -> bool:
    referencias = _referencias(odoo)
    socios = {s["id"]: s["ref"] for s in odoo.buscar("res.partner", [["ref", "!=", False]], ["ref"])}
    pedidos = odoo.buscar("purchase.order", [], ["id", "name", "partner_id", "state"])
    nombres = {p["id"]: p["name"] for p in pedidos}
    lineas = odoo.buscar("purchase.order.line", [], ["order_id", "product_id", "product_qty"])
    return all(
        (
            informar(
                "pedidos confirmados",
                [(p.numero, p.proveedor, "purchase") for p in catalogo.pedidos()],
                [(p["name"], socios[p["partner_id"]], p["state"]) for p in pedidos],
            ),
            informar(
                "líneas de pedido",
                [(p.numero, l.ref_interna, l.cantidad) for p in catalogo.pedidos() for l in p.lineas],
                [(nombres[l["order_id"]], referencias[l["product_id"]], l["product_qty"]) for l in lineas],
            ),
        )
    )


def comprobar_entradas(odoo: ClienteOdoo) -> bool:
    numeros = [e.numero for e in catalogo.entradas()]
    recepciones = odoo.buscar("stock.picking", [["name", "in", numeros]], ["id", "name", "state", "origin"])
    por_id = {r["id"]: r["name"] for r in recepciones}
    referencias, ubicaciones = _referencias(odoo), _ubicaciones(odoo)
    movimientos = odoo.buscar(
        "stock.move", [["picking_id", "in", list(por_id)]], ["picking_id", "product_id", "quantity", "location_dest_id"]
    )
    return all(
        (
            informar(
                "entradas (estado y pedido base)",
                [(e.numero, ESTADOS_ODOO[e.estado], e.pedido_base or False) for e in catalogo.entradas()],
                [(r["name"], r["state"], r["origin"]) for r in recepciones],
            ),
            informar(
                "líneas de entrada",
                [(e.numero, l.ref_interna, l.cantidad, l.ubicacion) for e in catalogo.entradas() for l in e.lineas],
                [
                    (por_id[m["picking_id"]], referencias[m["product_id"]], m["quantity"], ubicaciones[m["location_dest_id"]])
                    for m in movimientos
                    if m["quantity"]
                ],
            ),
        )
    )


def comprobar_stock(odoo: ClienteOdoo) -> bool:
    referencias, ubicaciones = _referencias(odoo), _ubicaciones(odoo)
    internas = {u["id"] for u in odoo.buscar("stock.location", [["usage", "=", "internal"]], ["id"])}
    totales = defaultdict(float)
    for quant in odoo.buscar("stock.quant", [["location_id", "in", list(internas)]], ["product_id", "location_id", "quantity"]):
        totales[(referencias[quant["product_id"]], ubicaciones[quant["location_id"]])] += quant["quantity"]
    return informar(
        "stock por variante y ubicación",
        [(s.ref_interna, s.ubicacion, s.cantidad) for s in catalogo.stock_final()],
        [(r, u, c) for (r, u), c in totales.items() if c],
    )


def comprobar_entrega_parcial(odoo: ClienteOdoo) -> bool:
    entrada = next(e for e in catalogo.entradas() if catalogo.CASOS_ENTRADA[e.numero].caso == 15)
    pedido = odoo.buscar("purchase.order", [["name", "=", entrada.pedido_base]], ["receipt_status"])[0]
    pendientes = odoo.buscar(
        "stock.picking", [["origin", "=", entrada.pedido_base], ["state", "=", "assigned"]], ["id"]
    )
    return informar(
        "caso 15: pedido abierto y recepción pendiente",
        {("partial", 1)},
        {(pedido["receipt_status"], len(pendientes))},
    )


def _rechazado(odoo: ClienteOdoo, modelo: str, metodo: str, **argumentos) -> bool:
    try:
        odoo.llamar(modelo, metodo, **argumentos)
    except ErrorOdoo as error:
        if "AccessError" in error.nombre:
            print(f"  OK     {metodo} en {modelo}: rechazado por permisos")
            return True
        print(f"  FALLO  {metodo} en {modelo}: error inesperado, {error.nombre}")
        return False
    print(f"  FALLO  {metodo} en {modelo}: Odoo lo ha aceptado")
    return False


def comprobar_rechazos(odoo: ClienteOdoo) -> bool:
    """Intentos reales, solo donde son inofensivos; borrar una recepción lo frena antes una regla de negocio."""
    pedido = odoo.buscar("purchase.order", [["name", "=", "PC-DEMO-002"]], ["id", "partner_ref"])[0]
    recepcion = odoo.buscar("stock.picking", [["name", "=", "ENT-DEMO-002"]], ["id", "note"])[0]
    return all(
        (
            _rechazado(odoo, "purchase.order", "write", ids=[pedido["id"]], vals={"partner_ref": pedido["partner_ref"]}),
            _rechazado(odoo, "stock.picking", "write", ids=[recepcion["id"]], vals={"note": recepcion["note"]}),
            _rechazado(odoo, "purchase.order", "unlink", ids=[pedido["id"]]),
        )
    )


def _permisos(odoo: ClienteOdoo, modelo: str) -> tuple:
    registro = odoo.buscar(modelo, [], ["id"], limit=1)[0]["id"]
    return tuple(
        (modelo, operacion, odoo.llamar(modelo, "has_access", ids=[registro], operation=operacion))
        for operacion in OPERACIONES
    )


def comprobar_permisos(odoo: ClienteOdoo) -> bool:
    """`has_access` pregunta a Odoo qué permitiría, sin hacerlo. Ver D-002 sobre `stock.move.line`."""
    solo_lectura = {
        (modelo, operacion, operacion == "read") for modelo in MODELOS_SOLO_LECTURA for operacion in OPERACIONES
    }
    excepcion = {(MODELO_CON_ESCRITURA, operacion, True) for operacion in OPERACIONES}
    modelos = (*MODELOS_SOLO_LECTURA, MODELO_CON_ESCRITURA)
    return informar(
        "permisos de la clave de lectura, con la excepción conocida",
        solo_lectura | excepcion,
        {permiso for modelo in modelos for permiso in _permisos(odoo, modelo)},
    )


def main() -> int:
    comprobaciones = (
        comprobar_articulos,
        comprobar_proveedores,
        comprobar_pedidos,
        comprobar_entradas,
        comprobar_stock,
        comprobar_entrega_parcial,
        comprobar_rechazos,
        comprobar_permisos,
    )
    with ClienteOdoo.desde_env("ODOO_API_KEY_LECTURA") as odoo:
        resultados = [comprobacion(odoo) for comprobacion in comprobaciones]
    print("Resultado: todo correcto" if all(resultados) else "Resultado: hay fallos")
    return 0 if all(resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
