"""Capa: lógica. Escenario ficticio de la demo 03: historia desde septiembre y una semana de llegadas.

Es la fuente única: de aquí salen los CSV y la carga en Odoo. Sin IA, sin Odoo y sin reloj.
Todo está escrito a mano, también lo esperado (avisos, listas de bajada y contador): es el examen de las reglas
de la Fase 2, así que no se calcula con ellas.

- Historia: una compra inicial por modelo a primeros de septiembre y ventas repartidas hasta el 14 de noviembre,
  que dejan cada variante en el nivel que necesita su caso.
- Semana de evaluación: del lunes 16 al viernes 20 de noviembre de 2026.
- Las respuestas de la tienda, el calendario de las listas y los mínimos no son del ERP: los usa la herramienta.
"""

from collections import Counter, defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime
from functools import cache

from comun.modelo import TIPOS_QUE_RESTAN, Articulo, MovimientoStock, Proveedor, StockUbicacion, TipoMovimiento, Ubicacion
from datos_ficticios import catalogo
from datos_ficticios.catalogo import Modelo
from datos_ficticios.negativos.escenario import Documento, Linea
from demos.demo_03_aviso_llegadas.modelo import (
    Aviso,
    Calendario,
    LineaBajada,
    LineaPeticion,
    ListaBajada,
    Respuesta,
    RespuestaTienda,
    TipoAviso,
    VarianteAvisada,
)

ALMACEN = catalogo.ALMACEN_CENTRAL
UBICACION_STOCK = catalogo.UBICACION_RECEPCION
SECUENCIA_EAN = 3001
"""Otra numeración que la de las demos 01 y 02: así los EAN ficticios no se repiten entre demos."""

COMPRA = TipoMovimiento.ENTRADA_COMPRA
VENTA = TipoMovimiento.SALIDA_VENTA
DEVOLUCION = TipoMovimiento.DEVOLUCION_CLIENTE
TRASPASO_ENTRADA = TipoMovimiento.TRASPASO_ENTRADA
PREFIJOS = {COMPRA: "ENT", VENTA: "VEN", DEVOLUCION: "DEV", TRASPASO_ENTRADA: "TRE"}

MINIMOS_POR_FAMILIA = {"Cascos": 2, "Chaquetas": 5, "Pantalones": 5, "Guantes": 5}
"""Stock mínimo por familia: es configuración de la herramienta, no del ERP."""

MODELOS = (
    Modelo("CHV", "Chaqueta Demo Ventisca", "BETA", 110.0, ("M", "L", "XL"), ("Negro",)),
    Modelo("CHU", "Chaqueta Demo Urbana", "BETA", 90.0, ("XS", "S", "M", "L", "XL", "XXL"), ("Negro", "Gris", "Azul")),
    Modelo("CHI", "Chaqueta Demo Invierno", "BETA", 120.0, ("M", "L"), ("Negro", "Rojo")),
    Modelo("PTR", "Pantalón Demo Ruta", "GAMMA", 70.0, ("S", "M", "L", "XL"), ("Negro",)),
    Modelo("PTV", "Pantalón Demo Vaquero", "GAMMA", 55.0, ("40", "42", "44"), ("Azul",)),
    Modelo("GTV", "Guantes Demo Verano", "GAMMA", 25.0, ("S", "M", "L", "XL"), ("Negro",)),
    Modelo("CIR", "Casco Demo Integral Rally", "ALFA", 130.0, ("S", "M", "L", "XL"), ("Negro",)),
    Modelo("CJA", "Casco Demo Jet Abierto", "ALFA", 75.0, ("S", "M", "L"), ("Blanco",)),
)
FAMILIA_DE_MODELO = {
    "CHV": "Chaquetas",
    "CHU": "Chaquetas",
    "CHI": "Chaquetas",
    "PTR": "Pantalones",
    "PTV": "Pantalones",
    "GTV": "Guantes",
    "CIR": "Cascos",
    "CJA": "Cascos",
}

# --- Historia hasta el domingo 15 de noviembre

