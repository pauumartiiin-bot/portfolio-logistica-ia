"""Capa: integración. Lee Odoo por la API JSON-2 y lo convierte al modelo común. Solo lectura.

El lector solo deja pasar métodos de lectura: cualquier otro se rechaza antes de llegar a Odoo. Se suma a la
clave del usuario de lectura (ver docs/DECISIONES.md, D-002 y D-015).

Qué cuenta como «entrada»: toda recepción sin validar o validada. Odoo no permite saber si una recepción sin
validar se ha contado: cambiar una cantidad en pantalla no marca la línea como recogida (`picked`), comprobado
por Pau el 11 nov. Por eso qué recepción se revisa lo elige la persona (ver D-015).

Para la demo 02, `leer_negativos` lee además el historial de movimientos de un almacén, como una exportación
del ERP desde una fecha: el tipo de cada movimiento sale de dónde viene y adónde va el material, y el canal de
una venta, de su tipo de operación (ver D-031). Si algo no se puede traducir sin riesgo de dar una cifra falsa
(un movimiento de un tipo desconocido, una unidad distinta de la del artículo, un artículo que no se ve),
la lectura se detiene con un aviso en vez de seguir: falla cerrada.
"""

import os
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import httpx
from dotenv import load_dotenv

from comun.modelo import (
    Articulo,
    Canal,
    DatosErp,
    EstadoMovimiento,
    MovimientoStock,
    Entrada,
    EstadoEntrada,
    LineaEntrada,
    LineaPedido,
    PedidoCompra,
    Proveedor,
    StockUbicacion,
    TipoMovimiento,
    Ubicacion,
)

RAIZ_DEL_REPOSITORIO = Path(__file__).parents[2]
METODOS_DE_LECTURA = frozenset({"search_read", "read", "search_count", "fields_get", "has_access"})
ATRIBUTO_TALLA = "Talla"
ATRIBUTO_COLOR = "Color"
ESTADOS_DE_ENTRADA = {"assigned": EstadoEntrada.BORRADOR, "done": EstadoEntrada.CONTABILIZADA}
ESTADOS_DE_PEDIDO = ("purchase", "done")
SEGUNDOS_DE_ESPERA = 60
TIPO_SEGUN_UBICACIONES = {
    ("supplier", "internal"): TipoMovimiento.ENTRADA_COMPRA,
    ("customer", "internal"): TipoMovimiento.DEVOLUCION_CLIENTE,
    ("internal", "customer"): TipoMovimiento.SALIDA_VENTA,
    ("internal", "transit"): TipoMovimiento.TRASPASO_SALIDA,
    ("transit", "internal"): TipoMovimiento.TRASPASO_ENTRADA,
    ("inventory", "internal"): TipoMovimiento.AJUSTE,
    ("internal", "inventory"): TipoMovimiento.AJUSTE,
    ("internal", "supplier"): TipoMovimiento.DEVOLUCION_PROVEEDOR,
}
"""De dónde viene y adónde va el material dice qué movimiento es.

Una ubicación interna de otro almacén, de otra compañía o sin almacén cuenta como tránsito. Entre dos zonas
del mismo almacén (por ejemplo, la recepción en dos pasos) el stock del almacén no cambia y no se cuenta.
"""
FORMATO_FECHA_ODOO = "%Y-%m-%d %H:%M:%S"
MAXIMO_EN_UN_AVISO = 5
CANALES_POR_CODIGO = {"WEB": Canal.WEB, "TPV": Canal.TIENDA}
"""Código corto del tipo de operación de cada canal de venta (se crean a mano en Odoo; ver odoo/README.md)."""
ESTADOS_HECHOS = frozenset({"done"})
ESTADOS_PENDIENTES = frozenset({"waiting", "confirmed", "partially_available", "assigned"})


class ErrorOdoo(Exception):
    """Error devuelto por Odoo. Nunca incluye la clave."""


