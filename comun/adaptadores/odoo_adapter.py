"""Capa: integración. Lee Odoo por la API JSON-2 y lo convierte al modelo común. Solo lectura.

El lector solo deja pasar métodos de lectura: cualquier otro se rechaza antes de llegar a Odoo. Se suma a la
clave del usuario de lectura (ver docs/DECISIONES.md, D-002 y D-015).

Qué cuenta como «entrada»: toda recepción sin validar o validada. Odoo no permite saber si una recepción sin
validar se ha contado: cambiar una cantidad en pantalla no marca la línea como recogida (`picked`), comprobado
por Pau el 11 nov. Por eso qué recepción se revisa lo elige la persona (ver D-015).
"""

import os
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Protocol

import httpx
from dotenv import load_dotenv

from comun.modelo import (
    Articulo,
    DatosErp,
    Entrada,
    EstadoEntrada,
    LineaEntrada,
    LineaPedido,
    PedidoCompra,
    Proveedor,
    StockUbicacion,
    Ubicacion,
)

RAIZ_DEL_REPOSITORIO = Path(__file__).parents[2]
METODOS_DE_LECTURA = frozenset({"search_read", "read", "search_count", "fields_get", "has_access"})
ATRIBUTO_TALLA = "Talla"
ATRIBUTO_COLOR = "Color"
ESTADOS_DE_ENTRADA = {"assigned": EstadoEntrada.BORRADOR, "done": EstadoEntrada.CONTABILIZADA}
ESTADOS_DE_PEDIDO = ("purchase", "done")
SEGUNDOS_DE_ESPERA = 60


class ErrorOdoo(Exception):
    """Error devuelto por Odoo. Nunca incluye la clave."""


class Lector(Protocol):
    def buscar(self, modelo: str, dominio: list, campos: list[str]) -> list[dict]: ...


class LectorOdoo:
    def __init__(self, url: str, base_datos: str, clave: str, http: httpx.Client | None = None) -> None:
        self._http = http or httpx.Client(
            base_url=url,
            headers={"Authorization": f"bearer {clave}", "X-Odoo-Database": base_datos},
            timeout=SEGUNDOS_DE_ESPERA,
        )

    @classmethod
    def desde_env(cls) -> "LectorOdoo":
        load_dotenv(RAIZ_DEL_REPOSITORIO / ".env")
        valores = [os.getenv(nombre, "").strip() for nombre in ("ODOO_URL", "ODOO_DB", "ODOO_API_KEY_LECTURA")]
        if not all(valores):
            raise ErrorOdoo("Faltan ODOO_URL, ODOO_DB u ODOO_API_KEY_LECTURA en .env")
        return cls(*valores)

    def llamar(self, modelo: str, metodo: str, **argumentos: Any) -> Any:
        if metodo not in METODOS_DE_LECTURA:
            raise PermissionError(f"El adaptador de Odoo es de solo lectura: {metodo} no está permitido")
        respuesta = self._http.post(f"/json/2/{modelo}/{metodo}", json=argumentos)
        if respuesta.status_code != 200:
            try:
                nombre = respuesta.json().get("name", "sin nombre")
            except ValueError:
                nombre = "respuesta que no es JSON"
            raise ErrorOdoo(f"{modelo}.{metodo}: HTTP {respuesta.status_code}, {nombre}")
        return respuesta.json()

    def buscar(self, modelo: str, dominio: list, campos: list[str]) -> list[dict]:
        """Con load=None, las relaciones llegan como id. Incluye lo archivado: un artículo o una ubicación
        archivados pueden seguir en pedidos, recepciones o en el historial."""
        return self.llamar(
            modelo, "search_read", domain=dominio, fields=campos, load=None, context={"active_test": False}
        )


def _por_id(filas: list[dict], campo: str) -> dict[int, Any]:
    return {f["id"]: f[campo] for f in filas}


def _ubicaciones_internas(lector: Lector) -> dict[int, dict]:
    filas = lector.buscar("stock.location", [["usage", "=", "internal"]], ["id", "complete_name", "warehouse_id", "usage", "active"])
    return {f["id"]: f for f in filas if f["usage"] == "internal"}


def _proveedores(lector: Lector) -> dict[int, str]:
    """id de Odoo -> código del proveedor (el campo Referencia de la ficha)."""
    filas = lector.buscar("res.partner", [["supplier_rank", ">", 0]], ["id", "ref", "name"])
    return {f["id"]: f["ref"] or str(f["id"]) for f in filas}


def _referencias_de_proveedor(lector: Lector) -> tuple[dict[int, dict], dict[int, dict]]:
    """Fichas de proveedor por variante y por plantilla (lo habitual en Odoo es por plantilla).

    Si hay varias, gana la de menor secuencia, como hace Odoo al proponer proveedor.
    """
    campos = ["id", "product_id", "product_tmpl_id", "partner_id", "product_code", "sequence"]
    fichas = sorted(lector.buscar("product.supplierinfo", [], campos), key=lambda f: (f["sequence"], f["id"]))
    por_variante: dict[int, dict] = {}
    por_plantilla: dict[int, dict] = {}
    for ficha in fichas:
        if ficha["product_id"]:
            por_variante.setdefault(ficha["product_id"], ficha)
        else:
            por_plantilla.setdefault(ficha["product_tmpl_id"], ficha)
    return por_variante, por_plantilla