NIVEL_ANTES_DE_LA_SEMANA = {
    "CHI-M-NEG": 0,  # caso 14: se repone el lunes
    "CHI-L-NEG": 4,
    "PTR-S-NEG": 0,  # caso 2
    "PTR-M-NEG": -2,  # caso 2: se vendió sin stock
    "PTR-L-NEG": 6,
    "PTR-XL-NEG": 9,
    "PTV-40-AZU": 10,
    "PTV-42-AZU": 12,
    "PTV-44-AZU": 9,
    "GTV-S-NEG": 5,  # caso 3: igual al mínimo, no avisa
    "GTV-M-NEG": 3,  # caso 3
    "GTV-L-NEG": 8,  # caso 4
    "GTV-XL-NEG": 7,
    "CIR-S-NEG": 0,  # caso 6
    "CIR-M-NEG": 1,  # casos 6 y 7
    "CIR-L-NEG": 2,  # caso 7: igual al mínimo de los cascos, no avisa
    "CIR-XL-NEG": 4,
    "CJA-S-BLA": 0,  # caso 13
    "CJA-M-BLA": 0,  # caso 11
    "CJA-L-BLA": 3,
}
"""Variantes con historia. Las demás (las chaquetas Ventisca y Urbana y la Invierno en rojo) nunca han entrado."""
DIA_DE_LA_COMPRA_INICIAL = {"CHI": 1, "PTR": 2, "PTV": 3, "GTV": 4, "CIR": 7, "CJA": 8}  # de septiembre
FECHAS_DE_VENTA = tuple(
    datetime(2026, mes, dia, 12) for mes, dia in ((9, 19), (10, 3), (10, 17), (10, 31), (11, 7), (11, 14))
)
VENDIDO_MINIMO = 4


def _vendido(posicion: int, nivel: int) -> int:
    """Unidades vendidas en la historia: al menos 4, y lo necesario para dejar el nivel negativo si lo es."""
    return VENDIDO_MINIMO + posicion % 3 + max(0, -nivel)


# --- Semana de evaluación: lunes 16 a viernes 20 de noviembre de 2026


def _semana(dia: int, hora: int, minuto: int = 0) -> datetime:
    return datetime(2026, 11, dia, hora, minuto)


LUNES, MARTES, MIERCOLES, JUEVES, VIERNES = 16, 17, 18, 19, 20
PUESTA_EN_MARCHA = datetime(2026, 11, 16)
"""Desde cuándo avisa la herramienta. Lo de antes solo sirve para saber si una entrada es la primera."""
UNIDADES_DE_LA_URBANA = 2
URBANAS = tuple(
    f"CHU-{talla}-{catalogo.COLORES[color]}" for color in ("Negro", "Gris", "Azul") for talla in ("XS", "S", "M", "L", "XL", "XXL")
)
"""Las 18 variantes de la chaqueta Urbana (caso 5), en el orden de su entrada."""
DOCUMENTOS_DE_LA_SEMANA: tuple[tuple[datetime, TipoMovimiento, tuple[Linea, ...]], ...] = (
    (_semana(LUNES, 8, 30), COMPRA, (("PTR-S-NEG", 5), ("PTR-M-NEG", 6), ("PTR-L-NEG", 4))),  # caso 2
    (_semana(LUNES, 9), COMPRA, (("CHI-M-NEG", 6), ("CHI-L-NEG", 3))),  # base del caso 14
    (_semana(MARTES, 8, 30), COMPRA, (("CHV-M-NEG", 4), ("CHV-L-NEG", 4), ("CHV-XL-NEG", 3))),  # caso 1
    (_semana(MARTES, 10), COMPRA, (("GTV-M-NEG", 6), ("GTV-S-NEG", 4))),  # caso 3
    (_semana(MARTES, 11), DEVOLUCION, (("CJA-M-BLA", 1),)),  # caso 11
    (_semana(MARTES, 12), TRASPASO_ENTRADA, (("CJA-S-BLA", 3),)),  # caso 13: llega de una franquicia
    (_semana(MIERCOLES, 8, 30), COMPRA, tuple((ref, UNIDADES_DE_LA_URBANA) for ref in URBANAS)),  # caso 5
    (_semana(MIERCOLES, 9), COMPRA, (("CHI-M-ROJ", 4),)),  # caso 14: color nuevo de un modelo ya respondido
    (_semana(MIERCOLES, 10), COMPRA, (("PTV-42-AZU", 6),)),  # entrada corriente, sin aviso
    # Tras esta venta, «stock actual menos la entrada» da 4 en el pantalón L, que tenía 6: una regla que no mire
    # los movimientos de después daría un aviso falso
    (_semana(MIERCOLES, 17), VENTA, (("CHV-M-NEG", 1), ("PTR-L-NEG", 2))),
    (_semana(JUEVES, 8, 30), COMPRA, (("CIR-M-NEG", 3), ("CIR-L-NEG", 2))),  # casos 6 y 7
    (_semana(JUEVES, 13), COMPRA, (("CIR-S-NEG", 3),)),  # caso 6: segunda entrada del mismo modelo
    (_semana(JUEVES, 17), VENTA, (("GTV-M-NEG", 2),)),
    (_semana(VIERNES, 9), COMPRA, (("GTV-L-NEG", 6),)),  # casos 4 y 12
)