class Lector(Protocol):
    def buscar(self, modelo: str, dominio: list, campos: list[str]) -> list[dict]: ...


def direccion_directa(url: str) -> str:
    """Cambia «localhost» por 127.0.0.1, que es donde Docker publica Odoo.

    En Windows, «localhost» prueba antes la dirección IPv6 y espera unos dos segundos en cada llamada,
    porque Odoo cierra la conexión tras cada respuesta. Con cientos de llamadas, pasa de minutos a segundos.
    """
    partes = urlparse(url)
    if partes.hostname != "localhost":
        return url
    puerto = f":{partes.port}" if partes.port else ""
    return partes._replace(netloc=f"127.0.0.1{puerto}").geturl()


def codigo_corto(prefijo: str | bool | None) -> str:
    """De «WH/OUT/» saca «OUT». Odoo devuelve el prefijo entero de la numeración, o False si no hay."""
    return str(prefijo or "").strip("/").split("/")[-1].upper()


class LectorOdoo:
    def __init__(self, url: str, base_datos: str, clave: str, http: httpx.Client | None = None) -> None:
        self._http = http or httpx.Client(
            base_url=direccion_directa(url),
            headers={"Authorization": f"bearer {clave}", "X-Odoo-Database": base_datos},
            timeout=SEGUNDOS_DE_ESPERA,
        )

    @classmethod
    def desde_env(cls, variable_base: str = "ODOO_DB", variable_clave: str = "ODOO_API_KEY_LECTURA") -> "LectorOdoo":
        """Cada base tiene sus claves: la de la demo 02 usa ODOO_DB_NEGATIVOS y ODOO_API_KEY_LECTURA_NEGATIVOS."""
        load_dotenv(RAIZ_DEL_REPOSITORIO / ".env")
        nombres = ("ODOO_URL", variable_base, variable_clave)
        valores = [os.getenv(nombre, "").strip() for nombre in nombres]
        if not all(valores):
            raise ErrorOdoo(f"Faltan {', '.join(nombres)} en .env")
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


# --- Demo 02: historial de movimientos de un almacén


def _fecha(valor: str) -> datetime:
    return datetime.fromisoformat(valor)


def _almacen(lector: Lector, codigo_almacen: str) -> dict:
    almacenes = [a for a in lector.buscar("stock.warehouse", [["code", "=", codigo_almacen]], ["id", "name", "code"]) if a["code"] == codigo_almacen]
    if len(almacenes) != 1:
        raise ErrorOdoo(f"No hay un único almacén con código {codigo_almacen}")
    return almacenes[0]


def _usos(lector: Lector, id_almacen: int) -> dict[int, str]:
    """Uso de cada ubicación visto desde el almacén: una ubicación interna de otro almacén cuenta como tránsito."""
    usos = {}
    for u in lector.buscar("stock.location", [], ["id", "usage", "warehouse_id"]):
        if u["usage"] == "internal":
            usos[u["id"]] = "internal" if u["warehouse_id"] == id_almacen else "transit"
        else:
            usos[u["id"]] = u["usage"]
    return usos


def _pedido_de_cada_linea(lector: Lector, ids_de_linea: set[int]) -> dict[int, str]:
    if not ids_de_linea:
        return {}
    lineas = lector.buscar("purchase.order.line", [["id", "in", sorted(ids_de_linea)]], ["id", "order_id"])
    ids_de_pedido = sorted({l["order_id"] for l in lineas if l["order_id"]})
    pedidos = _por_id(lector.buscar("purchase.order", [["id", "in", ids_de_pedido]], ["id", "name"]), "name") if ids_de_pedido else {}
    return {l["id"]: pedidos.get(l["order_id"]) for l in lineas}


def _canales(lector: Lector, canales: dict[str, Canal]) -> dict[int, Canal]:
    tipos = lector.buscar("stock.picking.type", [], ["id", "sequence_code"])
    return {t["id"]: canales[codigo_corto(t["sequence_code"])] for t in tipos if codigo_corto(t["sequence_code"]) in canales}


