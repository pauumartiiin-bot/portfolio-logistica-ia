"""Capa: integración. Carga en la base de la demo 02 el escenario de negativos, con sus fechas reales.

Antes hay que crear a mano, como administrador, los tipos de operación «Ventas web» y «Ventas tienda»
(ver odoo/README.md): el usuario de carga no puede crearlos.

Uso, desde la raíz del repositorio, con la base recién restaurada:
    .venv\\Scripts\\python -m datos_ficticios.negativos.cargar_odoo

No carga dos veces: si ya hay datos, se detiene sin tocar nada.
"""

import sys
from dataclasses import dataclass
from datetime import datetime

import httpx

from comun.modelo import Canal, EstadoMovimiento, TipoMovimiento
from datos_ficticios import cargar_odoo as demo_01
from datos_ficticios.cliente_odoo import BASE_DEMO_02, ClienteOdoo, ErrorOdoo
from datos_ficticios.negativos import escenario
from datos_ficticios.negativos.escenario import Documento, Pedido

VARIABLE_BASE = "ODOO_DB_NEGATIVOS"
VARIABLE_CLAVE = "ODOO_API_KEY_CARGA_NEGATIVOS"
CODIGO_ALMACEN = "WH"
CODIGO_ENTREGA_DE_SERIE = "OUT"
CODIGOS_DE_CANAL = {Canal.WEB: "WEB", Canal.TIENDA: "TPV"}
NOMBRES_DE_CANAL = {Canal.WEB: "Ventas web", Canal.TIENDA: "Ventas tienda"}
FORMATO_FECHA_ODOO = "%Y-%m-%d %H:%M:%S"
AVISAR_CADA = 20
ERRORES_DE_CARGA = (ErrorOdoo, ValueError, KeyError, IndexError, httpx.HTTPError)
"""Lo que puede fallar al hablar con Odoo: un rechazo, un dato que falta o la red."""


class CargaIncompleta(Exception):
    """La carga se ha parado después de empezar a escribir: la base queda a medias."""


@dataclass(frozen=True)
class Entorno:
    """Ids de Odoo de las ubicaciones y los tipos de operación que usa la carga."""

    stock: int
    clientes: int
    proveedores: int
    transito: int
    tipo_recepcion: int
    tipo_entrega: int
    tipos_de_canal: dict[Canal, int]


def fecha_odoo(fecha: datetime) -> str:
    return fecha.strftime(FORMATO_FECHA_ODOO)


def se_valida(documento: Documento) -> bool:
    """Lo pendiente se queda sin validar: es lo que aún no cuenta en el stock."""
    return documento.estado == EstadoMovimiento.HECHO


def agrupar_por_cantidad(movimientos: list[dict]) -> dict[float, list[int]]:
    """Una sola escritura por cada cantidad distinta, en lugar de una por línea."""
    grupos: dict[float, list[int]] = {}
    for movimiento in movimientos:
        grupos.setdefault(movimiento["product_uom_qty"], []).append(movimiento["id"])
    return grupos


def codigo_corto(prefijo: str | bool | None) -> str:
    """De «WH/OUT/» saca «OUT». Odoo devuelve el prefijo entero de la numeración, o False si no hay."""
    return str(prefijo or "").strip("/").split("/")[-1].upper()


def elegir_tipos(filas: list[dict]) -> tuple[int, int, dict[Canal, int]]:
    """De los tipos de operación del almacén, devuelve recepción, entrega de serie y uno por canal."""
    por_codigo = {codigo_corto(f["sequence_code"]): f["id"] for f in filas}
    codigo_de_canal = set(CODIGOS_DE_CANAL.values())
    faltan = [f"«{NOMBRES_DE_CANAL[c]}» (prefijo {codigo})" for c, codigo in CODIGOS_DE_CANAL.items() if codigo not in por_codigo]
    if faltan:
        raise ValueError(f"Faltan tipos de operación: {', '.join(faltan)}. Créalos como administrador (ver odoo/README.md).")
    codigo_de_operacion = {codigo_corto(f["sequence_code"]): f["code"] for f in filas}
    mal_puestos = [
        f"«{NOMBRES_DE_CANAL[c]}»" for c, codigo in CODIGOS_DE_CANAL.items() if codigo_de_operacion[codigo] != "outgoing"
    ]
    if mal_puestos:
        raise ValueError(f"Estos tipos de operación tienen que ser de tipo Entrega: {', '.join(mal_puestos)}.")
    recepciones = [f["id"] for f in filas if f["code"] == "incoming" and codigo_corto(f["sequence_code"]) not in codigo_de_canal]
    if not recepciones or CODIGO_ENTREGA_DE_SERIE not in por_codigo:
        raise ValueError("El almacén no tiene los tipos de operación de serie: recepciones y órdenes de entrega")
    return recepciones[0], por_codigo[CODIGO_ENTREGA_DE_SERIE], {c: por_codigo[codigo] for c, codigo in CODIGOS_DE_CANAL.items()}


