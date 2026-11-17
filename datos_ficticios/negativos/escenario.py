"""Capa: lógica. Escenario ficticio de la demo 02: ocho meses de movimientos, hojas de negativos y recuentos.

Es la fuente única: de aquí salen los CSV y la carga en Odoo. Sin IA, sin Odoo y sin reloj.
Las ventas corrientes salen de un generador con semilla fija, así que siempre son las mismas.
La historia de cada caso está escrita a mano, y cada caso usa sus propios artículos.
"""

import random
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import cache

from comun.modelo import (
    TIPOS_QUE_RESTAN,
    Articulo,
    Canal,
    EstadoMovimiento,
    HojaNegativos,
    LineaHojaNegativos,
    LineaRecuento,
    MovimientoStock,
    Proveedor,
    Recuento,
    StockUbicacion,
    TipoMovimiento,
    Ubicacion,
)
from datos_ficticios import catalogo
from datos_ficticios.catalogo import Modelo

Hueco = tuple[datetime, Canal]
"""Momento de la semana en que se registra un albarán de venta de un canal."""
Linea = tuple[str, float]
"""Referencia interna y cantidad, siempre positiva: el signo lo pone el tipo de movimiento."""

SEMILLA = "motodemo-negativos-v1"
ALMACEN = catalogo.ALMACEN_CENTRAL
UBICACION_STOCK = catalogo.UBICACION_RECEPCION
ZONAS = ("almacén", "tienda", "devoluciones")
"""Zonas físicas del único almacén: el ERP no las conoce."""

PERIODO_DESDE = datetime(2026, 3, 1)
PERIODO_HASTA = datetime(2026, 10, 31, 23, 59)
INICIO_DEL_CIERRE = datetime(2026, 9, 12, 23, 59)
FIN_DE_LA_HISTORIA_NORMAL = datetime(2026, 10, 10, 23, 59)
FECHA_EXPORTACION = datetime(2026, 11, 2, 9, 0)
PROBABILIDAD_DE_VENTA = 0.18
PROBABILIDAD_DE_VENDER_DOS = 0.15
SECUENCIA_EAN = 1001
HORA_WEB, HORA_TIENDA = 9, 12
MIERCOLES, SABADO = 2, 5

HECHO, PENDIENTE = EstadoMovimiento.HECHO, EstadoMovimiento.PENDIENTE
COMPRA = TipoMovimiento.ENTRADA_COMPRA
DEVOLUCION = TipoMovimiento.DEVOLUCION_CLIENTE
TRASPASO_SALIDA = TipoMovimiento.TRASPASO_SALIDA
TRASPASO_ENTRADA = TipoMovimiento.TRASPASO_ENTRADA

MODELOS = (
    Modelo("CIN", "Casco integral Demo Ruta", "ALFA", 95.0, ("S", "M", "L", "XL"), ("Negro",)),
    Modelo("CJT", "Casco jet Demo Urbano", "ALFA", 60.0, ("S", "M", "L"), ("Negro", "Blanco")),
    Modelo("CHT", "Chaqueta textil Demo Viento", "BETA", 85.0, ("S", "M", "L", "XL"), ("Negro",)),
    Modelo("CHP", "Chaqueta piel Demo Clásica", "BETA", 150.0, ("M", "L", "XL"), ("Negro", "Gris")),
    Modelo("PTT", "Pantalón textil Demo Viento", "GAMMA", 65.0, ("S", "M", "L", "XL"), ("Negro",)),
    Modelo("PTV", "Pantalón vaquero Demo Ciudad", "GAMMA", 50.0, ("40", "42", "44"), ("Azul",)),
)
FAMILIAS = {
    "CIN": "Cascos",
    "CJT": "Cascos",
    "CHT": "Chaquetas",
    "CHP": "Chaquetas",
    "PTT": "Pantalones",
    "PTV": "Pantalones",
}
DIAS_PRIMER_PEDIDO = (2, 3, 4, 5, 6, 9)  # de marzo, un modelo por día
DIAS_SEGUNDO_PEDIDO = (15, 16, 17, 18, 19, 22)  # de junio
DIAS_DE_ANTELACION = 10