# --- Lo que la herramienta usa y el ERP no tiene

CALENDARIO = Calendario(
    sabados_abiertos=frozenset({date(2026, 11, 7), date(2026, 12, 5)}),
    festivos=frozenset({date(2026, 12, 8), date(2026, 12, 25)}),
)
"""Horario de D-038: lista cerrada a las 20:00 (a las 18:00 la víspera de un sábado abierto) y bajada a la mañana
siguiente de apertura. Sábados abiertos: el primero de cada mes; los de Navidad se añadirían aquí. La semana de
evaluación no toca ninguno: el viernes y el sábado se prueban con tests propios de la regla."""


def _pide(dia: int, hora: int, minuto: int, *lineas: tuple[str, int]) -> RespuestaTienda:
    return RespuestaTienda(
        respuesta=Respuesta.LO_PIDO,
        fecha=_semana(dia, hora, minuto),
        variantes=tuple(ref for ref, _ in lineas),
        lineas=tuple(LineaPeticion(ref_interna=ref, cantidad=cantidad) for ref, cantidad in lineas),
    )


def _contesta(respuesta: Respuesta, dia: int, hora: int, minuto: int, *refs: str) -> RespuestaTienda:
    return RespuestaTienda(respuesta=respuesta, fecha=_semana(dia, hora, minuto), variantes=refs)


URBANAS_PEDIDAS = ("CHU-S-NEG", "CHU-M-NEG", "CHU-L-NEG", "CHU-M-GRI", "CHU-L-GRI", "CHU-M-AZU")
URBANAS_NO_PEDIDAS = tuple(ref for ref in URBANAS if ref not in URBANAS_PEDIDAS)
RESPUESTAS: tuple[tuple[str, RespuestaTienda], ...] = (
    ("PTR", _contesta(Respuesta.YA_LO_TENGO, LUNES, 10, 30, "PTR-S-NEG", "PTR-M-NEG")),  # caso 8
    ("CHI", _pide(LUNES, 11, 0, ("CHI-M-NEG", 2), ("CHI-L-NEG", 2))),
    ("CHV", _pide(MARTES, 9, 10, ("CHV-M-NEG", 2), ("CHV-L-NEG", 2), ("CHV-XL-NEG", 1))),  # caso 9
    ("GTV", _pide(MARTES, 11, 10, ("GTV-M-NEG", 3))),  # caso 10: pasa a la tarde
    ("CJA", _pide(MARTES, 20, 30, ("CJA-S-BLA", 1))),  # caso 10: después del cierre, va a la lista del miércoles
    ("CHI", _contesta(Respuesta.NO_LO_QUIERO, MIERCOLES, 9, 20, "CHI-M-ROJ")),  # caso 14
    ("CHU", _pide(MIERCOLES, 12, 0, *((ref, 1) for ref in URBANAS_PEDIDAS))),
    ("CHU", _contesta(Respuesta.NO_LO_QUIERO, MIERCOLES, 12, 5, *URBANAS_NO_PEDIDAS)),
    ("CIR", _pide(JUEVES, 20, 0, ("CIR-M-NEG", 1), ("CIR-S-NEG", 1))),  # justo a la hora de cierre: entra en la del jueves
)