def ruta(documento: Documento, entorno: Entorno) -> tuple[int, int, int]:
    """Tipo de operación, origen y destino. Salvo el canal, cada movimiento se distingue por sus ubicaciones."""
    if documento.tipo == TipoMovimiento.SALIDA_VENTA:
        return entorno.tipos_de_canal[documento.canal], entorno.stock, entorno.clientes
    rutas = {
        TipoMovimiento.DEVOLUCION_CLIENTE: (entorno.tipo_recepcion, entorno.clientes, entorno.stock),
        TipoMovimiento.TRASPASO_SALIDA: (entorno.tipo_entrega, entorno.stock, entorno.transito),
        TipoMovimiento.TRASPASO_ENTRADA: (entorno.tipo_recepcion, entorno.transito, entorno.stock),
        TipoMovimiento.ENTRADA_COMPRA: (entorno.tipo_recepcion, entorno.proveedores, entorno.stock),
    }
    return rutas[documento.tipo]


def _ubicacion(odoo: ClienteOdoo, uso: str) -> int:
    return odoo.buscar("stock.location", [["usage", "=", uso]], ["id"])[0]["id"]


def _transito(odoo: ClienteOdoo) -> dict:
    """La ubicación «Tránsito entre almacenes» viene archivada; es la de la compañía, no la de entre compañías."""
    return odoo.buscar(
        "stock.location",
        [["usage", "=", "transit"], ["company_id", "!=", False]],
        ["id", "active"],
        context={"active_test": False},
    )[0]


def preparar_entorno(odoo: ClienteOdoo) -> Entorno:
    """Primero lee y comprueba todo; solo al final renombra el almacén y activa el tránsito."""
    almacen = odoo.buscar("stock.warehouse", [["code", "=", CODIGO_ALMACEN]], ["id", "lot_stock_id"])[0]
    tipos = odoo.buscar("stock.picking.type", [["warehouse_id", "=", almacen["id"]]], ["id", "code", "sequence_code"])
    recepcion, entrega, de_canal = elegir_tipos(tipos)
    transito = _transito(odoo)
    entorno = Entorno(
        stock=almacen["lot_stock_id"],
        clientes=_ubicacion(odoo, "customer"),
        proveedores=_ubicacion(odoo, "supplier"),
        transito=transito["id"],
        tipo_recepcion=recepcion,
        tipo_entrega=entrega,
        tipos_de_canal=de_canal,
    )
    odoo.modificar("stock.warehouse", [almacen["id"]], {"name": escenario.ALMACEN})
    if not transito["active"]:
        odoo.modificar("stock.location", [transito["id"]], {"active": True})
    return entorno


def crear_articulos(odoo: ClienteOdoo, id_proveedores: dict[str, int]) -> dict[str, int]:
    """Crea plantillas y variantes como en la demo 01. Devuelve ref. interna -> id de product.product."""
    articulos = escenario.articulos()
    tallas = tuple(dict.fromkeys(t for m in escenario.MODELOS for t in m.tallas))
    colores = tuple(dict.fromkeys(c for m in escenario.MODELOS for c in m.colores))
    atributo_talla = demo_01.crear_atributo(odoo, "Talla", tallas)
    atributo_color = demo_01.crear_atributo(odoo, "Color", colores)
    id_variantes = {}
    for modelo in escenario.MODELOS:
        id_plantilla = demo_01.crear_plantilla(odoo, modelo, atributo_talla, atributo_color)
        variantes = demo_01.variantes_por_valores(odoo, id_plantilla)
        for articulo in (a for a in articulos if a.modelo == modelo.prefijo):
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


def _cerrar(odoo: ClienteOdoo, id_albaran: int, documento: Documento) -> None:
    """Valida el albarán y le pone su fecha real, o lo deja pendiente con la fecha prevista."""
    if not se_valida(documento):
        odoo.modificar("stock.picking", [id_albaran], {"scheduled_date": fecha_odoo(documento.fecha)})
        return
    movimientos = odoo.buscar("stock.move", [["picking_id", "=", id_albaran]], ["id", "product_uom_qty"])
    for cantidad, ids in agrupar_por_cantidad(movimientos).items():
        odoo.modificar("stock.move", ids, {"quantity": cantidad, "picked": True})
    # skip_backorder evita el asistente; aquí se registra siempre la cantidad completa
    resultado = odoo.llamar("stock.picking", "button_validate", ids=[id_albaran], context={"skip_backorder": True})
    if resultado is not True:
        raise ValueError(f"Odoo no ha validado {documento.numero}: pide un paso más")
    # Odoo fecha el movimiento al validar; al escribir date_done pasa la fecha al movimiento y a sus líneas (D-026)
    odoo.modificar("stock.picking", [id_albaran], {"date_done": fecha_odoo(documento.fecha)})