@dataclass(frozen=True)
class Pedido:
    """Pedido de compra. `fecha_entrada` es cuándo entró o, si está pendiente, cuándo se espera."""

    numero: str
    proveedor: str
    fecha_pedido: datetime
    fecha_entrada: datetime
    lineas: tuple[Linea, ...]
    estado: EstadoMovimiento = HECHO


@dataclass(frozen=True)
class Documento:
    """Un albarán del ERP: todas sus líneas comparten fecha, tipo y estado."""

    numero: str
    fecha: datetime
    tipo: TipoMovimiento
    lineas: tuple[Linea, ...]
    estado: EstadoMovimiento = HECHO
    canal: Canal | None = None
    documento_base: str | None = None


@dataclass(frozen=True)
class CasoNegativo:
    """Caso de evaluación: qué pasó de verdad, para comparar después con lo que diga la herramienta."""

    numero: int
    titulo: str
    hoja: str
    codigos: tuple[str, ...]
    causa_real: str


def _hueco(mes: int, dia: int, dia_de_la_semana: int, hora: int, canal: Canal) -> Hueco:
    fecha = datetime(2026, mes, dia, hora)
    if fecha.weekday() != dia_de_la_semana:
        raise ValueError(f"El {dia}/{mes} no es el día de la semana de las ventas de {canal.value}")
    return fecha, canal


def _miercoles(mes: int, dia: int) -> Hueco:
    return _hueco(mes, dia, MIERCOLES, HORA_WEB, Canal.WEB)


def _sabado(mes: int, dia: int) -> Hueco:
    return _hueco(mes, dia, SABADO, HORA_TIENDA, Canal.TIENDA)


M21, S24, M28, S31 = _miercoles(10, 21), _sabado(10, 24), _miercoles(10, 28), _sabado(10, 31)

# Ventas registradas cuando el ERP ya marcaba cero: son las que dejan el stock en negativo
VENTAS_DEL_GUION: dict[str, tuple[tuple[Hueco, float], ...]] = {
    "CIN-M-NEG": ((M21, 2), (S24, 3), (M28, 1), (S31, 1)),
    "CIN-L-NEG": ((M21, 2), (S24, 2), (M28, 2), (S31, 1)),
    "CJT-M-NEG": ((M21, 2), (S24, 2), (M28, 1), (S31, 2)),
    "CJT-S-NEG": ((S24, 1), (S31, 1)),
    "CJT-S-BLA": ((M21, 1), (S24, 1), (M28, 1)),
    "CHT-M-NEG": ((S24, 2), (M28, 1), (S31, 2)),
    "CHP-L-NEG": ((S24, 1), (S31, 1)),
    "CHT-L-NEG": ((S24, 2), (S31, 2)),
    "CHT-S-NEG": ((M21, 1), (S24, 1), (M28, 1)),
    "PTT-M-NEG": ((S24, 1), (M28, 1), (S31, 1)),
    "PTT-L-NEG": ((S24, 1), (S31, 1)),
    "PTV-42-AZU": ((M21, 1), (S24, 2), (M28, 1), (S31, 2)),
    "PTV-40-AZU": ((S24, 1), (S31, 1)),
    "PTT-S-NEG": ((M21, 1), (S24, 1), (M28, 1), (S31, 1)),
    "CHP-M-GRI": (
        (_miercoles(3, 11), 1),
        (_sabado(3, 28), 1),
        (_miercoles(4, 15), 1),
        (_sabado(5, 9), 1),
        (_miercoles(5, 27), 1),
        (_sabado(6, 13), 1),
        (_sabado(6, 27), 1),
    ),
}
SIN_HISTORIA_BASE = frozenset({"CHP-M-GRI"})
"""Su stock viene de antes del periodo: dentro de él no tiene ninguna entrada."""
CERRADOS_A_CERO = (frozenset(VENTAS_DEL_GUION) - SIN_HISTORIA_BASE) | {"CJT-L-NEG"}
"""Artículos que llegan a cero el 10 de octubre, antes de que empiece la historia de su caso."""