def _unidades(lector: Lector) -> dict[int, Any]:
    return {v["id"]: v["uom_id"] for v in lector.buscar("product.product", [], ["id", "uom_id"])}


def _cita(m: dict, contexto: dict) -> str:
    albaran = contexto["albaranes"].get(m["picking_id"], {})
    return albaran.get("name") or m["reference"] or f"movimiento {m['id']}"


def _problema(m: dict, contexto: dict) -> str | None:
    """Lo que impide traducir un movimiento sin riesgo de dar una cifra falsa. None si no hay problema."""
    usos = contexto["usos"]
    origen, destino = usos.get(m["location_id"]), usos.get(m["location_dest_id"])
    if (origen == "internal") == (destino == "internal"):
        return None  # entre zonas del mismo almacén, o fuera de él: no cambia su stock
    if (origen, destino) not in TIPO_SEGUN_UBICACIONES:
        return f"de {origen} a {destino}"
    if m["product_id"] not in contexto["referencias"]:
        return "artículo que la clave de lectura no ve"
    if m["uom_id"] != contexto["unidades"].get(m["product_id"]):
        return "en una unidad distinta de la del artículo"
    return None


def _movimiento(m: dict, contexto: dict) -> MovimientoStock | None:
    """Un `stock.move` de Odoo en el modelo común, o None si no mueve el stock de este almacén."""
    tipo = TIPO_SEGUN_UBICACIONES.get((contexto["usos"].get(m["location_id"]), contexto["usos"].get(m["location_dest_id"])))
    if tipo is None:
        return None
    hecho = m["state"] in ESTADOS_HECHOS
    unidades = m["quantity"] if hecho else m["product_uom_qty"]
    if not unidades:
        return None
    albaran = contexto["albaranes"].get(m["picking_id"], {})
    signo = 1 if contexto["usos"].get(m["location_dest_id"]) == "internal" else -1
    tipo_de_operacion = albaran.get("picking_type_id") or m["picking_type_id"]
    return MovimientoStock(
        fecha=_fecha(m["date"] if hecho else albaran.get("scheduled_date") or m["date"]),
        ref_interna=contexto["referencias"][m["product_id"]],
        almacen=contexto["almacen"],
        tipo=tipo,
        cantidad=signo * unidades,
        documento=_cita(m, contexto),
        estado=EstadoMovimiento.HECHO if hecho else EstadoMovimiento.PENDIENTE,
        canal=contexto["canales"].get(tipo_de_operacion) if tipo == TipoMovimiento.SALIDA_VENTA else None,
        documento_base=contexto["pedidos"].get(m["purchase_line_id"]) if m["purchase_line_id"] else None,
    )


def dominio_de_movimientos(id_almacen: int, desde: datetime) -> list:
    """Hechos desde la fecha y todo lo pendiente, que tocan una ubicación del almacén por un lado o por el otro."""
    pendientes = sorted(ESTADOS_PENDIENTES)
    return [
        ["state", "in", sorted(ESTADOS_HECHOS | ESTADOS_PENDIENTES)],
        "|", ["location_id.warehouse_id", "=", id_almacen], ["location_dest_id.warehouse_id", "=", id_almacen],
        "|", ["state", "in", pendientes], ["date", ">=", desde.strftime(FORMATO_FECHA_ODOO)],
    ]