def _articulos(lector: Lector, codigos_proveedor: dict[int, str]) -> tuple[Articulo, ...]:
    variantes = lector.buscar(
        "product.product", [], ["id", "default_code", "barcode", "product_tmpl_id", "product_template_attribute_value_ids"]
    )
    plantillas = _por_id(lector.buscar("product.template", [], ["id", "name"]), "name")
    atributos = _por_id(lector.buscar("product.attribute", [], ["id", "name"]), "name")
    valores = {
        v["id"]: (atributos.get(v["attribute_id"]), v["name"])
        for v in lector.buscar("product.template.attribute.value", [], ["id", "name", "attribute_id"])
    }
    por_variante, por_plantilla = _referencias_de_proveedor(lector)
    articulos = []
    for v in variantes:
        atributos_variante = dict(valores[i] for i in v["product_template_attribute_value_ids"] if i in valores)
        info = por_variante.get(v["id"]) or por_plantilla.get(v["product_tmpl_id"], {})
        articulos.append(
            Articulo(
                ref_interna=v["default_code"] or str(v["id"]),
                ref_proveedor=info.get("product_code") or None,
                descripcion=plantillas[v["product_tmpl_id"]],
                talla=atributos_variante.get(ATRIBUTO_TALLA, ""),
                color=atributos_variante.get(ATRIBUTO_COLOR, ""),
                ean=v["barcode"] or None,
                proveedor=codigos_proveedor.get(info.get("partner_id")),
                modelo=str(v["product_tmpl_id"]),
            )
        )
    return tuple(articulos)


def _pedidos(lector: Lector, referencias: dict[int, str], codigos_proveedor: dict[int, str]) -> tuple[PedidoCompra, ...]:
    almacenes = _por_id(lector.buscar("stock.warehouse", [], ["id", "name"]), "name")
    tipos = _por_id(lector.buscar("stock.picking.type", [], ["id", "warehouse_id"]), "warehouse_id")
    pedidos = [
        p
        for p in lector.buscar("purchase.order", [["state", "in", list(ESTADOS_DE_PEDIDO)]], ["id", "name", "partner_id", "picking_type_id", "state"])
        if p["state"] in ESTADOS_DE_PEDIDO
    ]
    lineas = defaultdict(list)
    for l in lector.buscar("purchase.order.line", [["display_type", "=", False]], ["order_id", "product_id", "product_qty"]):
        if not l["product_id"]:
            continue  # líneas de sección o de nota
        lineas[l["order_id"]].append(LineaPedido(ref_interna=referencias[l["product_id"]], cantidad=l["product_qty"]))
    return tuple(
        PedidoCompra(
            numero=p["name"],
            proveedor=codigos_proveedor.get(p["partner_id"], str(p["partner_id"])),
            almacen=almacenes.get(tipos.get(p["picking_type_id"]), ""),
            lineas=tuple(lineas[p["id"]]),
        )
        for p in pedidos
    )


def _recepciones(lector: Lector) -> list[dict]:
    filas = lector.buscar(
        "stock.picking", [["picking_type_code", "=", "incoming"], ["state", "in", list(ESTADOS_DE_ENTRADA)]], ["id", "name", "state", "date_done"]
    )
    return [f for f in filas if f["state"] in ESTADOS_DE_ENTRADA]


def _pedido_mayoritario(movimientos: list[dict], linea_a_pedido: dict[int, int], pedidos: dict[int, str]) -> str | None:
    """Si las líneas vienen de varios pedidos, el pedido base es aquel al que pertenecen más."""
    cuenta = Counter(linea_a_pedido[m["purchase_line_id"]] for m in movimientos if m["purchase_line_id"] in linea_a_pedido)
    return pedidos.get(cuenta.most_common(1)[0][0]) if cuenta else None


def _entradas(lector: Lector, referencias: dict[int, str]) -> tuple[Entrada, ...]:
    recepciones = _recepciones(lector)
    movimientos = defaultdict(list)
    campos = ["picking_id", "product_id", "quantity", "location_dest_id", "purchase_line_id"]
    for m in lector.buscar("stock.move", [["picking_id", "in", [r["id"] for r in recepciones]]], campos):
        movimientos[m["picking_id"]].append(m)
    linea_a_pedido = _por_id(lector.buscar("purchase.order.line", [], ["id", "order_id"]), "order_id")
    pedidos = _por_id(lector.buscar("purchase.order", [], ["id", "name"]), "name")
    nombres_ubicacion = _por_id(lector.buscar("stock.location", [], ["id", "complete_name"]), "complete_name")
    entradas = []
    for r in recepciones:
        propios = movimientos[r["id"]]
        entradas.append(
            Entrada(
                numero=r["name"],
                estado=ESTADOS_DE_ENTRADA[r["state"]],
                pedido_base=_pedido_mayoritario(propios, linea_a_pedido, pedidos),
                lineas=tuple(
                    LineaEntrada(
                        ref_interna=referencias[m["product_id"]],
                        cantidad=m["quantity"],
                        ubicacion=nombres_ubicacion.get(m["location_dest_id"], str(m["location_dest_id"])),
                    )
                    for m in propios
                    if m["quantity"]
                ),
            )
        )
    return tuple(entradas)