@dataclass(frozen=True)
class CasoLlegada:
    """Caso de evaluación: qué pasa y qué tiene que hacer la herramienta."""

    numero: int
    titulo: str
    referencias: tuple[str, ...]
    que_pasa: str
    esperado: str


CASOS = (
    CasoLlegada(1, "Artículo nuevo", ("CHV",), "La chaqueta Ventisca entra por primera vez el martes a las 8:30.", "Aviso «nuevo» con sus 3 variantes."),
    CasoLlegada(2, "Reposición desde 0", ("PTR-S-NEG", "PTR-M-NEG"), "El pantalón Ruta repone la S (estaba a 0) y la M (a −2); la L tenía 6.", "Aviso de reposición con la S y la M; la L, no."),
    CasoLlegada(3, "Reposición desde 3", ("GTV-M-NEG",), "Los guantes Verano reponen la M, que tenía 3; la S tenía 5.", "Aviso de reposición de la M; la S, con 5 (igual al mínimo), no."),
    CasoLlegada(4, "Variante con 8", ("GTV-L-NEG",), "El viernes entran 6 guantes L, que ya tenían 8.", "Sin aviso."),
    CasoLlegada(5, "Modelo de 6 tallas y 3 colores", ("CHU",), "La chaqueta Urbana entra por primera vez con sus 18 variantes.", "Un solo aviso «nuevo» con las 18 variantes."),
    CasoLlegada(6, "Dos entradas del mismo modelo el mismo día", ("CIR",), "El casco Rally recibe la M a las 8:30 y la S a las 13:00.", "Un solo aviso, creado a las 8:30 y actualizado a las 13:00."),
    CasoLlegada(7, "Familia con otro mínimo", ("CIR-M-NEG", "CIR-L-NEG"), "Cascos con mínimo 2: la M tenía 1 y la L tenía 2.", "Avisa la M; la L, no (con el mínimo de 5 habría avisado)."),
    CasoLlegada(8, "«Ya lo tengo»", ("PTR",), "La tienda responde «ya lo tengo» al pantalón Ruta.", "El número baja y no va a la lista de bajada."),
    CasoLlegada(9, "«Lo pido» con cantidades", ("CHV",), "La tienda pide la Ventisca el martes a las 9:10.", "Entra en la lista de chaquetas del martes, que se baja el miércoles por la mañana."),
    CasoLlegada(10, "Petición después del cierre de la lista", ("CJA-S-BLA", "CIR"), "Casco Jet pedido el martes a las 20:30; casco Rally, el jueves a las 20:00 justas.", "El Jet va a la lista del miércoles; el Rally entra en la del jueves (el cierre es «hasta las 20:00»)."),
    CasoLlegada(11, "Devolución de cliente", ("CJA-M-BLA",), "Un cliente devuelve un casco Jet M que estaba a 0.", "Sin aviso: una devolución necesita revisión (D-034)."),
    CasoLlegada(12, "Día sin avisos", (), "El viernes solo entra la variante con 8 y todo lo anterior está respondido.", "Número a 0 y ningún aviso nuevo."),
    CasoLlegada(13, "Traspaso de franquicia", ("CJA-S-BLA",), "Llegan de una franquicia 3 cascos Jet S que estaban a 0.", "Aviso de reposición (D-034)."),
    CasoLlegada(14, "Reapertura de un aviso respondido", ("CHI-M-ROJ",), "La chaqueta Invierno, ya respondida el lunes, recibe el miércoles su primer rojo.", "El aviso se reabre solo con el rojo, como variante nueva."),
)


