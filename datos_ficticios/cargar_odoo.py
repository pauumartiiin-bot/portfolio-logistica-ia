"""Capa: integración. Carga en Odoo los datos de catalogo.py con la clave del usuario de carga.

Uso, desde la raíz del repositorio, con la base recién restaurada (ver odoo/README.md):
    .venv\\Scripts\\python -m datos_ficticios.cargar_odoo

No carga dos veces: si ya hay datos, se detiene sin tocar nada.
"""

import sys

from comun.modelo import Entrada, EstadoEntrada
from datos_ficticios import catalogo
from datos_ficticios.cliente_odoo import ClienteOdoo, ErrorOdoo

PEDIDOS_POR_ENTRADA = {e.pedido_base: e for e in catalogo.entradas() if e.pedido_base}
PROVEEDOR_ENTRADA_SIN_PEDIDO = "GAMMA"


def comprobar_base_sin_datos(odoo: ClienteOdoo) -> None:
    codigos = [p.codigo for p in catalogo.proveedores()]
    if odoo.buscar("res.partner", [["ref", "in", codigos]], ["id"]):
        sys.exit("Ya hay datos cargados. Restaura la copia limpia antes de cargar (ver odoo/README.md).")


def preparar_almacenes(odoo: ClienteOdoo) -> dict[str, int]:
    """Renombra el almacén de serie y crea un estante. Devuelve ubicación -> id.

    El almacén de la tienda lo crea el administrador (ver odoo/README.md): crear un segundo almacén
    cambia grupos de permisos, y el usuario de carga no debe poder hacerlo.
    """
    central = odoo.buscar("stock.warehouse", [["code", "=", "WH"]], ["id", "lot_stock_id"])[0]
    tiendas = odoo.buscar("stock.warehouse", [["code", "=", "TDA"]], ["lot_stock_id"])
    if not tiendas:
        sys.exit(f"Falta el almacén {catalogo.ALMACEN_TIENDA} con código TDA (ver odoo/README.md).")
    odoo.modificar("stock.warehouse", [central["id"]], {"name": catalogo.ALMACEN_CENTRAL})
    id_recepcion = central["lot_stock_id"]
    id_estante = odoo.crear(
        "stock.location", {"name": "Estante A", "location_id": id_recepcion, "usage": "internal"}
    )
    return {
        catalogo.UBICACION_RECEPCION: id_recepcion,
        catalogo.UBICACION_ESTANTE: id_estante,
        catalogo.UBICACION_TIENDA: tiendas[0]["lot_stock_id"],
    }


def crear_proveedores(odoo: ClienteOdoo) -> dict[str, int]:
    return {
        p.codigo: odoo.crear(
            "res.partner", {"name": p.nombre, "ref": p.codigo, "is_company": True, "supplier_rank": 1}
        )
        for p in catalogo.proveedores()
    }


def crear_atributo(odoo: ClienteOdoo, nombre: str, valores: tuple[str, ...]) -> tuple[int, dict[str, int]]:
    id_atributo = odoo.crear(
        "product.attribute",
        {"name": nombre, "create_variant": "always", "value_ids": [[0, 0, {"name": v}] for v in valores]},
    )
    leidos = odoo.buscar("product.attribute.value", [["attribute_id", "=", id_atributo]], ["id", "name"])
    return id_atributo, {v["name"]: v["id"] for v in leidos}


def crear_plantilla(odoo: ClienteOdoo, modelo: catalogo.Modelo, talla: tuple, color: tuple) -> int:
    id_talla, valores_talla = talla
    id_color, valores_color = color
    return odoo.crear(
        "product.template",
        {
            "name": modelo.descripcion,
            "type": "consu",
            "is_storable": True,
            "purchase_ok": True,
            "sale_ok": False,
            "standard_price": modelo.coste,
            "attribute_line_ids": [
                [0, 0, {"attribute_id": id_talla, "value_ids": [[6, 0, [valores_talla[t] for t in modelo.tallas]]]}],
                [0, 0, {"attribute_id": id_color, "value_ids": [[6, 0, [valores_color[c] for c in modelo.colores]]]}],
            ],
        },
    )