def costes_por_articulo() -> dict[str, float]:
    por_modelo = {m.prefijo: m.coste for m in escenario.MODELOS}
    return {a.ref_interna: por_modelo[a.modelo] for a in escenario.articulos()}


def cargar_recepcion_de_pedido(
    odoo: ClienteOdoo,
    pedido: Pedido,
    documento: Documento,
    id_proveedores: dict[str, int],
    id_variantes: dict[str, int],
    costes: dict[str, float],
) -> None:
    fecha_pedido = fecha_odoo(pedido.fecha_pedido)
    id_pedido = odoo.crear(
        "purchase.order",
        {
            "name": pedido.numero,
            "partner_id": id_proveedores[pedido.proveedor],
            "date_order": fecha_pedido,
            "order_line": [
                [0, 0, {"product_id": id_variantes[ref], "product_qty": cantidad, "price_unit": costes[ref]}]
                for ref, cantidad in pedido.lineas
            ],
        },
    )
    odoo.llamar("purchase.order", "button_confirm", ids=[id_pedido])
    odoo.modificar("purchase.order", [id_pedido], {"date_approve": fecha_pedido})
    id_albaran = odoo.buscar("stock.picking", [["origin", "=", pedido.numero]], ["id"])[0]["id"]
    odoo.modificar("stock.picking", [id_albaran], {"name": documento.numero})
    _cerrar(odoo, id_albaran, documento)


def cargar_albaran(odoo: ClienteOdoo, documento: Documento, entorno: Entorno, id_variantes: dict[str, int]) -> None:
    tipo, origen, destino = ruta(documento, entorno)
    id_albaran = odoo.crear(
        "stock.picking",
        {
            "name": documento.numero,
            "picking_type_id": tipo,
            "location_id": origen,
            "location_dest_id": destino,
            "move_ids": [
                [
                    0,
                    0,
                    {
                        "product_id": id_variantes[ref],
                        "product_uom_qty": cantidad,
                        "location_id": origen,
                        "location_dest_id": destino,
                    },
                ]
                for ref, cantidad in documento.lineas
            ],
        },
    )
    odoo.llamar("stock.picking", "action_confirm", ids=[id_albaran])
    _cerrar(odoo, id_albaran, documento)


def cargar_documentos(odoo: ClienteOdoo, entorno: Entorno, id_proveedores: dict[str, int], id_variantes: dict[str, int]) -> None:
    """En orden de fecha, como ocurrieron: una recepción con pedido crea antes su pedido de compra."""
    pedidos = {p.numero: p for p in escenario.pedidos()}
    costes = costes_por_articulo()
    documentos = escenario.documentos()
    for posicion, documento in enumerate(documentos, start=1):
        try:
            if documento.documento_base:
                pedido = pedidos[documento.documento_base]
                cargar_recepcion_de_pedido(odoo, pedido, documento, id_proveedores, id_variantes, costes)
            else:
                cargar_albaran(odoo, documento, entorno, id_variantes)
        except ERRORES_DE_CARGA as error:
            raise CargaIncompleta(f"falló {documento.numero} ({posicion} de {len(documentos)}): {error}") from error
        if posicion % AVISAR_CADA == 0:
            print(f"  {posicion} de {len(documentos)} documentos")


def cargar_datos(odoo: ClienteOdoo, entorno: Entorno) -> None:
    """Todo lo que escribe datos. Si falla a medias, la base hay que restaurarla antes de repetir."""
    try:
        id_proveedores = demo_01.crear_proveedores(odoo)
        print(f"Proveedores: {len(id_proveedores)}")
        id_variantes = crear_articulos(odoo, id_proveedores)
        print(f"Variantes: {len(id_variantes)}")
        cargar_documentos(odoo, entorno, id_proveedores, id_variantes)
        print(f"Documentos: {len(escenario.documentos())}")
    except ERRORES_DE_CARGA as error:
        raise CargaIncompleta(str(error)) from error


def main() -> int:
    try:
        with ClienteOdoo.desde_env(VARIABLE_CLAVE, VARIABLE_BASE, BASE_DEMO_02) as odoo:
            demo_01.comprobar_base_sin_datos(odoo)
            entorno = preparar_entorno(odoo)
            print("Almacén, ubicaciones y tipos de operación: listos")
            cargar_datos(odoo, entorno)
    except CargaIncompleta as error:
        print(f"Carga detenida: {error}")
        print(f"La base {BASE_DEMO_02} queda a medias: restaura la copia limpia antes de repetir (ver odoo/README.md).")
        return 1
    except ERRORES_DE_CARGA as error:
        print(f"Carga detenida antes de escribir datos: {error}")
        return 1
    print("Carga terminada")
    return 0


if __name__ == "__main__":
    sys.exit(main())