def _sumar_stock(pares: list[tuple[tuple[str, str], float]]) -> tuple[StockUbicacion, ...]:
    totales: dict[tuple[str, str], float] = defaultdict(float)
    for clave, cantidad in pares:
        totales[clave] += cantidad
    return tuple(StockUbicacion(ref_interna=r, ubicacion=u, cantidad=c) for (r, u), c in totales.items() if c)


def _stock(lector: Lector, referencias: dict[int, str], ubicaciones: dict[int, dict]) -> tuple[StockUbicacion, ...]:
    quants = lector.buscar("stock.quant", [["location_id.usage", "=", "internal"]], ["product_id", "location_id", "quantity"])
    return _sumar_stock(
        [
            ((referencias[q["product_id"]], ubicaciones[q["location_id"]]["complete_name"]), q["quantity"])
            for q in quants
            if q["location_id"] in ubicaciones
        ]
    )


def _referencias(lector: Lector) -> dict[int, str]:
    return {v["id"]: v["default_code"] or str(v["id"]) for v in lector.buscar("product.product", [], ["id", "default_code"])}


def leer(lector: Lector) -> DatosErp:
    """Lee de Odoo todo lo que necesita la lógica. `stock` es el stock actual."""
    codigos_proveedor = _proveedores(lector)
    referencias = _referencias(lector)
    ubicaciones = _ubicaciones_internas(lector)
    almacenes = _por_id(lector.buscar("stock.warehouse", [], ["id", "name"]), "name")
    return DatosErp(
        proveedores=tuple(
            Proveedor(codigo=f["ref"] or str(f["id"]), nombre=f["name"])
            for f in lector.buscar("res.partner", [["supplier_rank", ">", 0]], ["id", "ref", "name"])
        ),
        articulos=_articulos(lector, codigos_proveedor),
        ubicaciones=tuple(
            Ubicacion(codigo=u["complete_name"], almacen=almacenes.get(u["warehouse_id"], "")) for u in ubicaciones.values()
            if u.get("active", True)  # las archivadas solo sirven para leer el historial
        ),
        pedidos=_pedidos(lector, referencias, codigos_proveedor),
        entradas=_entradas(lector, referencias),
        stock=_stock(lector, referencias, ubicaciones),
    )


def _historial(lector: Lector) -> list[dict]:
    campos = ["id", "picking_id", "product_id", "quantity_product_uom", "location_id", "location_dest_id", "date"]
    return lector.buscar("stock.move.line", [["state", "=", "done"]], campos)


def _stock_segun_historial(
    lineas: list[dict], referencias: dict[int, str], ubicaciones: dict[int, dict]
) -> tuple[StockUbicacion, ...]:
    """Cada línea hecha suma en su destino y resta en su origen, contando solo ubicaciones internas.

    Usa la cantidad en la unidad del producto (`quantity_product_uom`), la misma que el stock.
    """
    pares = []
    for linea in lineas:
        ref = referencias[linea["product_id"]]
        cantidad = linea["quantity_product_uom"]
        if linea["location_dest_id"] in ubicaciones:
            pares.append(((ref, ubicaciones[linea["location_dest_id"]]["complete_name"]), cantidad))
        if linea["location_id"] in ubicaciones:
            pares.append(((ref, ubicaciones[linea["location_id"]]["complete_name"]), -cantidad))
    return _sumar_stock(pares)


def leer_stock_antes_de_entradas(lector: Lector) -> dict[str, tuple[StockUbicacion, ...]]:
    """Para cada entrada contabilizada, el stock justo antes de validarla, con el historial de movimientos.

    Cuenta lo hecho hasta el segundo de la validación y excluye las líneas de la propia entrada, porque su hora
    puede quedar unos milisegundos antes de la de validación. El historial se lee una sola vez.
    """
    referencias = _referencias(lector)
    ubicaciones = _ubicaciones_internas(lector)
    historial = _historial(lector)
    antes = {}
    for r in (r for r in _recepciones(lector) if r["state"] == "done"):
        if not r["date_done"]:
            raise ErrorOdoo(f"La entrada {r['name']} está validada pero no tiene fecha de validación")
        previas = [l for l in historial if l["date"] <= r["date_done"] and l["picking_id"] != r["id"]]
        antes[r["name"]] = _stock_segun_historial(previas, referencias, ubicaciones)
    return antes