PEDIDOS_DEL_GUION = (
    Pedido("PC-090", "BETA", datetime(2025, 10, 6, 9), datetime(2025, 10, 15, 10), (("CHP-M-GRI", 6),)),
    Pedido("PC-118", "ALFA", datetime(2026, 10, 12, 9), datetime(2026, 10, 20, 10), (("CIN-M-NEG", 7),), PENDIENTE),
    Pedido("PC-119", "ALFA", datetime(2026, 10, 12, 9, 30), datetime(2026, 10, 20, 10, 30), (("CIN-L-NEG", 4),), PENDIENTE),
    Pedido(
        "PC-120",
        "ALFA",
        datetime(2026, 10, 13, 9),
        datetime(2026, 10, 22, 10),
        (("CJT-S-NEG", 2), ("CJT-S-BLA", 3)),
        PENDIENTE,
    ),
    # Pendiente cuando se exportó la hoja; se le dio entrada al día siguiente
    Pedido("PC-121", "BETA", datetime(2026, 10, 13, 9, 30), datetime(2026, 11, 3, 10), (("CHT-S-NEG", 5),)),
    Pedido("PC-122", "GAMMA", datetime(2026, 10, 14, 9), datetime(2026, 10, 22, 10, 30), (("PTT-L-NEG", 4),), PENDIENTE),
    Pedido("PC-123", "GAMMA", datetime(2026, 10, 14, 9, 30), datetime(2026, 10, 20, 11), (("PTV-42-AZU", 6),), PENDIENTE),
    Pedido("PC-124", "GAMMA", datetime(2026, 10, 15, 9), datetime(2026, 10, 22, 11), (("PTV-40-AZU", 2),), PENDIENTE),
    Pedido("PC-125", "GAMMA", datetime(2026, 10, 15, 9, 30), datetime(2026, 10, 27, 10), (("PTT-S-NEG", 4),), PENDIENTE),
)

# Documentos que no son ventas ni recepciones de un pedido: prefijo, fecha, tipo, líneas y estado
OTROS_DOCUMENTOS = (
    ("DEV", datetime(2026, 4, 14, 17), DEVOLUCION, (("CJT-M-BLA", 1),), HECHO),
    ("TRS", datetime(2026, 6, 25, 16), TRASPASO_SALIDA, (("CIN-S-NEG", 2), ("CHT-XL-NEG", 2)), HECHO),
    ("TRS", datetime(2026, 6, 26, 16), TRASPASO_SALIDA, (("PTV-44-AZU", 1), ("CJT-L-BLA", 1)), HECHO),
    ("DEV", datetime(2026, 7, 2, 17), DEVOLUCION, (("PTT-XL-NEG", 1),), HECHO),
    ("TRE", datetime(2026, 9, 8, 11), TRASPASO_ENTRADA, (("CIN-XL-NEG", 2), ("CHP-XL-NEG", 1)), HECHO),
    ("DEV", datetime(2026, 9, 22, 17), DEVOLUCION, (("CHP-XL-GRI", 1),), HECHO),
    # Caso 6: llegaron 7 de la talla M y la entrada, sin pedido, se registró en la L
    ("ENT", datetime(2026, 10, 19, 10, 30), COMPRA, (("CJT-L-NEG", 7),), HECHO),
    # Caso 3: la franquicia envió 5; el traspaso sigue en tránsito en el ERP
    ("TRE", datetime(2026, 10, 22, 15), TRASPASO_ENTRADA, (("CHT-M-NEG", 5),), PENDIENTE),
    # Segunda explicación posible del pantalón S, además de su pedido pendiente
    ("TRE", datetime(2026, 10, 23, 15), TRASPASO_ENTRADA, (("PTT-S-NEG", 4),), PENDIENTE),
)
PREFIJOS_DE_VENTA = {Canal.WEB: "WEB", Canal.TIENDA: "TPV"}

