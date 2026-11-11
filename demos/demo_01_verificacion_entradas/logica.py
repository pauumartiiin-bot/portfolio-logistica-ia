"""Capa: lógica. Reglas deterministas de la verificación en cadena; sin IA y sin saber de qué ERP vienen los datos.

Cuatro comparaciones por variante (artículo, talla y color):
    pedido ↔ albarán, albarán ↔ entrada, pedido ↔ entrada y entrada ↔ stock.
Las gravedades son las que validó Pau (ver docs/DECISIONES.md). La explicación y la pregunta al proveedor
quedan vacías: las redacta la IA en la Fase 3.

Una cantidad desconocida (dudosa en el albarán) se guarda como None: la línea sigue contando para emparejar
variantes, pero su cantidad nunca se compara ni se rellena.
"""

from collections import defaultdict
from collections.abc import Iterable
from enum import StrEnum

from comun.modelo import (
    Albaran,
    Articulo,
    Comparacion,
    Discrepancia,
    Entrada,
    EstadoEntrada,
    Gravedad,
    LineaAlbaran,
    ModeloInmutable,
    OrigenPosible,
    PedidoCompra,
    StockUbicacion,
    Ubicacion,
)

Cantidades = dict[str, float | None]


class Tipo(StrEnum):
    CANTIDAD_MENOR = "cantidad_menor"
    CANTIDAD_MAYOR = "cantidad_mayor"
    COLOR_DISTINTO = "color_distinto"
    TALLA_DISTINTA = "talla_distinta"
    VARIANTE_DISTINTA = "variante_distinta"
    LINEA_FALTANTE = "linea_faltante"
    LINEA_SOBRANTE = "linea_sobrante"
    ALBARAN_SIN_PEDIDO = "albaran_sin_pedido"
    ENTRADA_SIN_PEDIDO = "entrada_sin_pedido"
    PEDIDO_NO_COINCIDE = "pedido_no_coincide"
    PEDIDO_NO_ENCONTRADO = "pedido_no_encontrado"
    DATO_DUDOSO = "dato_dudoso"
    SIN_EMPAREJAR = "sin_emparejar"
    EMPAREJADO_POR_IA = "emparejado_por_ia"
    UBICACION_EQUIVOCADA = "ubicacion_equivocada"
    STOCK_PREVIO_NEGATIVO = "stock_previo_negativo"
    STOCK_REAL_DISTINTO = "stock_real_distinto"


G, A, I = Gravedad.GRAVE, Gravedad.AVISO, Gravedad.INFORMATIVA
MATERIAL, DOCUMENTO = OrigenPosible.MATERIAL, OrigenPosible.DOCUMENTO
REGISTRO, STOCK_PREVIO = OrigenPosible.REGISTRO, OrigenPosible.STOCK_PREVIO
VARIANTES = (Tipo.COLOR_DISTINTO, Tipo.TALLA_DISTINTA, Tipo.VARIANTE_DISTINTA)
PA, AE = Comparacion.PEDIDO_ALBARAN, Comparacion.ALBARAN_ENTRADA
PE, ES = Comparacion.PEDIDO_ENTRADA, Comparacion.ENTRADA_STOCK

# (comparación, tipo) -> (gravedad, orígenes posibles)
REGLAS: dict[tuple[Comparacion, Tipo], tuple[Gravedad, tuple[OrigenPosible, ...]]] = {
    **{(PA, t): (G, (MATERIAL, DOCUMENTO)) for t in (*VARIANTES, Tipo.LINEA_SOBRANTE)},
    (PA, Tipo.ALBARAN_SIN_PEDIDO): (G, (DOCUMENTO,)),
    (PA, Tipo.PEDIDO_NO_COINCIDE): (A, (DOCUMENTO,)),
    (PA, Tipo.CANTIDAD_MAYOR): (A, (MATERIAL, DOCUMENTO)),
    (PA, Tipo.LINEA_FALTANTE): (A, (MATERIAL, DOCUMENTO)),
    (PA, Tipo.DATO_DUDOSO): (A, (DOCUMENTO,)),
    (PA, Tipo.SIN_EMPAREJAR): (A, (DOCUMENTO,)),
    (PA, Tipo.EMPAREJADO_POR_IA): (A, (DOCUMENTO,)),
    (PA, Tipo.CANTIDAD_MENOR): (A, (MATERIAL,)),
    **{
        (AE, t): (G, (REGISTRO, MATERIAL))
        for t in (*VARIANTES, Tipo.CANTIDAD_MENOR, Tipo.CANTIDAD_MAYOR, Tipo.LINEA_FALTANTE, Tipo.LINEA_SOBRANTE)
    },
    **{(PE, t): (G, (REGISTRO, MATERIAL)) for t in (*VARIANTES, Tipo.LINEA_SOBRANTE)},
    (PE, Tipo.ENTRADA_SIN_PEDIDO): (G, (REGISTRO,)),
    (PE, Tipo.PEDIDO_NO_ENCONTRADO): (A, (DOCUMENTO, REGISTRO)),
    (PE, Tipo.PEDIDO_NO_COINCIDE): (A, (DOCUMENTO, REGISTRO)),
    (PE, Tipo.CANTIDAD_MAYOR): (A, (REGISTRO, MATERIAL)),
    (PE, Tipo.CANTIDAD_MENOR): (I, (MATERIAL,)),
    (PE, Tipo.LINEA_FALTANTE): (I, (MATERIAL,)),
    (ES, Tipo.UBICACION_EQUIVOCADA): (G, (REGISTRO,)),
    (ES, Tipo.STOCK_PREVIO_NEGATIVO): (G, (STOCK_PREVIO,)),
    (ES, Tipo.STOCK_REAL_DISTINTO): (G, (REGISTRO, STOCK_PREVIO)),
}