def _movimientos(lector: Lector, almacen: dict, referencias: dict[int, str], desde: datetime, canales: dict[str, Canal]) -> tuple[MovimientoStock, ...]:
    campos = [
        "id", "picking_id", "picking_type_id", "product_id", "uom_id", "product_uom_qty", "quantity",
        "location_id", "location_dest_id", "date", "state", "purchase_line_id", "reference",
    ]
    filas = [
        m
        for m in lector.buscar("stock.move", dominio_de_movimientos(almacen["id"], desde), campos)
        if m["state"] in ESTADOS_PENDIENTES or (m["state"] in ESTADOS_HECHOS and _fecha(m["date"]) >= desde)
    ]
    ids_de_albaran = sorted({m["picking_id"] for m in filas if m["picking_id"]})
    contexto = {
        "almacen": almacen["name"],
        "usos": _usos(lector, almacen["id"]),
        "referencias": referencias,
        "unidades": _unidades(lector),
        "albaranes": {
            a["id"]: a
            for a in (
                lector.buscar("stock.picking", [["id", "in", ids_de_albaran]], ["id", "name", "picking_type_id", "scheduled_date"])
                if ids_de_albaran
                else []
            )
        },
        "pedidos": _pedido_de_cada_linea(lector, {m["purchase_line_id"] for m in filas if m["purchase_line_id"]}),
        "canales": _canales(lector, canales),
    }
    problemas = [(f"{_cita(m, contexto)}: {p}") for m in filas if (p := _problema(m, contexto))]
    if problemas:
        resto = f" y {len(problemas) - MAXIMO_EN_UN_AVISO} más" if len(problemas) > MAXIMO_EN_UN_AVISO else ""
        raise ErrorOdoo(
            "Hay movimientos que no se pueden traducir sin riesgo de dar una cifra falsa: "
            f"{'; '.join(problemas[:MAXIMO_EN_UN_AVISO])}{resto}. Revisa D-031."
        )
    movimientos = (_movimiento(m, contexto) for m in filas)
    return tuple(sorted((m for m in movimientos if m is not None), key=lambda m: (m.fecha, m.documento, m.ref_interna)))


def leer_negativos(
    lector: Lector, desde: datetime, codigo_almacen: str = "WH", canales: dict[str, Canal] = CANALES_POR_CODIGO
) -> DatosErp:
    """Lo que la demo 02 necesita de un almacén: artículos, stock actual y movimientos desde una fecha.

    Como una exportación del ERP: no trae nada hecho antes de `desde`, ni pedidos ni entradas aparte. Lo pendiente
    de registrar llega siempre, aunque esté previsto antes de `desde`, con la cantidad pedida y la fecha prevista.
    Las fechas son las que guarda Odoo, en UTC (ver D-031).
    """
    almacen = _almacen(lector, codigo_almacen)
    referencias = _referencias(lector)
    ubicaciones = {i: u for i, u in _ubicaciones_internas(lector).items() if u["warehouse_id"] == almacen["id"]}
    codigos_proveedor = _proveedores(lector)
    return DatosErp(
        proveedores=tuple(
            Proveedor(codigo=f["ref"] or str(f["id"]), nombre=f["name"])
            for f in lector.buscar("res.partner", [["supplier_rank", ">", 0]], ["id", "ref", "name"])
        ),
        articulos=_articulos(lector, codigos_proveedor),
        ubicaciones=tuple(
            Ubicacion(codigo=u["complete_name"], almacen=almacen["name"]) for u in ubicaciones.values() if u.get("active", True)
        ),
        pedidos=(),
        entradas=(),
        stock=_stock(lector, referencias, ubicaciones),
        movimientos=_movimientos(lector, almacen, referencias, desde, canales),
    )


# --- Demo 03: entradas y stock de antes, en la hora de la tienda

ZONA_DE_LA_TIENDA = "Europe/Madrid"
DESDE_EL_PRINCIPIO = datetime(1970, 1, 1)
TRAMOS_DE_TALLA_Y_COLOR = 2


def _sin_zona(fecha: datetime) -> None:
    if fecha.tzinfo is not None:
        raise ValueError("La fecha ya trae zona horaria: aquí se esperan horas de Odoo o de la tienda, sin zona")


