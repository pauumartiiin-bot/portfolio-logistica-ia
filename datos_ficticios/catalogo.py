"""Capa: lógica. Definición de los datos ficticios de MotoDemo S.L.; sin azar, sin IA y sin Odoo.

Es la fuente única: de aquí salen la carga en Odoo y los CSV.
Cada caso usa sus propios artículos, para que unos casos no alteren el stock de otros.
"""

from dataclasses import dataclass

from comun.modelo import (
    Articulo,
    Entrada,
    EstadoEntrada,
    LineaEntrada,
    LineaPedido,
    PedidoCompra,
    Proveedor,
    StockUbicacion,
    Ubicacion,
)

ALMACEN_CENTRAL = "MotoDemo Central"
ALMACEN_TIENDA = "MotoDemo Tienda"
UBICACION_RECEPCION = "WH/Stock"
UBICACION_ESTANTE = "WH/Stock/Estante A"
UBICACION_TIENDA = "TDA/Stock"
UBICACIONES = (UBICACION_RECEPCION, UBICACION_ESTANTE, UBICACION_TIENDA)

PEDIDO_RECEPCION_MANUAL = "PC-DEMO-008"
PREFIJO_EAN_INTERNO = "200"
COLORES = {"Negro": "NEG", "Azul": "AZU", "Gris": "GRI", "Rojo": "ROJ", "Blanco": "BLA", "Amarillo": "AMA"}

PROVEEDORES = (
    Proveedor(codigo="ALFA", nombre="Proveedor Demo Alfa S.L."),
    Proveedor(codigo="BETA", nombre="Proveedor Demo Beta S.L."),
    Proveedor(codigo="GAMMA", nombre="Proveedor Demo Gamma S.L."),
)


@dataclass(frozen=True)
class Modelo:
    """Un producto con sus variantes: en Odoo, `product.template`."""

    prefijo: str
    descripcion: str
    proveedor: str
    coste: float
    tallas: tuple[str, ...]
    colores: tuple[str, ...]


@dataclass(frozen=True)
class CasoEntrada:
    """Caso de evaluación que representa una entrada; 0 significa bien hecha."""

    caso: int
    descripcion: str


MODELOS = (
    Modelo("TEJ", "Tejano moto Demo Ruta", "ALFA", 45.0, ("38", "40", "42"), ("Negro", "Azul")),
    Modelo("IMP", "Impermeable Demo Lluvia", "ALFA", 30.0, ("M", "L", "XL"), ("Negro",)),
    Modelo("CHA", "Chaqueta Demo Viento", "BETA", 80.0, ("M", "L", "XL"), ("Negro", "Gris")),
    Modelo("BOT", "Botas Demo Trail", "BETA", 70.0, ("41", "42", "43"), ("Negro",)),
    Modelo("PAN", "Pantalón Demo Asfalto", "BETA", 55.0, ("M", "L"), ("Negro", "Gris")),
    Modelo("GUA", "Guantes Demo Curva", "GAMMA", 20.0, ("M", "L"), ("Negro", "Rojo")),
    Modelo("CAS", "Casco Demo Integral", "GAMMA", 90.0, ("M", "L"), ("Negro", "Blanco")),
    Modelo("CHL", "Chaleco Demo Reflectante", "GAMMA", 15.0, ("M", "L"), ("Amarillo",)),
)

PEDIDOS = (
    ("PC-DEMO-001", "ALFA", (("TEJ-40-NEG", 10), ("TEJ-42-NEG", 5))),
    ("PC-DEMO-002", "BETA", (("CHA-M-NEG", 8), ("CHA-L-NEG", 6))),
    ("PC-DEMO-003", "ALFA", (("TEJ-38-NEG", 12),)),
    ("PC-DEMO-004", "GAMMA", (("GUA-M-NEG", 15), ("GUA-L-NEG", 10))),
    ("PC-DEMO-005", "BETA", (("BOT-42-NEG", 10),)),
    ("PC-DEMO-006", "GAMMA", (("CAS-M-NEG", 20),)),
    ("PC-DEMO-007", "ALFA", (("IMP-L-NEG", 6),)),
    (PEDIDO_RECEPCION_MANUAL, "BETA", (("PAN-M-GRI", 5), ("PAN-L-GRI", 5))),
)