class PrevisionStock(ModeloInmutable):
    """Stock de la variante en el almacén de la entrada, sumando todas sus ubicaciones."""

    ref_interna: str
    almacen: str
    antes: float
    entrada: float
    despues: float


class ResultadoCadena(ModeloInmutable):
    discrepancias: tuple[Discrepancia, ...]
    prevision: tuple[PrevisionStock, ...]


def _discrepancia(
    comparacion: Comparacion, tipo: Tipo, linea: str, esperado: str | None = None, recibido: str | None = None
) -> Discrepancia:
    gravedad, origenes = REGLAS[(comparacion, tipo)]
    return Discrepancia(
        comparacion=comparacion,
        tipo=tipo,
        linea=linea,
        esperado=esperado,
        recibido=recibido,
        gravedad=gravedad,
        origen_posible=origenes,
    )


def _texto(ref: str, cantidad: float | None) -> str:
    return f"{ref} × {'?' if cantidad is None else f'{cantidad:g}'}"


def _sumar(pares: Iterable[tuple[str, float | None]]) -> Cantidades:
    """Suma por clave; si alguna cantidad de la clave es desconocida, el total también lo es."""
    totales: dict = defaultdict(float)
    for clave, cantidad in pares:
        totales[clave] = None if cantidad is None or totales[clave] is None else totales[clave] + cantidad
    return dict(totales)


def _tipo_de_variante(esperado: Articulo, recibido: Articulo) -> Tipo:
    if esperado.talla == recibido.talla:
        return Tipo.COLOR_DISTINTO
    if esperado.color == recibido.color:
        return Tipo.TALLA_DISTINTA
    return Tipo.VARIANTE_DISTINTA


def _comparar_cantidades(comparacion: Comparacion, esperadas: Cantidades, recibidas: Cantidades) -> list[Discrepancia]:
    resultado = []
    for ref in esperadas.keys() & recibidas.keys():
        esperado, recibido = esperadas[ref], recibidas[ref]
        if esperado is None or recibido is None or recibido == esperado:
            continue
        tipo = Tipo.CANTIDAD_MENOR if recibido < esperado else Tipo.CANTIDAD_MAYOR
        resultado.append(_discrepancia(comparacion, tipo, ref, _texto(ref, esperado), _texto(ref, recibido)))
    return resultado


def comparar_lineas(
    comparacion: Comparacion, esperadas: Cantidades, recibidas: Cantidades, articulos: dict[str, Articulo]
) -> list[Discrepancia]:
    """Compara por variante; una línea que falta y otra que sobra del mismo modelo es un cambio de variante."""
    resultado = _comparar_cantidades(comparacion, esperadas, recibidas)
    sobrantes = [ref for ref in recibidas if ref not in esperadas]
    for ref in (r for r in esperadas if r not in recibidas):
        modelo = articulos[ref].modelo
        pareja = next((s for s in sobrantes if modelo and articulos[s].modelo == modelo), None)
        if pareja is None:
            resultado.append(_discrepancia(comparacion, Tipo.LINEA_FALTANTE, ref, _texto(ref, esperadas[ref])))
            continue
        sobrantes.remove(pareja)
        tipo = _tipo_de_variante(articulos[ref], articulos[pareja])
        resultado.append(
            _discrepancia(comparacion, tipo, ref, _texto(ref, esperadas[ref]), _texto(pareja, recibidas[pareja]))
        )
    resultado.extend(
        _discrepancia(comparacion, Tipo.LINEA_SOBRANTE, ref, recibido=_texto(ref, recibidas[ref])) for ref in sobrantes
    )
    return resultado