CODIGO_INEXISTENTE = "CIN-XXL-NEG"
DESCRIPCION_INEXISTENTE = "Casco integral Demo Ruta XXL Negro"
STOCK_INEXISTENTE = -1
LINEAS_DE_HOJA = {
    "Cascos": ("CIN-M-NEG", "CIN-L-NEG", "CJT-M-NEG", "CJT-S-NEG", "CJT-S-BLA", CODIGO_INEXISTENTE),
    "Chaquetas": ("CHT-M-NEG", "CHP-L-NEG", "CHT-L-NEG", "CHT-S-NEG", "CHP-M-GRI"),
    "Pantalones": ("PTT-M-NEG", "PTT-L-NEG", "PTV-42-AZU", "PTV-40-AZU", "PTT-S-NEG"),
}
FECHAS_DE_RECUENTO = {
    "Cascos": datetime(2026, 11, 4, 10),
    "Chaquetas": datetime(2026, 11, 4, 11),
    "Pantalones": datetime(2026, 11, 4, 12),
}
CONTADOS_ADEMAS = {
    "Cascos": ("CJT-M-BLA", "CJT-L-NEG"),
    "Chaquetas": ("CHP-L-GRI", "CHP-XL-NEG", "CHP-XL-GRI"),
    "Pantalones": ("PTT-XL-NEG", "PTV-44-AZU"),
}
"""Artículos que la persona cuenta aunque no estén en la hoja: las otras tallas y colores del mismo modelo
con stock en el ERP, que pide la hoja de recuento por si hay un cruce."""
FISICO = {
    ("CHP-L-NEG", "devoluciones"): 1,
    ("CHT-L-NEG", "tienda"): 2,
    ("CHT-S-NEG", "almacén"): 2,
    ("PTT-L-NEG", "almacén"): 2,
    # Contados además de la hoja: todos cuadran con el ERP, salvo CJT-L-NEG, que es la otra mitad del caso 6
    ("CJT-M-BLA", "almacén"): 1,
    ("CHP-L-GRI", "almacén"): 4,
    ("CHP-L-GRI", "tienda"): 2,
    ("CHP-XL-NEG", "almacén"): 5,
    ("CHP-XL-GRI", "almacén"): 5,
    ("PTT-XL-NEG", "almacén"): 1,
    ("PTV-44-AZU", "almacén"): 5,
}
"""Lo que hay de verdad en cada zona; lo que no aparece aquí es cero."""
ERRORES_AL_TECLEAR = {("PTT-L-NEG", "almacén"): 200}

CASOS = (
    CasoNegativo(1, "Explicado por pedido pendiente", "Cascos", ("CIN-M-NEG",), "Llegaron las 7 de PC-118 y se vendieron sin darles entrada."),
    CasoNegativo(2, "Parcialmente explicado", "Cascos", ("CIN-L-NEG",), "Llegaron las 4 de PC-119 sin entrada; las otras 3 vendidas no tienen documento."),
    CasoNegativo(3, "Explicado por traspaso en tránsito", "Chaquetas", ("CHT-M-NEG",), "La franquicia envió 5; se vendieron sin recibir el traspaso en el ERP."),
    CasoNegativo(4, "Devolución física sin registrar", "Chaquetas", ("CHP-L-NEG",), "Un cliente devolvió 3 sin registrar; 2 se revendieron y 1 sigue en devoluciones."),
    CasoNegativo(5, "Material en la tienda sin traspaso registrado", "Chaquetas", ("CHT-L-NEG",), "Una franquicia envió 6 sin traspaso; 4 se vendieron y 2 están en la tienda."),
    CasoNegativo(6, "Talla cruzada", "Cascos", ("CJT-M-NEG",), "Llegaron 7 de la talla M y la entrada se registró en la L, que tiene 7 de más."),
    CasoNegativo(7, "Negativo que ya se resolvió solo", "Chaquetas", ("CHT-S-NEG",), "La entrada de PC-121 se dio el 3 de noviembre, después de exportar la hoja."),
    CasoNegativo(8, "Sin explicar", "Pantalones", ("PTT-M-NEG",), "Desconocida: se vendieron 3 de más y no hay ningún documento que lo justifique."),
    CasoNegativo(9, "Sin punto de partida fiable", "Chaquetas", ("CHP-M-GRI",), "El stock venía de antes del periodo y no se sabe cuánto había."),
    CasoNegativo(10, "Código que no existe en el ERP", "Cascos", (CODIGO_INEXISTENTE,), "La hoja trae un código que no está dado de alta."),
    CasoNegativo(11, "Recuento con un número absurdo", "Pantalones", ("PTT-L-NEG",), "Llegaron las 4 de PC-122 sin entrada y quedan 2; se teclearon 200."),
    CasoNegativo(12, "Varios artículos del mismo modelo", "Cascos", ("CJT-S-NEG", "CJT-S-BLA"), "Llegó PC-120 con 2 y 3 unidades, y se vendieron sin darles entrada."),
    CasoNegativo(13, "Dos explicaciones posibles", "Pantalones", ("PTT-S-NEG",), "Se vendieron las 4 del traspaso; el pedido PC-125 aún no ha llegado."),
)