CASOS_ENTRADA = {
    "ENT-DEMO-001": CasoEntrada(0, "Bien hecha, antes de contabilizar"),
    "ENT-DEMO-002": CasoEntrada(0, "Bien hecha, ya contabilizada"),
    "ENT-DEMO-003": CasoEntrada(11, "Variante equivocada: pedido en negro, entrada en azul"),
    "ENT-DEMO-004": CasoEntrada(12, "Una línea entra en el almacén de la tienda"),
    "ENT-DEMO-005": CasoEntrada(13, "Cantidad mal tecleada: 100 en lugar de 10"),
    "ENT-DEMO-006": CasoEntrada(15, "Entrega parcial correcta: el pedido queda abierto"),
    "ENT-DEMO-007": CasoEntrada(16, "Stock de antes negativo"),
    "ENT-DEMO-SP1": CasoEntrada(14, "Entrada sin pedido base"),
}

# (número de entrada, estado, pedido base, líneas: referencia, cantidad y ubicación)
ENTRADAS = (
    (
        "ENT-DEMO-001",
        EstadoEntrada.BORRADOR,
        "PC-DEMO-001",
        (("TEJ-40-NEG", 10, UBICACION_RECEPCION), ("TEJ-42-NEG", 5, UBICACION_RECEPCION)),
    ),
    (
        "ENT-DEMO-002",
        EstadoEntrada.CONTABILIZADA,
        "PC-DEMO-002",
        (("CHA-M-NEG", 8, UBICACION_RECEPCION), ("CHA-L-NEG", 6, UBICACION_RECEPCION)),
    ),
    ("ENT-DEMO-003", EstadoEntrada.BORRADOR, "PC-DEMO-003", (("TEJ-38-AZU", 12, UBICACION_RECEPCION),)),
    (
        "ENT-DEMO-004",
        EstadoEntrada.BORRADOR,
        "PC-DEMO-004",
        (("GUA-M-NEG", 15, UBICACION_RECEPCION), ("GUA-L-NEG", 10, UBICACION_TIENDA)),
    ),
    ("ENT-DEMO-005", EstadoEntrada.BORRADOR, "PC-DEMO-005", (("BOT-42-NEG", 100, UBICACION_RECEPCION),)),
    ("ENT-DEMO-006", EstadoEntrada.CONTABILIZADA, "PC-DEMO-006", (("CAS-M-NEG", 12, UBICACION_RECEPCION),)),
    ("ENT-DEMO-007", EstadoEntrada.BORRADOR, "PC-DEMO-007", (("IMP-L-NEG", 6, UBICACION_RECEPCION),)),
    ("ENT-DEMO-SP1", EstadoEntrada.BORRADOR, None, (("CHL-M-AMA", 4, UBICACION_RECEPCION),)),
)

# Stock que no sigue la regla general de stock_inicial()
STOCK_ESPECIAL = (
    ("IMP-L-NEG", UBICACION_RECEPCION, -3),
    ("TEJ-40-NEG", UBICACION_ESTANTE, 7),
    ("CHA-M-NEG", UBICACION_TIENDA, 2),
    ("GUA-L-NEG", UBICACION_TIENDA, 4),
)
STOCK_BASE = 20
PASO_STOCK = 5
VARIACIONES_STOCK = 4


def calcular_ean(secuencia: int) -> str:
    """EAN-13 ficticio: el prefijo 200 está reservado para uso interno, no identifica marcas reales."""
    doce_digitos = f"{PREFIJO_EAN_INTERNO}{secuencia:09d}"
    suma = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(doce_digitos))
    return f"{doce_digitos}{(10 - suma % 10) % 10}"