def posiciones_sin_identificar(albaran: Albaran, articulos: tuple[Articulo, ...]) -> list[int]:
    """Líneas (desde 1) que la regla de referencia o EAN exactos no reconoce: las únicas que se pasan a la IA."""
    por_ref = {a.ref_proveedor: a for a in articulos if a.ref_proveedor}
    por_ean = {a.ean: a for a in articulos if a.ean}
    return [p for p, linea in enumerate(albaran.lineas, start=1) if _identificar(linea, por_ref, por_ean) is None]


def _identificar(linea: LineaAlbaran, por_ref: dict[str, Articulo], por_ean: dict[str, Articulo]) -> Articulo | None:
    """Referencia del proveedor o EAN exactos. Si apuntan a artículos distintos, no se elige ninguno."""
    candidatos = {a.ref_interna: a for a in (por_ref.get(linea.ref_proveedor), por_ean.get(linea.ean)) if a}
    return next(iter(candidatos.values())) if len(candidatos) == 1 else None


def leer_albaran(
    albaran: Albaran, articulos: tuple[Articulo, ...], emparejados_por_ia: dict[int, tuple[str, float]] | None = None
) -> tuple[Cantidades, list[Discrepancia]]:
    """Empareja las líneas del albarán con nuestros artículos por referencia o EAN exactos.

    `emparejados_por_ia` trae, por posición de línea, la variante y la confianza que propuso la IA para las líneas
    que esta regla no reconoce. Se usan, pero cada una genera un aviso para que la revise una persona.
    """
    por_ref = {a.ref_proveedor: a for a in articulos if a.ref_proveedor}
    por_ean = {a.ean: a for a in articulos if a.ean}
    por_ref_interna = {a.ref_interna: a for a in articulos}
    propuestas = emparejados_por_ia or {}
    avisos = [_discrepancia(PA, Tipo.DATO_DUDOSO, "") for _ in albaran.campos_dudosos[:1]]
    pares = []
    for posicion, linea in enumerate(albaran.lineas, start=1):
        articulo = _identificar(linea, por_ref, por_ean)
        if articulo is None and propuestas.get(posicion, ("", 0))[0] in por_ref_interna:
            ref, confianza = propuestas[posicion]
            articulo = por_ref_interna[ref]
            recibido = f"{ref} (confianza {confianza * 100:.0f} %)"
            avisos.append(_discrepancia(PA, Tipo.EMPAREJADO_POR_IA, f"albaran:{posicion}", recibido=recibido))
        if articulo is None:
            avisos.append(_discrepancia(PA, Tipo.SIN_EMPAREJAR, f"albaran:{posicion}"))
            continue
        if linea.campos_dudosos or linea.cantidad is None:
            dudosos = ", ".join(linea.campos_dudosos or ("cantidad",))
            avisos.append(_discrepancia(PA, Tipo.DATO_DUDOSO, articulo.ref_interna, recibido=f"ilegible o ambiguo en el albarán: {dudosos}"))
        cantidad_fiable = linea.cantidad is not None and "cantidad" not in linea.campos_dudosos
        pares.append((articulo.ref_interna, linea.cantidad if cantidad_fiable else None))
    return _sumar(pares), avisos


def _entrada_y_stock(
    entrada: Entrada,
    pedido: PedidoCompra | None,
    almacenes: dict[str, str],
    stock_antes: tuple[StockUbicacion, ...],
    stock_real: tuple[StockUbicacion, ...] | None,
) -> tuple[list[Discrepancia], tuple[PrevisionStock, ...]]:
    def almacen(ubicacion: str) -> str:
        return almacenes.get(ubicacion, ubicacion)

    avisos = [
        _discrepancia(ES, Tipo.UBICACION_EQUIVOCADA, ref, pedido.almacen, ubicacion)
        for ref, ubicacion in dict.fromkeys((l.ref_interna, l.ubicacion) for l in entrada.lineas)
        if pedido and almacen(ubicacion) != pedido.almacen
    ]
    antes = _sumar(((s.ref_interna, almacen(s.ubicacion)), s.cantidad) for s in stock_antes)
    real = _sumar(((s.ref_interna, almacen(s.ubicacion)), s.cantidad) for s in stock_real or ())
    entra = _sumar(((l.ref_interna, almacen(l.ubicacion)), l.cantidad) for l in entrada.lineas)
    prevision = tuple(
        PrevisionStock(ref_interna=r, almacen=a, antes=antes.get((r, a), 0), entrada=c, despues=antes.get((r, a), 0) + c)
        for (r, a), c in entra.items()
    )
    contabilizada = entrada.estado == EstadoEntrada.CONTABILIZADA and stock_real is not None
    for p in prevision:
        if p.antes < 0:
            avisos.append(_discrepancia(ES, Tipo.STOCK_PREVIO_NEGATIVO, p.ref_interna, recibido=f"{p.antes:g}"))
        stock_actual = real.get((p.ref_interna, p.almacen), 0)
        if contabilizada and stock_actual != p.despues:
            avisos.append(
                _discrepancia(ES, Tipo.STOCK_REAL_DISTINTO, p.ref_interna, f"{p.despues:g}", f"{stock_actual:g}")
            )
    return avisos, prevision