def _variantes_por_valores(odoo: ClienteOdoo, id_plantilla: int) -> dict[frozenset, int]:
    """Devuelve {(valores de atributo de la variante): id de product.product}."""
    variantes = odoo.buscar(
        "product.product", [["product_tmpl_id", "=", id_plantilla]], ["id", "product_template_attribute_value_ids"]
    )
    ids_valores = [i for v in variantes for i in v["product_template_attribute_value_ids"]]
    nombres = {
        v["id"]: v["name"]
        for v in odoo.buscar("product.template.attribute.value", [["id", "in", ids_valores]], ["id", "name"])
    }
    return {
        frozenset(nombres[i] for i in v["product_template_attribute_value_ids"]): v["id"] for v in variantes
    }


def crear_articulos(odoo: ClienteOdoo, id_proveedores: dict[str, int]) -> dict[str, int]:
    """Crea plantillas y datos de cada variante. Devuelve ref. interna -> id de product.product."""
    articulos = catalogo.articulos()
    tallas = tuple(dict.fromkeys(t for m in catalogo.MODELOS for t in m.tallas))
    colores = tuple(dict.fromkeys(c for m in catalogo.MODELOS for c in m.colores))
    atributo_talla = crear_atributo(odoo, "Talla", tallas)
    atributo_color = crear_atributo(odoo, "Color", colores)
    id_variantes = {}
    for modelo in catalogo.MODELOS:
        id_plantilla = crear_plantilla(odoo, modelo, atributo_talla, atributo_color)
        variantes = _variantes_por_valores(odoo, id_plantilla)
        for articulo in (a for a in articulos if a.descripcion == modelo.descripcion):
            id_variante = variantes[frozenset((articulo.talla, articulo.color))]
            odoo.modificar(
                "product.product", [id_variante], {"default_code": articulo.ref_interna, "barcode": articulo.ean}
            )
            odoo.crear(
                "product.supplierinfo",
                {
                    "partner_id": id_proveedores[articulo.proveedor],
                    "product_tmpl_id": id_plantilla,
                    "product_id": id_variante,
                    "product_code": articulo.ref_proveedor,
                    "price": modelo.coste,
                },
            )
            id_variantes[articulo.ref_interna] = id_variante
    return id_variantes


def cargar_stock_inicial(odoo: ClienteOdoo, id_variantes: dict[str, int], id_ubicaciones: dict[str, int]) -> None:
    """Ajuste de inventario, como un recuento inicial en SAP Business One."""
    contexto = {"inventory_mode": True}
    ids = [
        odoo.crear(
            "stock.quant",
            {
                "product_id": id_variantes[s.ref_interna],
                "location_id": id_ubicaciones[s.ubicacion],
                "inventory_quantity": s.cantidad,
            },
            context=contexto,
        )
        for s in catalogo.stock_inicial()
    ]
    odoo.llamar("stock.quant", "action_apply_inventory", ids=ids, context=contexto)


def crear_pedidos(odoo: ClienteOdoo, id_proveedores: dict[str, int], id_variantes: dict[str, int]) -> None:
    costes = {a.ref_interna: m.coste for m in catalogo.MODELOS for a in catalogo.articulos() if a.descripcion == m.descripcion}
    for pedido in catalogo.pedidos():
        id_pedido = odoo.crear(
            "purchase.order",
            {
                "name": pedido.numero,
                "partner_id": id_proveedores[pedido.proveedor],
                "order_line": [
                    [
                        0,
                        0,
                        {
                            "product_id": id_variantes[l.ref_interna],
                            "product_qty": l.cantidad,
                            "price_unit": costes[l.ref_interna],
                        },
                    ]
                    for l in pedido.lineas
                ],
            },
        )
        odoo.llamar("purchase.order", "button_confirm", ids=[id_pedido])