def hora_local(fecha_utc: datetime, zona: str) -> datetime:
    """Una hora de Odoo (UTC, sin zona) en la hora de la tienda, con su horario de verano.

    En la noche del cambio de octubre, dos horas UTC distintas dan la misma hora local (02:30 y 02:30): se pierde cuál
    fue antes. Por eso el orden de los movimientos se fija antes de convertir, con la hora UTC.
    """
    _sin_zona(fecha_utc)
    return fecha_utc.replace(tzinfo=timezone.utc).astimezone(ZoneInfo(zona)).replace(tzinfo=None)


def hora_utc(fecha_local: datetime, zona: str) -> datetime:
    """Una hora de la tienda en UTC, como la guarda Odoo. En la hora repetida del cambio de hora, la primera.

    Una hora que no existe (de 02:00 a 03:00 la noche del cambio de marzo) se toma como si aún fuera invierno.
    """
    _sin_zona(fecha_local)
    return fecha_local.replace(tzinfo=ZoneInfo(zona)).astimezone(timezone.utc).replace(tzinfo=None)


def codigo_de_modelo(referencias: list[str]) -> str | None:
    """La referencia sin sus dos últimos tramos (talla y color): CHU-M-NEG → CHU. Todas las variantes deben coincidir.

    En Odoo, una plantilla con varias variantes no tiene un código propio. Sin un código común, devuelve None.
    """
    modelos = {"-".join(r.split("-")[:-TRAMOS_DE_TALLA_Y_COLOR]) for r in referencias}
    if len(modelos) != 1 or "" in modelos:
        return None
    return modelos.pop()


def _familias(lector: Lector) -> dict[int, str | None]:
    """Familia de cada plantilla: la ruta completa de su categoría («Moto / Cascos»), para no confundir dos iguales."""
    categorias = _por_id(lector.buscar("product.category", [], ["id", "complete_name"]), "complete_name")
    return {p["id"]: categorias.get(p["categ_id"]) for p in lector.buscar("product.template", [], ["id", "categ_id"])}


def _codigos_de_modelo(articulos: tuple[Articulo, ...]) -> dict[str, str]:
    """Código de modelo de cada plantilla. Si dos plantillas darían el mismo código, las dos se quedan con su número:
    mezclarlas cruzaría avisos, respuestas de la tienda y stock de antes."""
    referencias: dict[str, list[str]] = defaultdict(list)
    for articulo in articulos:
        referencias[articulo.modelo].append(articulo.ref_interna)
    propuestos = {plantilla: codigo_de_modelo(refs) for plantilla, refs in referencias.items()}
    repetidos = {c for c, n in Counter(propuestos.values()).items() if c is not None and n > 1}
    return {plantilla: codigo if codigo and codigo not in repetidos else plantilla for plantilla, codigo in propuestos.items()}


def leer_llegadas(lector: Lector, zona: str = ZONA_DE_LA_TIENDA, codigo_almacen: str = "WH") -> DatosErp:
    """Lo que la demo 03 necesita de un almacén: artículos con familia y modelo, stock y toda la historia.

    Lee como la demo 02, pero desde la primera entrada (para saber si algo es nuevo) y sin canales de venta. Cambia
    dos cosas: el modelo de cada artículo es la parte común de sus referencias, no el número de la plantilla (las
    respuestas de la tienda se guardan por modelo), y las fechas pasan de UTC a la hora de la tienda (D-041).
    """
    datos = leer_negativos(lector, DESDE_EL_PRINCIPIO, codigo_almacen, canales={})
    familias = _familias(lector)
    codigos = _codigos_de_modelo(datos.articulos)
    articulos = tuple(
        Articulo.model_validate(a.model_dump() | {"modelo": codigos[a.modelo], "familia": familias.get(int(a.modelo))})
        for a in datos.articulos
    )
    movimientos = tuple(
        MovimientoStock.model_validate(m.model_dump() | {"fecha": hora_local(m.fecha, zona)}) for m in datos.movimientos
    )
    return DatosErp.model_validate(datos.model_dump() | {"articulos": articulos, "movimientos": movimientos})