def _albaran_contra_pedido(albaran: Albaran, pedido: PedidoCompra | None, en_albaran: Cantidades, pedidas: Cantidades, por_ref: dict) -> list[Discrepancia]:
    if pedido is None:
        return [_discrepancia(PA, Tipo.ALBARAN_SIN_PEDIDO, "")]
    avisos = []
    if albaran.pedido_base and albaran.pedido_base != pedido.numero:
        avisos.append(_discrepancia(PA, Tipo.PEDIDO_NO_COINCIDE, albaran.pedido_base, pedido.numero, albaran.pedido_base))
    return avisos + comparar_lineas(PA, pedidas, en_albaran, por_ref)


def _entrada_contra_pedido(entrada: Entrada, pedido: PedidoCompra | None, en_entrada: Cantidades, pedidas: Cantidades, por_ref: dict) -> list[Discrepancia]:
    if entrada.pedido_base is None:
        return [_discrepancia(PE, Tipo.ENTRADA_SIN_PEDIDO, "")]
    # Sin el pedido de la entrada no se puede comparar: se avisa en vez de callar
    if pedido is None:
        return [_discrepancia(PE, Tipo.PEDIDO_NO_ENCONTRADO, entrada.pedido_base)]
    if pedido.numero != entrada.pedido_base:
        return [_discrepancia(PE, Tipo.PEDIDO_NO_COINCIDE, entrada.pedido_base, pedido.numero, entrada.pedido_base)]
    return comparar_lineas(PE, pedidas, en_entrada, por_ref)


def verificar_cadena(
    articulos: tuple[Articulo, ...],
    ubicaciones: tuple[Ubicacion, ...],
    pedido: PedidoCompra | None,
    albaran: Albaran | None,
    entrada: Entrada | None,
    stock_antes: tuple[StockUbicacion, ...],
    stock_real: tuple[StockUbicacion, ...] | None = None,
    emparejados_por_ia: dict[int, tuple[str, float]] | None = None,
) -> ResultadoCadena:
    """Aplica las comparaciones que permiten los documentos disponibles.

    `stock_antes` es el stock previo a la entrada; `stock_real`, el actual, solo para el control posterior.
    `emparejados_por_ia`: propuestas de la IA para líneas del albarán sin referencia conocida (ver `leer_albaran`).
    """
    por_ref = {a.ref_interna: a for a in articulos}
    pedidas = _sumar((l.ref_interna, l.cantidad) for l in pedido.lineas) if pedido else {}
    discrepancias: list[Discrepancia] = []
    prevision: tuple[PrevisionStock, ...] = ()
    en_albaran: Cantidades = {}
    if albaran:
        en_albaran, avisos = leer_albaran(albaran, articulos, emparejados_por_ia)
        discrepancias.extend(avisos)
        discrepancias.extend(_albaran_contra_pedido(albaran, pedido, en_albaran, pedidas, por_ref))
    if entrada:
        en_entrada = _sumar((l.ref_interna, l.cantidad) for l in entrada.lineas)
        if albaran:
            discrepancias.extend(comparar_lineas(AE, en_albaran, en_entrada, por_ref))
        discrepancias.extend(_entrada_contra_pedido(entrada, pedido, en_entrada, pedidas, por_ref))
        pedido_de_la_entrada = pedido if pedido and pedido.numero == entrada.pedido_base else None
        almacenes = {u.codigo: u.almacen for u in ubicaciones}
        avisos_stock, prevision = _entrada_y_stock(entrada, pedido_de_la_entrada, almacenes, stock_antes, stock_real)
        discrepancias.extend(avisos_stock)
    return ResultadoCadena(discrepancias=tuple(discrepancias), prevision=prevision)