def proveedores() -> tuple[Proveedor, ...]:
    return catalogo.PROVEEDORES


def ubicaciones() -> tuple[Ubicacion, ...]:
    return (Ubicacion(codigo=UBICACION_STOCK, almacen=ALMACEN),)


def casos() -> tuple[CasoNegativo, ...]:
    return CASOS


@cache
def articulos() -> tuple[Articulo, ...]:
    variantes = (
        (modelo, talla, color) for modelo in MODELOS for talla in modelo.tallas for color in modelo.colores
    )
    return tuple(
        Articulo(
            ref_interna=f"{modelo.prefijo}-{talla}-{catalogo.COLORES[color]}",
            ref_proveedor=f"{modelo.proveedor}-{secuencia:04d}",
            descripcion=modelo.descripcion,
            talla=talla,
            color=color,
            ean=catalogo.calcular_ean(secuencia),
            proveedor=modelo.proveedor,
            modelo=modelo.prefijo,
        )
        for secuencia, (modelo, talla, color) in enumerate(variantes, start=SECUENCIA_EAN)
    )


def _pedidos_base() -> Iterator[Pedido]:
    """Dos pedidos por modelo, en marzo y en junio, con todas sus variantes."""
    for posicion, modelo in enumerate(MODELOS):
        referencias = [
            a.ref_interna for a in articulos() if a.modelo == modelo.prefijo and a.ref_interna not in SIN_HISTORIA_BASE
        ]
        primera = datetime(2026, 3, DIAS_PRIMER_PEDIDO[posicion], 10)
        segunda = datetime(2026, 6, DIAS_SEGUNDO_PEDIDO[posicion], 10)
        antelacion = timedelta(days=DIAS_DE_ANTELACION)
        yield Pedido(
            f"PC-{101 + posicion}",
            modelo.proveedor,
            primera - antelacion,
            primera,
            tuple((ref, 8 + 2 * (i % 3)) for i, ref in enumerate(referencias)),
        )
        yield Pedido(
            f"PC-{107 + posicion}",
            modelo.proveedor,
            segunda - antelacion,
            segunda,
            tuple((ref, 4 + 2 * (i % 2)) for i, ref in enumerate(referencias)),
        )


@cache
def pedidos() -> tuple[Pedido, ...]:
    return tuple(sorted((*PEDIDOS_DEL_GUION, *_pedidos_base()), key=lambda p: p.fecha_pedido))


@cache
def _huecos() -> tuple[Hueco, ...]:
    """Un albarán de venta web cada miércoles y uno de tienda cada sábado."""
    huecos: list[Hueco] = []
    dia = PERIODO_DESDE
    while dia <= PERIODO_HASTA:
        if dia.weekday() == MIERCOLES:
            huecos.append((dia.replace(hour=HORA_WEB), Canal.WEB))
        if dia.weekday() == SABADO:
            huecos.append((dia.replace(hour=HORA_TIENDA), Canal.TIENDA))
        dia += timedelta(days=1)
    return tuple(huecos)


def _signo(tipo: TipoMovimiento) -> int:
    return -1 if tipo in TIPOS_QUE_RESTAN else 1


def _cambios_ya_decididos() -> dict[str, list[tuple[datetime, float]]]:
    """Lo que entra y sale de cada artículo sin contar las ventas: recepciones, traspasos y devoluciones hechos."""
    cambios: dict[str, list[tuple[datetime, float]]] = {}
    recepciones = ((p.fecha_entrada, COMPRA, p.lineas, p.estado) for p in pedidos())
    otros = ((fecha, tipo, lineas, estado) for _, fecha, tipo, lineas, estado in OTROS_DOCUMENTOS)
    for fecha, tipo, lineas, estado in (*recepciones, *otros):
        if estado != HECHO:
            continue
        for ref, cantidad in lineas:
            cambios.setdefault(ref, []).append((fecha, _signo(tipo) * cantidad))
    return cambios


