"""Capa: integración. Carga en la base de la demo 03 el escenario de llegadas, con sus fechas reales.

Las fechas del escenario son horas de la tienda (Madrid); Odoo guarda en UTC, así que se convierten antes de
escribirlas (D-041). En la pantalla de Odoo se ven a la hora de la tienda.

No hace falta crear nada a mano: las familias son categorías de producto y las crea el usuario de carga, y los
movimientos usan los tipos de operación de serie (se distinguen por sus ubicaciones, como en la demo 02).
El almacén «MotoDemo Tienda» de la copia limpia no se usa: en esta demo el stock está unificado.

Uso, desde la raíz del repositorio, con la base recién restaurada:
    .venv\\Scripts\\python -m datos_ficticios.llegadas.cargar_odoo

No carga dos veces: si ya hay datos, se detiene sin tocar nada.
"""

import sys
from dataclasses import dataclass, replace

from comun.adaptadores.odoo_adapter import ZONA_DE_LA_TIENDA, codigo_corto, hora_utc
from comun.modelo import TipoMovimiento
from datos_ficticios import cargar_odoo as demo_01
from datos_ficticios.cliente_odoo import BASE_DEMO_03, ClienteOdoo
from datos_ficticios.llegadas import escenario
# Pasos de carga de la demo 02 (ubicaciones, tránsito, validar y fechar), reutilizados tal cual (D-037)
from datos_ficticios.negativos import cargar_odoo as demo_02
from datos_ficticios.negativos.escenario import Documento

VARIABLE_BASE = "ODOO_DB_LLEGADAS"
VARIABLE_CLAVE = "ODOO_API_KEY_CARGA_LLEGADAS"
CODIGO_ALMACEN = "WH"
CODIGO_RECEPCION, CODIGO_ENTREGA = "IN", "OUT"
AVISAR_CADA = 10


@dataclass(frozen=True)
class Entorno:
    """Ids de Odoo de las ubicaciones y los tipos de operación que usa la carga."""

    stock: int
    clientes: int
    proveedores: int
    transito: int
    tipo_recepcion: int
    tipo_entrega: int


def elegir_tipos(filas: list[dict]) -> tuple[int, int]:
    """Recepción y entrega de serie del almacén, por el último tramo de su prefijo (`WH/IN/` → `IN`)."""
    por_codigo = {(f["code"], codigo_corto(f["sequence_code"])): f["id"] for f in filas}
    recepcion = por_codigo.get(("incoming", CODIGO_RECEPCION))
    entrega = por_codigo.get(("outgoing", CODIGO_ENTREGA))
    if recepcion is None or entrega is None:
        raise ValueError("El almacén no tiene los tipos de operación de serie: recepciones y órdenes de entrega")
    return recepcion, entrega


def ruta(documento: Documento, entorno: Entorno) -> tuple[int, int, int]:
    """Tipo de operación, origen y destino: cada movimiento se distingue por sus ubicaciones."""
    rutas = {
        TipoMovimiento.ENTRADA_COMPRA: (entorno.tipo_recepcion, entorno.proveedores, entorno.stock),
        TipoMovimiento.DEVOLUCION_CLIENTE: (entorno.tipo_recepcion, entorno.clientes, entorno.stock),
        TipoMovimiento.TRASPASO_ENTRADA: (entorno.tipo_recepcion, entorno.transito, entorno.stock),
        TipoMovimiento.SALIDA_VENTA: (entorno.tipo_entrega, entorno.stock, entorno.clientes),
    }
    if documento.tipo not in rutas:
        raise ValueError(f"El escenario de la demo 03 no usa movimientos de tipo {documento.tipo.value}")
    return rutas[documento.tipo]


def en_utc(documento: Documento) -> Documento:
    """El mismo documento con la fecha en UTC, que es como la guarda Odoo."""
    return replace(documento, fecha=hora_utc(documento.fecha, ZONA_DE_LA_TIENDA))


def familias() -> tuple[str, ...]:
    return tuple(sorted(escenario.MINIMOS_POR_FAMILIA))


def costes_por_articulo() -> dict[str, float]:
    por_modelo = {m.prefijo: m.coste for m in escenario.MODELOS}
    return {a.ref_interna: por_modelo[a.modelo] for a in escenario.articulos()}


def preparar_entorno(odoo: ClienteOdoo) -> Entorno:
    """Primero lee y comprueba todo; solo al final renombra el almacén y activa el tránsito."""
    almacen = odoo.buscar("stock.warehouse", [["code", "=", CODIGO_ALMACEN]], ["id", "lot_stock_id"])[0]
    tipos = odoo.buscar("stock.picking.type", [["warehouse_id", "=", almacen["id"]]], ["id", "code", "sequence_code"])
    recepcion, entrega = elegir_tipos(tipos)
    transito = demo_02._transito(odoo)
    entorno = Entorno(
        stock=almacen["lot_stock_id"],
        clientes=demo_02._ubicacion(odoo, "customer"),
        proveedores=demo_02._ubicacion(odoo, "supplier"),
        transito=transito["id"],
        tipo_recepcion=recepcion,
        tipo_entrega=entrega,
    )
    odoo.modificar("stock.warehouse", [almacen["id"]], {"name": escenario.ALMACEN})
    if not transito["active"]:
        odoo.modificar("stock.location", [transito["id"]], {"active": True})
    return entorno