def _ajustar_movimientos(
    odoo: ClienteOdoo, id_recepcion: int, entrada: Entrada, id_variantes: dict[str, int], id_ubicaciones: dict[str, int]
) -> None:
    """Deja la recepción como la registró la persona: cantidad, variante y ubicación de cada línea."""
    movimientos = odoo.buscar(
        "stock.move",
        [["picking_id", "=", id_recepcion]],
        ["id", "product_id", "location_id", "location_dest_id", "uom_id"],
    )
    por_producto = {m["product_id"]: m for m in movimientos}
    productos_entrada = {id_variantes[l.ref_interna] for l in entrada.lineas}
    for sobrante in (m for m in movimientos if m["product_id"] not in productos_entrada):
        odoo.modificar("stock.move", [sobrante["id"]], {"quantity": 0, "picked": False})
    referencia = movimientos[0]
    for linea in entrada.lineas:
        id_producto = id_variantes[linea.ref_interna]
        id_destino = id_ubicaciones[linea.ubicacion]
        movimiento = por_producto.get(id_producto)
        if movimiento:
            id_movimiento = movimiento["id"]
        else:
            id_movimiento = odoo.crear(
                "stock.move",
                {
                    "picking_id": id_recepcion,
                    "product_id": id_producto,
                    "product_uom_qty": linea.cantidad,
                    "uom_id": referencia["uom_id"],
                    "location_id": referencia["location_id"],
                    "location_dest_id": id_destino,
                },
            )
            # Un movimiento nuevo nace en borrador y dejaría en borrador toda la recepción;
            # con demanda 0 Odoo no llega a confirmarlo
            odoo.llamar("stock.picking", "action_confirm", ids=[id_recepcion])
        odoo.modificar("stock.move", [id_movimiento], {"location_dest_id": id_destino})
        odoo.modificar("stock.move", [id_movimiento], {"quantity": linea.cantidad, "picked": True})
        lineas_detalle = odoo.buscar("stock.move.line", [["move_id", "=", id_movimiento]], ["id"])
        odoo.modificar("stock.move.line", [l["id"] for l in lineas_detalle], {"location_dest_id": id_destino})


def _crear_recepcion_sin_pedido(
    odoo: ClienteOdoo, entrada: Entrada, id_proveedores: dict[str, int], id_variantes: dict[str, int], id_ubicaciones: dict[str, int]
) -> int:
    tipo = odoo.buscar(
        "stock.picking.type", [["code", "=", "incoming"], ["warehouse_id.code", "=", "WH"]], ["id", "default_location_src_id"]
    )[0]
    linea = entrada.lineas[0]
    id_recepcion = odoo.crear(
        "stock.picking",
        {
            "picking_type_id": tipo["id"],
            "partner_id": id_proveedores[PROVEEDOR_ENTRADA_SIN_PEDIDO],
            "location_id": tipo["default_location_src_id"],
            "location_dest_id": id_ubicaciones[linea.ubicacion],
            "move_ids": [
                [
                    0,
                    0,
                    {
                        "product_id": id_variantes[linea.ref_interna],
                        "product_uom_qty": linea.cantidad,
                        "location_id": tipo["default_location_src_id"],
                        "location_dest_id": id_ubicaciones[linea.ubicacion],
                    },
                ]
            ],
        },
    )
    odoo.llamar("stock.picking", "action_confirm", ids=[id_recepcion])
    return id_recepcion


def aplicar_entradas(
    odoo: ClienteOdoo, id_proveedores: dict[str, int], id_variantes: dict[str, int], id_ubicaciones: dict[str, int]
) -> None:
    for entrada in catalogo.entradas():
        if entrada.pedido_base:
            id_recepcion = odoo.buscar("stock.picking", [["origin", "=", entrada.pedido_base]], ["id"])[0]["id"]
        else:
            id_recepcion = _crear_recepcion_sin_pedido(odoo, entrada, id_proveedores, id_variantes, id_ubicaciones)
        odoo.modificar("stock.picking", [id_recepcion], {"name": entrada.numero})
        _ajustar_movimientos(odoo, id_recepcion, entrada, id_variantes, id_ubicaciones)
        if entrada.estado == EstadoEntrada.CONTABILIZADA:
            # skip_backorder evita el asistente; lo no recibido queda en una recepción pendiente
            odoo.llamar("stock.picking", "button_validate", ids=[id_recepcion], context={"skip_backorder": True})


def main() -> int:
    try:
        with ClienteOdoo.desde_env("ODOO_API_KEY_CARGA") as odoo:
            comprobar_base_sin_datos(odoo)
            id_ubicaciones = preparar_almacenes(odoo)
            print("Almacenes y ubicaciones: creados")
            id_proveedores = crear_proveedores(odoo)
            print(f"Proveedores: {len(id_proveedores)}")
            id_variantes = crear_articulos(odoo, id_proveedores)
            print(f"Variantes: {len(id_variantes)}")
            cargar_stock_inicial(odoo, id_variantes, id_ubicaciones)
            print("Stock inicial: aplicado")
            crear_pedidos(odoo, id_proveedores, id_variantes)
            print(f"Pedidos confirmados: {len(catalogo.pedidos())}")
            aplicar_entradas(odoo, id_proveedores, id_variantes, id_ubicaciones)
            print(f"Entradas: {len(catalogo.entradas())}")
    except (ErrorOdoo, ValueError) as error:
        print(f"Carga detenida: {error}")
        return 1
    print("Carga terminada")
    return 0


if __name__ == "__main__":
    sys.exit(main())