def _ventas_al_azar(ref: str, cambios: list[tuple[datetime, float]], hasta: datetime) -> tuple[dict[Hueco, float], float]:
    """Ventas corrientes de un artículo hasta una fecha, sin vender nunca lo que no hay. Devuelve también el stock final."""
    azar = random.Random(f"{SEMILLA}:{ref}")
    por_aplicar = sorted(c for c in cambios if c[0] <= hasta)
    ventas: dict[Hueco, float] = {}
    stock = 0.0

    def aplicar_hasta(fecha: datetime) -> None:
        nonlocal stock
        while por_aplicar and por_aplicar[0][0] <= fecha:
            stock += por_aplicar.pop(0)[1]
            if stock < 0:
                raise ValueError(f"El escenario deja en negativo a {ref} fuera de su caso")

    for hueco in (h for h in _huecos() if h[0] <= hasta):
        aplicar_hasta(hueco[0])
        if azar.random() >= PROBABILIDAD_DE_VENTA:
            continue
        cantidad = 2 if azar.random() < PROBABILIDAD_DE_VENDER_DOS else 1
        if stock >= cantidad:
            ventas[hueco] = cantidad
            stock -= cantidad
    aplicar_hasta(hasta)
    return ventas, stock


def _ventas_de_cierre(stock: float) -> dict[Hueco, float]:
    """Reparte lo que queda entre las últimas semanas, para que el artículo llegue a cero antes de su caso."""
    if stock != int(stock):
        raise ValueError(f"El cierre solo reparte unidades enteras, no {stock}")
    huecos = [h for h in _huecos() if INICIO_DEL_CIERRE < h[0] <= FIN_DE_LA_HISTORIA_NORMAL]
    base, resto = divmod(int(stock), len(huecos))
    cantidades = (base + (1 if posicion < resto else 0) for posicion in range(len(huecos)))
    return {hueco: cantidad for hueco, cantidad in zip(huecos, cantidades) if cantidad}


def _ventas_por_articulo() -> dict[str, dict[Hueco, float]]:
    cambios = _cambios_ya_decididos()
    ventas: dict[str, dict[Hueco, float]] = {}
    for articulo in articulos():
        ref = articulo.ref_interna
        propias: dict[Hueco, float] = {}
        if ref in CERRADOS_A_CERO:
            if any(INICIO_DEL_CIERRE < fecha <= FIN_DE_LA_HISTORIA_NORMAL for fecha, _ in cambios.get(ref, [])):
                raise ValueError(f"{ref} tiene una entrada o salida durante su cierre: no llegaría a cero")
            propias, stock = _ventas_al_azar(ref, cambios.get(ref, []), INICIO_DEL_CIERRE)
            propias = propias | _ventas_de_cierre(stock)
        elif ref not in SIN_HISTORIA_BASE:
            propias, _ = _ventas_al_azar(ref, cambios.get(ref, []), PERIODO_HASTA)
        del_guion = dict(VENTAS_DEL_GUION.get(ref, ()))
        ventas[ref] = {h: propias.get(h, 0) + del_guion.get(h, 0) for h in (*propias, *del_guion)}
    return ventas


def _documentos_de_venta() -> Iterator[Documento]:
    por_hueco: dict[Hueco, dict[str, float]] = {}
    for ref, ventas in _ventas_por_articulo().items():
        for hueco, cantidad in ventas.items():
            por_hueco.setdefault(hueco, {})[ref] = cantidad
    contador: Counter[Canal] = Counter()
    for (fecha, canal), lineas in sorted(por_hueco.items(), key=lambda par: par[0][0]):
        contador[canal] += 1
        yield Documento(
            numero=f"{PREFIJOS_DE_VENTA[canal]}/{contador[canal]:05d}",
            fecha=fecha,
            tipo=TipoMovimiento.SALIDA_VENTA,
            lineas=tuple(lineas.items()),
            canal=canal,
        )


def _documentos_sin_venta() -> Iterator[Documento]:
    """Recepciones de pedidos, traspasos, devoluciones y la entrada sin pedido, numerados por fecha."""
    de_pedidos = (("ENT", p.fecha_entrada, COMPRA, p.lineas, p.estado, p.numero) for p in pedidos())
    otros = ((*documento, None) for documento in OTROS_DOCUMENTOS)
    contador: Counter[str] = Counter()
    for prefijo, fecha, tipo, lineas, estado, base in sorted((*de_pedidos, *otros), key=lambda d: d[1]):
        contador[prefijo] += 1
        yield Documento(
            numero=f"{prefijo}/{contador[prefijo]:05d}",
            fecha=fecha,
            tipo=tipo,
            lineas=lineas,
            estado=estado,
            documento_base=base,
        )