def crear_familias(odoo: ClienteOdoo) -> dict[str, int]:
    """Cada familia es una categoría de producto de Odoo, sin categoría madre."""
    return {nombre: odoo.crear("product.category", {"name": nombre}) for nombre in familias()}


def crear_articulos(odoo: ClienteOdoo, id_proveedores: dict[str, int], id_familias: dict[str, int]) -> dict[str, int]:
    """Plantillas y variantes como en las demos 01 y 02, con su categoría. Devuelve ref. interna -> id de variante."""
    articulos = escenario.articulos()
    tallas = tuple(dict.fromkeys(t for m in escenario.MODELOS for t in m.tallas))
    colores = tuple(dict.fromkeys(c for m in escenario.MODELOS for c in m.colores))
    atributo_talla = demo_01.crear_atributo(odoo, "Talla", tallas)
    atributo_color = demo_01.crear_atributo(odoo, "Color", colores)
    id_variantes = {}
    for modelo in escenario.MODELOS:
        id_plantilla = demo_01.crear_plantilla(odoo, modelo, atributo_talla, atributo_color)
        odoo.modificar(
            "product.template", [id_plantilla], {"categ_id": id_familias[escenario.FAMILIA_DE_MODELO[modelo.prefijo]]}
        )
        variantes = demo_01.variantes_por_valores(odoo, id_plantilla)
        for articulo in (a for a in articulos if a.modelo == modelo.prefijo):
            id_variante = variantes[frozenset((articulo.talla, articulo.color))]
            odoo.modificar("product.product", [id_variante], {"default_code": articulo.ref_interna, "barcode": articulo.ean})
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


def cargar_albaran(odoo: ClienteOdoo, documento: Documento, entorno: Entorno, id_variantes: dict[str, int]) -> None:
    """Sin pedidos de compra: la demo solo necesita saber qué entró, cuándo y de dónde."""
    tipo, origen, destino = ruta(documento, entorno)
    id_albaran = odoo.crear(
        "stock.picking",
        {
            "name": documento.numero,
            "picking_type_id": tipo,
            "location_id": origen,
            "location_dest_id": destino,
            "move_ids": [
                [0, 0, {"product_id": id_variantes[ref], "product_uom_qty": cantidad, "location_id": origen, "location_dest_id": destino}]
                for ref, cantidad in documento.lineas
            ],
        },
    )
    odoo.llamar("stock.picking", "action_confirm", ids=[id_albaran])
    demo_02._cerrar(odoo, id_albaran, en_utc(documento))


def cargar_documentos(odoo: ClienteOdoo, entorno: Entorno, id_variantes: dict[str, int]) -> None:
    """En orden de fecha, como ocurrieron: así Odoo no ve nunca una venta antes de su entrada."""
    documentos = escenario.documentos()
    for posicion, documento in enumerate(documentos, start=1):
        try:
            cargar_albaran(odoo, documento, entorno, id_variantes)
        except demo_02.ERRORES_DE_CARGA as error:
            raise demo_02.CargaIncompleta(f"falló {documento.numero} ({posicion} de {len(documentos)}): {error}") from error
        if posicion % AVISAR_CADA == 0:
            print(f"  {posicion} de {len(documentos)} documentos")


def cargar_datos(odoo: ClienteOdoo, entorno: Entorno) -> None:
    """Todo lo que escribe datos. Si falla a medias, la base hay que restaurarla antes de repetir."""
    try:
        id_proveedores = demo_01.crear_proveedores(odoo)
        print(f"Proveedores: {len(id_proveedores)}")
        id_familias = crear_familias(odoo)
        print(f"Familias: {len(id_familias)}")
        id_variantes = crear_articulos(odoo, id_proveedores, id_familias)
        print(f"Variantes: {len(id_variantes)}")
        cargar_documentos(odoo, entorno, id_variantes)
        print(f"Documentos: {len(escenario.documentos())}")
    except demo_02.ERRORES_DE_CARGA as error:
        raise demo_02.CargaIncompleta(str(error)) from error


def main() -> int:
    try:
        with ClienteOdoo.desde_env(VARIABLE_CLAVE, VARIABLE_BASE, BASE_DEMO_03) as odoo:
            demo_01.comprobar_base_sin_datos(odoo)
            entorno = preparar_entorno(odoo)
            print("Almacén, ubicaciones y tipos de operación: listos")
            cargar_datos(odoo, entorno)
    except demo_02.CargaIncompleta as error:
        print(f"Carga detenida: {error}")
        print(f"La base {BASE_DEMO_03} queda a medias: restaura la copia limpia antes de repetir (ver odoo/README.md).")
        return 1
    except demo_02.ERRORES_DE_CARGA as error:
        print(f"Carga detenida antes de escribir datos: {error}")
        return 1
    print("Carga terminada")
    return 0


if __name__ == "__main__":
    sys.exit(main())