def _ref_interna(modelo: Modelo, talla: str, color: str) -> str:
    return f"{modelo.prefijo}-{talla}-{COLORES[color]}"


def proveedores() -> tuple[Proveedor, ...]:
    return PROVEEDORES


def ubicaciones() -> tuple[Ubicacion, ...]:
    return (
        Ubicacion(codigo=UBICACION_RECEPCION, almacen=ALMACEN_CENTRAL),
        Ubicacion(codigo=UBICACION_ESTANTE, almacen=ALMACEN_CENTRAL),
        Ubicacion(codigo=UBICACION_TIENDA, almacen=ALMACEN_TIENDA),
    )


def articulos() -> tuple[Articulo, ...]:
    variantes = (
        (modelo, talla, color) for modelo in MODELOS for talla in modelo.tallas for color in modelo.colores
    )
    return tuple(
        Articulo(
            ref_interna=_ref_interna(modelo, talla, color),
            ref_proveedor=f"{modelo.proveedor}-{secuencia:04d}",
            descripcion=modelo.descripcion,
            talla=talla,
            color=color,
            ean=calcular_ean(secuencia),
            proveedor=modelo.proveedor,
            modelo=modelo.prefijo,
        )
        for secuencia, (modelo, talla, color) in enumerate(variantes, start=1)
    )


def pedidos() -> tuple[PedidoCompra, ...]:
    return tuple(
        PedidoCompra(
            numero=numero,
            proveedor=proveedor,
            almacen=ALMACEN_CENTRAL,
            lineas=tuple(LineaPedido(ref_interna=r, cantidad=c) for r, c in lineas),
        )
        for numero, proveedor, lineas in PEDIDOS
    )


def entradas() -> tuple[Entrada, ...]:
    return tuple(
        Entrada(
            numero=numero,
            estado=estado,
            pedido_base=pedido_base,
            lineas=tuple(LineaEntrada(ref_interna=r, cantidad=c, ubicacion=u) for r, c, u in lineas),
        )
        for numero, estado, pedido_base, lineas in ENTRADAS
    )


def stock_inicial() -> tuple[StockUbicacion, ...]:
    """Stock antes de cualquier entrada: una cantidad fija por variante, más los casos especiales."""
    especiales_en_recepcion = {r for r, u, _ in STOCK_ESPECIAL if u == UBICACION_RECEPCION}
    generales = (
        StockUbicacion(
            ref_interna=articulo.ref_interna,
            ubicacion=UBICACION_RECEPCION,
            cantidad=STOCK_BASE + PASO_STOCK * (posicion % VARIACIONES_STOCK),
        )
        for posicion, articulo in enumerate(articulos())
        if articulo.ref_interna not in especiales_en_recepcion
    )
    especiales = (StockUbicacion(ref_interna=r, ubicacion=u, cantidad=c) for r, u, c in STOCK_ESPECIAL)
    return (*generales, *especiales)


def stock_final() -> tuple[StockUbicacion, ...]:
    """Stock tras cargar los casos: el inicial más lo contabilizado; los borradores no lo mueven."""
    contabilizado = {}
    for entrada in entradas():
        if entrada.estado != EstadoEntrada.CONTABILIZADA:
            continue
        for linea in entrada.lineas:
            clave = (linea.ref_interna, linea.ubicacion)
            contabilizado[clave] = contabilizado.get(clave, 0) + linea.cantidad
    inicial = {(s.ref_interna, s.ubicacion): s.cantidad for s in stock_inicial()}
    return tuple(
        StockUbicacion(ref_interna=r, ubicacion=u, cantidad=inicial.get((r, u), 0) + contabilizado.get((r, u), 0))
        for r, u in dict.fromkeys((*inicial, *contabilizado))
    )