@cache
def documentos() -> tuple[Documento, ...]:
    return tuple(sorted((*_documentos_sin_venta(), *_documentos_de_venta()), key=lambda d: (d.fecha, d.numero)))


@cache
def movimientos() -> tuple[MovimientoStock, ...]:
    """Todo el historial, con lo pendiente y con lo anterior al periodo."""
    return tuple(
        MovimientoStock(
            fecha=d.fecha,
            ref_interna=ref,
            almacen=ALMACEN,
            tipo=d.tipo,
            cantidad=_signo(d.tipo) * cantidad,
            documento=d.numero,
            estado=d.estado,
            canal=d.canal,
            documento_base=d.documento_base,
        )
        for d in documentos()
        for ref, cantidad in d.lineas
    )


def movimientos_del_periodo() -> tuple[MovimientoStock, ...]:
    """Lo que saldría en una exportación del ERP: nada hecho antes del primer día del periodo.

    Lo pendiente sale siempre, aunque su fecha prevista sea anterior: un pedido atrasado es justo lo que puede
    explicar un negativo.
    """
    return tuple(m for m in movimientos() if m.fecha >= PERIODO_DESDE or m.estado == PENDIENTE)


def stock_en(fecha: datetime) -> dict[str, float]:
    """Stock del ERP de cada artículo en un momento: la suma de lo hecho hasta entonces."""
    stock = {a.ref_interna: 0.0 for a in articulos()}
    for movimiento in movimientos():
        if movimiento.estado == HECHO and movimiento.fecha <= fecha:
            stock[movimiento.ref_interna] += movimiento.cantidad
    return stock


def stock_actual() -> tuple[StockUbicacion, ...]:
    """Stock del ERP con todo lo hecho, incluida la entrada posterior a la exportación de las hojas."""
    return tuple(
        StockUbicacion(ref_interna=ref, ubicacion=UBICACION_STOCK, cantidad=cantidad)
        for ref, cantidad in stock_en(datetime.max).items()
    )


def hojas() -> tuple[HojaNegativos, ...]:
    en_la_exportacion = stock_en(FECHA_EXPORTACION)
    por_ref = {a.ref_interna: a for a in articulos()}

    def linea(codigo: str) -> LineaHojaNegativos:
        if codigo == CODIGO_INEXISTENTE:
            return LineaHojaNegativos(codigo=codigo, descripcion=DESCRIPCION_INEXISTENTE, stock_actual=STOCK_INEXISTENTE)
        articulo = por_ref[codigo]
        descripcion = f"{articulo.descripcion} {articulo.talla} {articulo.color}"
        return LineaHojaNegativos(codigo=codigo, descripcion=descripcion, stock_actual=en_la_exportacion[codigo])

    return tuple(
        HojaNegativos(
            nombre=nombre,
            almacen=ALMACEN,
            fecha_exportacion=FECHA_EXPORTACION,
            lineas=tuple(linea(codigo) for codigo in codigos),
        )
        for nombre, codigos in LINEAS_DE_HOJA.items()
    )


def recuentos() -> tuple[Recuento, ...]:
    """Lo que la persona teclea al contar cada hoja: una línea por artículo y zona, también cuando no hay nada."""

    def contado(codigo: str, zona: str) -> float:
        clave = (codigo, zona)
        return ERRORES_AL_TECLEAR.get(clave, FISICO.get(clave, 0))

    return tuple(
        Recuento(
            hoja=nombre,
            fecha=FECHAS_DE_RECUENTO[nombre],
            lineas=tuple(
                LineaRecuento(codigo=codigo, zona=zona, cantidad=contado(codigo, zona))
                for codigo in (*codigos, *CONTADOS_ADEMAS.get(nombre, ()))
                if codigo != CODIGO_INEXISTENTE
                for zona in ZONAS
            ),
        )
        for nombre, codigos in LINEAS_DE_HOJA.items()
    )