# --- Catálogo y documentos


def proveedores() -> tuple[Proveedor, ...]:
    return catalogo.PROVEEDORES


def ubicaciones() -> tuple[Ubicacion, ...]:
    return (Ubicacion(codigo=UBICACION_STOCK, almacen=ALMACEN),)


def calendario() -> Calendario:
    return CALENDARIO


def casos() -> tuple[CasoLlegada, ...]:
    return CASOS


def respuestas() -> tuple[tuple[str, RespuestaTienda], ...]:
    """Modelo y respuesta, en el orden en que la tienda contestó."""
    return RESPUESTAS


@cache
def articulos() -> tuple[Articulo, ...]:
    variantes = ((m, talla, color) for m in MODELOS for color in m.colores for talla in m.tallas)
    return tuple(
        Articulo(
            ref_interna=f"{m.prefijo}-{talla}-{catalogo.COLORES[color]}",
            ref_proveedor=f"{m.proveedor}-{secuencia:04d}",
            descripcion=m.descripcion,
            talla=talla,
            color=color,
            ean=catalogo.calcular_ean(secuencia),
            proveedor=m.proveedor,
            modelo=m.prefijo,
            familia=FAMILIA_DE_MODELO[m.prefijo],
        )
        for secuencia, (m, talla, color) in enumerate(variantes, start=SECUENCIA_EAN)
    )


def _compras_iniciales() -> Iterator[tuple[datetime, TipoMovimiento, tuple[Linea, ...]]]:
    for prefijo, dia in DIA_DE_LA_COMPRA_INICIAL.items():
        refs = [ref for ref in NIVEL_ANTES_DE_LA_SEMANA if ref.startswith(f"{prefijo}-")]
        # Compra = nivel + vendido: con un nivel negativo se vende más de lo que se compró
        lineas = tuple(
            (ref, NIVEL_ANTES_DE_LA_SEMANA[ref] + _vendido(posicion, NIVEL_ANTES_DE_LA_SEMANA[ref]))
            for posicion, ref in enumerate(refs)
        )
        yield datetime(2026, 9, dia, 10), COMPRA, lineas


def _ventas_de_la_historia() -> Iterator[tuple[datetime, TipoMovimiento, tuple[Linea, ...]]]:
    """Reparte lo vendido de cada variante entre las fechas de venta; las primeras se llevan lo que sobra."""
    por_fecha: dict[datetime, list[Linea]] = defaultdict(list)
    for posicion_en_modelo, ref in _posiciones():
        base, resto = divmod(_vendido(posicion_en_modelo, NIVEL_ANTES_DE_LA_SEMANA[ref]), len(FECHAS_DE_VENTA))
        for numero, fecha in enumerate(FECHAS_DE_VENTA):
            if cantidad := base + (1 if numero < resto else 0):
                por_fecha[fecha].append((ref, cantidad))
    for fecha in sorted(por_fecha):
        yield fecha, VENTA, tuple(por_fecha[fecha])


def _posiciones() -> Iterator[tuple[int, str]]:
    """Posición de cada variante con historia dentro de su modelo, la misma que usa la compra inicial."""
    for prefijo in DIA_DE_LA_COMPRA_INICIAL:
        refs = [ref for ref in NIVEL_ANTES_DE_LA_SEMANA if ref.startswith(f"{prefijo}-")]
        yield from enumerate(refs)


@cache
def documentos() -> tuple[Documento, ...]:
    """Todos los albaranes, numerados por tipo en orden de fecha."""
    todos = sorted((*_compras_iniciales(), *_ventas_de_la_historia(), *DOCUMENTOS_DE_LA_SEMANA), key=lambda d: d[0])
    contador: Counter[str] = Counter()
    resultado = []
    for fecha, tipo, lineas in todos:
        contador[PREFIJOS[tipo]] += 1
        resultado.append(Documento(numero=f"{PREFIJOS[tipo]}/{contador[PREFIJOS[tipo]]:05d}", fecha=fecha, tipo=tipo, lineas=lineas))
    return tuple(resultado)


def _signo(tipo: TipoMovimiento) -> int:
    return -1 if tipo in TIPOS_QUE_RESTAN else 1


@cache
def movimientos() -> tuple[MovimientoStock, ...]:
    """Todo el historial del almacén, desde la primera compra: no hay stock anterior."""
    return tuple(
        MovimientoStock(
            fecha=d.fecha,
            ref_interna=ref,
            almacen=ALMACEN,
            tipo=d.tipo,
            cantidad=_signo(d.tipo) * cantidad,
            documento=d.numero,
        )
        for d in documentos()
        for ref, cantidad in d.lineas
    )


def stock_en(fecha: datetime) -> dict[str, float]:
    """Stock del ERP de cada artículo en un momento: la suma de lo hecho hasta entonces."""
    stock = {a.ref_interna: 0.0 for a in articulos()}
    for movimiento in movimientos():
        if movimiento.fecha <= fecha:
            stock[movimiento.ref_interna] += movimiento.cantidad
    return stock


def stock_actual() -> tuple[StockUbicacion, ...]:
    return tuple(
        StockUbicacion(ref_interna=ref, ubicacion=UBICACION_STOCK, cantidad=cantidad)
        for ref, cantidad in stock_en(datetime.max).items()
    )


# --- Lo esperado, escrito a mano: es el examen de la Fase 2


def _variante(
    ref: str, tipo: TipoAviso, llegada: datetime, stock_antes: float, unidades: float, *documentos: str
) -> VarianteAvisada:
    articulo = next(a for a in articulos() if a.ref_interna == ref)
    return VarianteAvisada(
        ref_interna=ref,
        talla=articulo.talla,
        color=articulo.color,
        tipo=tipo,
        stock_antes=stock_antes,
        unidades_recibidas=unidades,
        documentos=documentos,
        llegada=llegada,
    )


def _aviso(modelo: str, creado: datetime, actualizado: datetime, *variantes: VarianteAvisada) -> Aviso:
    descripcion = next(m.descripcion for m in MODELOS if m.prefijo == modelo)
    return Aviso(
        modelo=modelo,
        descripcion=descripcion,
        familia=FAMILIA_DE_MODELO[modelo],
        variantes=variantes,
        creado=creado,
        actualizado=actualizado,
        respuestas=tuple(r for m, r in RESPUESTAS if m == modelo),
    )


NUEVO, VARIANTE_NUEVA, REPOSICION = TipoAviso.NUEVO, TipoAviso.VARIANTE_NUEVA, TipoAviso.REPOSICION


@cache
def avisos_esperados() -> tuple[Aviso, ...]:
    """Cómo tienen que quedar los avisos al final de la semana, con sus respuestas."""
    return (
        _aviso(
            "PTR",
            _semana(LUNES, 8, 30),
            _semana(LUNES, 8, 30),
            _variante("PTR-S-NEG", REPOSICION, _semana(LUNES, 8, 30), 0, 5, "ENT/00007"),
            _variante("PTR-M-NEG", REPOSICION, _semana(LUNES, 8, 30), -2, 6, "ENT/00007"),
        ),
        _aviso(
            "CHI",
            _semana(LUNES, 9),
            _semana(MIERCOLES, 9),
            _variante("CHI-M-NEG", REPOSICION, _semana(LUNES, 9), 0, 6, "ENT/00008"),
            _variante("CHI-L-NEG", REPOSICION, _semana(LUNES, 9), 4, 3, "ENT/00008"),
            _variante("CHI-M-ROJ", VARIANTE_NUEVA, _semana(MIERCOLES, 9), 0, 4, "ENT/00012"),
        ),
        _aviso(
            "CHV",
            _semana(MARTES, 8, 30),
            _semana(MARTES, 8, 30),
            _variante("CHV-M-NEG", NUEVO, _semana(MARTES, 8, 30), 0, 4, "ENT/00009"),
            _variante("CHV-L-NEG", NUEVO, _semana(MARTES, 8, 30), 0, 4, "ENT/00009"),
            _variante("CHV-XL-NEG", NUEVO, _semana(MARTES, 8, 30), 0, 3, "ENT/00009"),
        ),
        _aviso(
            "GTV",
            _semana(MARTES, 10),
            _semana(MARTES, 10),
            _variante("GTV-M-NEG", REPOSICION, _semana(MARTES, 10), 3, 6, "ENT/00010"),
        ),
        _aviso(
            "CJA",
            _semana(MARTES, 12),
            _semana(MARTES, 12),
            _variante("CJA-S-BLA", REPOSICION, _semana(MARTES, 12), 0, 3, "TRE/00001"),
        ),
        _aviso(
            "CHU",
            _semana(MIERCOLES, 8, 30),
            _semana(MIERCOLES, 8, 30),
            *(_variante(ref, NUEVO, _semana(MIERCOLES, 8, 30), 0, UNIDADES_DE_LA_URBANA, "ENT/00011") for ref in URBANAS),
        ),
        _aviso(
            "CIR",
            _semana(JUEVES, 8, 30),
            _semana(JUEVES, 13),
            _variante("CIR-M-NEG", REPOSICION, _semana(JUEVES, 8, 30), 1, 3, "ENT/00014"),
            _variante("CIR-S-NEG", REPOSICION, _semana(JUEVES, 13), 0, 3, "ENT/00015"),
        ),
    )


def _lista(dia: int, familia: str, *lineas: tuple[str, int]) -> ListaBajada:
    por_ref = {a.ref_interna: a for a in articulos()}
    return ListaBajada(
        dia=date(2026, 11, dia),
        familia=familia,
        lineas=tuple(
            LineaBajada(
                modelo=por_ref[ref].modelo,
                ref_interna=ref,
                talla=por_ref[ref].talla,
                color=por_ref[ref].color,
                cantidad=cantidad,
            )
            for ref, cantidad in lineas
        ),
    )


@cache
def bajadas_esperadas() -> tuple[ListaBajada, ...]:
    """Las listas de la semana, por día de cierre y familia, en orden de día y familia (D-038).

    Dentro de cada lista: modelo por descripción, color y talla en su orden natural. Solo aparecen las listas con
    alguna petición desde la PDA; el resto de la lista de la tienda lo hace su algoritmo.
    """
    return (
        _lista(LUNES, "Chaquetas", ("CHI-M-NEG", 2), ("CHI-L-NEG", 2)),
        _lista(MARTES, "Chaquetas", ("CHV-M-NEG", 2), ("CHV-L-NEG", 2), ("CHV-XL-NEG", 1)),
        _lista(MARTES, "Guantes", ("GTV-M-NEG", 3)),
        _lista(MIERCOLES, "Cascos", ("CJA-S-BLA", 1)),
        _lista(
            MIERCOLES,
            "Chaquetas",
            ("CHU-M-AZU", 1),
            ("CHU-M-GRI", 1),
            ("CHU-L-GRI", 1),
            ("CHU-S-NEG", 1),
            ("CHU-M-NEG", 1),
            ("CHU-L-NEG", 1),
        ),
        _lista(JUEVES, "Cascos", ("CIR-S-NEG", 1), ("CIR-M-NEG", 1)),
    )


def contador_esperado() -> dict[datetime, int]:
    """Modelos pendientes de revisar en la pantalla de inicio, en algunos momentos de la semana."""
    return {
        _semana(LUNES, 9, 5): 2,  # pantalón Ruta y chaqueta Invierno
        _semana(LUNES, 11, 5): 0,
        _semana(MARTES, 12, 5): 1,  # casco Jet: la Ventisca y los guantes ya están respondidos
        _semana(MIERCOLES, 9, 5): 2,  # chaqueta Urbana y la Invierno reabierta (caso 14)
        _semana(JUEVES, 13, 5): 1,  # casco Rally: actualizado, no duplicado (caso 6)
        _semana(VIERNES, 12, 0): 0,  # caso 12
    }
