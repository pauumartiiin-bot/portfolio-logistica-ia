"""Capa: lógica. Conciliación de una hoja de negativos antes y después del recuento, sin IA.

Momento 1, antes de contar: solo hay papeles. El negativo del ERP se compara con lo pendiente de registrar.
Momento 2, después de contar: la diferencia entre lo contado y el ERP se intenta explicar por este orden:
1. Documentos pendientes de registrar: pedidos por entrar, traspasos en tránsito...
2. Una variante cruzada: otra talla o color del mismo modelo con esas mismas unidades de más en el ERP,
   solo cuando no hay duda de a quién pertenecen (ver `cruces.py`).
3. Material en la zona de devoluciones: una devolución de cliente que no se registró.
Lo que queda es «sin explicar». Si dos combinaciones de documentos explican lo mismo, se enseñan las dos:
la herramienta no elige, decide la persona. Las cifras y los documentos citados salen siempre de los datos.
"""

import itertools
import math
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum

from comun.modelo import (
    Articulo,
    DatosErp,
    EstadoMovimiento,
    Gravedad,
    HojaNegativos,
    LineaHojaNegativos,
    LineaRecuento,
    ModeloInmutable,
    MovimientoStock,
    Recuento,
    TipoMovimiento,
)
from demos.demo_02_conciliacion_negativos.cruces import Duda, Reparto, repartir
from demos.demo_02_conciliacion_negativos.historial import (
    TOLERANCIA,
    Historial,
    RecuentoDeReferencia,
    construir_historial,
    en_orden,
)

ZONA_DEVOLUCIONES = "devoluciones"
MAXIMO_PENDIENTES_COMBINABLES = 12
"""Se prueban todas las combinaciones: con 12 documentos son 4.095, y más no suele haber por artículo."""
MAXIMO_OPCIONES = 5


class Prevision(StrEnum):
    """Lo que se puede decir antes de contar."""

    EXPLICADO = "explicado"
    PARCIAL = "parcial"
    POR_CONTAR = "por_contar"
    """Lo pendiente supera el negativo: depende de lo que haya en el almacén."""
    SIN_DOCUMENTOS = "sin_documentos"
    YA_RESUELTO = "ya_resuelto"
    CODIGO_DESCONOCIDO = "codigo_desconocido"


class Veredicto(StrEnum):
    """Lo que se dice después de contar."""

    EXPLICADO = "explicado"
    PARCIAL = "parcial"
    PATRON_CONOCIDO = "patron_conocido"
    SIN_EXPLICAR = "sin_explicar"
    YA_RESUELTO = "ya_resuelto"
    RECUENTO_DUDOSO = "recuento_dudoso"
    SIN_CONTAR = "sin_contar"
    CODIGO_DESCONOCIDO = "codigo_desconocido"


class OrigenExplicacion(StrEnum):
    DOCUMENTO_PENDIENTE = "documento_pendiente"
    VARIANTE_CRUZADA = "variante_cruzada"
    DEVOLUCION_SIN_REGISTRAR = "devolucion_sin_registrar"


class Accion(StrEnum):
    """Lo que propone la herramienta. Nunca lo hace ella: lo decide y lo hace la persona en el ERP."""

    DAR_ENTRADA = "dar_entrada"
    RECIBIR_TRASPASO = "recibir_traspaso"
    REGISTRAR_DEVOLUCION = "registrar_devolucion"
    REGISTRAR_SALIDA = "registrar_salida"
    REVISAR_VARIANTE = "revisar_variante"
    INVESTIGAR = "investigar"
    REPETIR_RECUENTO = "repetir_recuento"
    REVISAR_CODIGO = "revisar_codigo"
    CONTAR = "contar"
    NINGUNA = "ninguna"


ACCION_POR_TIPO = {
    TipoMovimiento.ENTRADA_COMPRA: Accion.DAR_ENTRADA,
    TipoMovimiento.TRASPASO_ENTRADA: Accion.RECIBIR_TRASPASO,
    TipoMovimiento.DEVOLUCION_CLIENTE: Accion.REGISTRAR_DEVOLUCION,
    TipoMovimiento.SALIDA_VENTA: Accion.REGISTRAR_SALIDA,
    TipoMovimiento.TRASPASO_SALIDA: Accion.REGISTRAR_SALIDA,
    TipoMovimiento.DEVOLUCION_PROVEEDOR: Accion.REGISTRAR_SALIDA,
    TipoMovimiento.AJUSTE: Accion.INVESTIGAR,
}
ACCION_POR_PATRON = {
    OrigenExplicacion.VARIANTE_CRUZADA: Accion.REVISAR_VARIANTE,
    OrigenExplicacion.DEVOLUCION_SIN_REGISTRAR: Accion.REGISTRAR_DEVOLUCION,
}
RANGO_DE_GRAVEDAD = {Gravedad.GRAVE: 0, Gravedad.AVISO: 1, Gravedad.INFORMATIVA: 2}
RANGO_DE_VEREDICTO = {v: rango for rango, v in enumerate(
    (
        Veredicto.RECUENTO_DUDOSO,
        Veredicto.SIN_EXPLICAR,
        Veredicto.PARCIAL,
        Veredicto.PATRON_CONOCIDO,
        Veredicto.SIN_CONTAR,
        Veredicto.CODIGO_DESCONOCIDO,
        Veredicto.EXPLICADO,
        Veredicto.YA_RESUELTO,
    )
)}
RANGO_DE_PREVISION = {p: rango for rango, p in enumerate(
    (
        Prevision.SIN_DOCUMENTOS,
        Prevision.POR_CONTAR,
        Prevision.PARCIAL,
        Prevision.CODIGO_DESCONOCIDO,
        Prevision.EXPLICADO,
        Prevision.YA_RESUELTO,
    )
)}
AVISO_CODIGO_DESCONOCIDO = "El código no existe en el ERP: compruébalo con la oficina."
AVISO_SIN_PUNTO = (
    "Sin punto de partida fiable: el primer movimiento del periodo no es una entrada, "
    "así que el stock venía de antes. Manda el recuento."
)
AVISO_SIN_CONTAR = "Está en la hoja pero no se ha contado."


class Explicacion(ModeloInmutable):
    """Una causa posible con sus unidades. `referencia` es el pedido base si lo hay; si no, el documento."""

    origen: OrigenExplicacion
    unidades: float
    tipo: TipoMovimiento | None = None
    documento: str | None = None
    referencia: str | None = None
    variante: str | None = None


Opcion = tuple[Explicacion, ...]
"""Un conjunto de documentos que, juntos, explican una cantidad."""


class ConciliacionArticulo(ModeloInmutable):
    """Una línea de la hoja de negativos, antes del recuento y, si lo hay, después."""

    codigo: str
    descripcion: str
    stock_hoja: float
    articulo: Articulo | None = None
    """Vacío si el código no existe en el ERP."""
    stock_erp: float | None = None
    historial: Historial | None = None
    movimientos_tras_exportar: tuple[MovimientoStock, ...] = ()
    prevision: Prevision
    opciones_previas: tuple[Opcion, ...] = ()
    fisico_esperado: float | None = None
    """Solo si lo pendiente supera el negativo: lo que debería quedar si llegó todo."""
    por_zona: tuple[LineaRecuento, ...] = ()
    fisico: float | None = None
    diferencia: float | None = None
    """Contado menos ERP: positiva si en el ERP faltan unidades, negativa si le sobran."""
    veredicto: Veredicto | None = None
    opciones: tuple[Opcion, ...] = ()
    patrones: tuple[Explicacion, ...] = ()
    sin_explicar: float | None = None
    acciones: tuple[Accion, ...] = ()
    gravedad: Gravedad | None = None
    avisos: tuple[str, ...] = ()

    @property
    def modelo(self) -> str | None:
        return self.articulo.modelo if self.articulo else None

    @property
    def sin_punto_de_partida(self) -> bool:
        return self.historial is not None and not self.historial.punto_de_partida.es_fiable


@dataclass(frozen=True)
class IndiceErp:
    """Lo que la conciliación necesita del ERP para un almacén, ya repartido por artículo."""

    articulos: dict[str, Articulo]
    stock: dict[str, float]
    movimientos: dict[str, tuple[MovimientoStock, ...]]

    def stock_de(self, ref_interna: str) -> float:
        return self.stock.get(ref_interna, 0.0)


def indexar(datos: DatosErp, almacen: str) -> IndiceErp:
    ubicaciones = {u.codigo for u in datos.ubicaciones if u.almacen == almacen}
    stock: dict[str, float] = defaultdict(float)
    for linea in datos.stock:
        if linea.ubicacion in ubicaciones:
            stock[linea.ref_interna] += linea.cantidad
    movimientos: dict[str, list[MovimientoStock]] = defaultdict(list)
    for movimiento in datos.movimientos:
        if movimiento.almacen == almacen:
            movimientos[movimiento.ref_interna].append(movimiento)
    return IndiceErp(
        articulos={a.ref_interna: a for a in datos.articulos},
        stock=dict(stock),
        movimientos={ref: en_orden(lista) for ref, lista in movimientos.items()},
    )


def _es_cero(valor: float) -> bool:
    return math.isclose(valor, 0.0, abs_tol=TOLERANCIA)


def _numero(valor: float) -> str:
    return str(int(valor)) if float(valor).is_integer() else f"{valor:g}"


def _referencia(movimiento: MovimientoStock) -> str:
    return movimiento.documento_base or movimiento.documento


def _cita(movimiento: MovimientoStock) -> str:
    signo = "+" if movimiento.cantidad > 0 else ""
    base = f" de {movimiento.documento_base}" if movimiento.documento_base else ""
    return f"{movimiento.documento}{base} ({signo}{_numero(movimiento.cantidad)})"


def combinar(
    pendientes: tuple[MovimientoStock, ...], objetivo: float
) -> tuple[float, tuple[tuple[MovimientoStock, ...], ...]]:
    """Combinaciones de documentos que suman lo más posible sin pasarse del objetivo.

    Devuelve esa suma y todas las combinaciones que la alcanzan, porque dos que explican lo mismo
    son igual de válidas. Las unidades se toman en positivo. Sin ninguna que quepa: (0, ()).
    Con más de MAXIMO_PENDIENTES_COMBINABLES documentos (en orden de fecha) solo se combinan los más recientes.
    """
    candidatos = pendientes[-MAXIMO_PENDIENTES_COMBINABLES:]
    mejor: float = 0
    opciones: list[tuple[MovimientoStock, ...]] = []
    for tamano in range(1, len(candidatos) + 1):
        for combinacion in itertools.combinations(candidatos, tamano):
            suma = sum(abs(m.cantidad) for m in combinacion)
            if suma > objetivo + TOLERANCIA:
                continue
            if suma > mejor + TOLERANCIA:
                mejor, opciones = suma, [combinacion]
            elif math.isclose(suma, mejor, abs_tol=TOLERANCIA):
                opciones.append(combinacion)
    opciones.sort(key=lambda combinacion: tuple(_referencia(m) for m in combinacion))
    return mejor, tuple(opciones)


def _explicacion(movimiento: MovimientoStock) -> Explicacion:
    return Explicacion(
        origen=OrigenExplicacion.DOCUMENTO_PENDIENTE,
        unidades=abs(movimiento.cantidad),
        tipo=movimiento.tipo,
        documento=movimiento.documento,
        referencia=_referencia(movimiento),
    )


def _a_opciones(combinaciones: Iterable[tuple[MovimientoStock, ...]]) -> tuple[Opcion, ...]:
    return tuple(tuple(_explicacion(m) for m in combinacion) for combinacion in combinaciones)


def _demasiados(candidatos: tuple[MovimientoStock, ...]) -> tuple[str, ...]:
    if len(candidatos) <= MAXIMO_PENDIENTES_COMBINABLES:
        return ()
    return (
        f"Hay {len(candidatos)} documentos pendientes que podrían explicarlo: solo se combinan los "
        f"{MAXIMO_PENDIENTES_COMBINABLES} más recientes. Revisa el resto a mano.",
    )


def _limitar(opciones: tuple[Opcion, ...]) -> tuple[tuple[Opcion, ...], tuple[str, ...]]:
    if len(opciones) <= MAXIMO_OPCIONES:
        return opciones, ()
    aviso = f"Hay {len(opciones)} combinaciones de documentos que lo explican; se enseñan las {MAXIMO_OPCIONES} primeras."
    return opciones[:MAXIMO_OPCIONES], (aviso,)


# --- Momento 1: antes del recuento


def _a_favor(pendientes: tuple[MovimientoStock, ...]) -> tuple[MovimientoStock, ...]:
    """Lo pendiente que sumaría al stock: lo único que puede explicar un negativo."""
    return tuple(m for m in pendientes if m.cantidad > 0)


def _prevision(stock_erp: float, pendientes: tuple[MovimientoStock, ...]) -> tuple[Prevision, tuple[Opcion, ...], float | None]:
    necesita = -stock_erp
    if necesita <= TOLERANCIA:
        return Prevision.YA_RESUELTO, (), None
    a_favor = _a_favor(pendientes)
    suma, combinaciones = combinar(a_favor, necesita)
    if combinaciones and math.isclose(suma, necesita, abs_tol=TOLERANCIA):
        return Prevision.EXPLICADO, _a_opciones(combinaciones), None
    total = sum(m.cantidad for m in a_favor)
    if total > necesita + TOLERANCIA:
        return Prevision.POR_CONTAR, (), stock_erp + total
    if combinaciones:
        return Prevision.PARCIAL, _a_opciones(combinaciones), None
    return Prevision.SIN_DOCUMENTOS, (), None


def _avisos_del_historial(historial: Historial, stock_erp: float, tras_exportar: tuple[MovimientoStock, ...]) -> tuple[str, ...]:
    avisos = []
    if not historial.punto_de_partida.es_fiable:
        avisos.append(AVISO_SIN_PUNTO)
    elif not math.isclose(historial.acumulado, stock_erp, abs_tol=TOLERANCIA):
        avisos.append(
            f"La suma del historial ({_numero(historial.acumulado)}) no coincide con el stock del ERP ({_numero(stock_erp)})."
        )
    if tras_exportar:
        avisos.append(f"Desde la exportación de la hoja se ha registrado: {', '.join(_cita(m) for m in tras_exportar)}.")
    return tuple(avisos)


def _antes_del_recuento(
    linea: LineaHojaNegativos, indice: IndiceErp, referencias: dict[str, RecuentoDeReferencia], exportacion
) -> ConciliacionArticulo:
    comun = {"codigo": linea.codigo, "descripcion": linea.descripcion, "stock_hoja": linea.stock_actual}
    articulo = indice.articulos.get(linea.codigo)
    if articulo is None:
        return ConciliacionArticulo(**comun, prevision=Prevision.CODIGO_DESCONOCIDO, avisos=(AVISO_CODIGO_DESCONOCIDO,))
    movimientos = indice.movimientos.get(linea.codigo, ())
    historial = construir_historial(linea.codigo, movimientos, referencias.get(linea.codigo))
    stock_erp = indice.stock_de(linea.codigo)
    tras_exportar = tuple(m for m in movimientos if m.estado == EstadoMovimiento.HECHO and m.fecha > exportacion)
    prevision, opciones, fisico_esperado = _prevision(stock_erp, historial.pendientes)
    opciones, avisos_de_opciones = _limitar(opciones)
    return ConciliacionArticulo(
        **comun,
        articulo=articulo,
        stock_erp=stock_erp,
        historial=historial,
        movimientos_tras_exportar=tras_exportar,
        prevision=prevision,
        opciones_previas=opciones,
        fisico_esperado=fisico_esperado,
        avisos=(
            *_avisos_del_historial(historial, stock_erp, tras_exportar),
            *(_demasiados(_a_favor(historial.pendientes)) if stock_erp < 0 else ()),
            *avisos_de_opciones,
        ),
    )


# --- Momento 2: después del recuento


def _cota(historial: Historial) -> float | None:
    """Lo más que puede haber: el punto de partida más todo lo que ha entrado o está por entrar."""
    if not historial.punto_de_partida.es_fiable:
        return None
    entrado = sum(m.cantidad for m in historial.movimientos if m.cantidad > 0)
    por_entrar = sum(m.cantidad for m in historial.pendientes if m.cantidad > 0)
    return historial.punto_de_partida.cantidad + entrado + por_entrar


def _aviso_pendiente_mayor(mayores: tuple[MovimientoStock, ...], diferencia: float) -> str:
    citas = ", ".join(f"{_referencia(m)} ({_numero(abs(m.cantidad))})" for m in mayores)
    return (
        f"Hay pendientes que superan la diferencia ({_numero(abs(diferencia))}): {citas}. "
        "Puede que solo se moviera una parte."
    )


def _candidatos(pendientes: tuple[MovimientoStock, ...], diferencia: float) -> tuple[MovimientoStock, ...]:
    """Los pendientes que corregirían la diferencia: entradas si al ERP le faltan unidades, salidas si le sobran."""
    signo = 1 if diferencia > 0 else -1
    return tuple(m for m in pendientes if m.cantidad * signo > 0)


def _misma_zona(a: str, b: str) -> bool:
    return a.strip().casefold() == b.strip().casefold()


def _desconocido(previo: ConciliacionArticulo, contado: tuple[LineaRecuento, ...]) -> ConciliacionArticulo:
    """Si se ha contado, se guarda lo contado, aunque no se pueda conciliar."""
    return previo.model_copy(
        update={
            "por_zona": contado,
            "fisico": sum(linea.cantidad for linea in contado) if contado else None,
            "veredicto": Veredicto.CODIGO_DESCONOCIDO,
            "acciones": (Accion.REVISAR_CODIGO,),
            "gravedad": Gravedad.AVISO,
        }
    )


def _sin_contar(previo: ConciliacionArticulo) -> ConciliacionArticulo:
    return previo.model_copy(
        update={
            "veredicto": Veredicto.SIN_CONTAR,
            "acciones": (Accion.CONTAR,),
            "gravedad": Gravedad.AVISO,
            "avisos": (*previo.avisos, AVISO_SIN_CONTAR),
        }
    )


def _dudoso(previo: ConciliacionArticulo, contadas: dict, cota: float) -> ConciliacionArticulo:
    aviso = (
        f"Se han contado {_numero(contadas['fisico'])}, más de lo que ha entrado nunca ({_numero(cota)}): "
        "repite el recuento antes de conciliar."
    )
    return previo.model_copy(
        update={
            **contadas,
            "veredicto": Veredicto.RECUENTO_DUDOSO,
            "acciones": (Accion.REPETIR_RECUENTO,),
            "gravedad": Gravedad.GRAVE,
            "avisos": (*previo.avisos, aviso),
        }
    )


def _con_documentos(previo: ConciliacionArticulo, contadas: dict) -> ConciliacionArticulo:
    """La diferencia frente a los documentos pendientes. El veredicto lo pone `_cerrar`, tras los patrones."""
    diferencia = contadas["diferencia"]
    objetivo = abs(diferencia)
    candidatos = _candidatos(previo.historial.pendientes, diferencia)
    suma, combinaciones = combinar(candidatos, objetivo)
    opciones, avisos_de_opciones = _limitar(_a_opciones(combinaciones))
    mayores = tuple(m for m in candidatos if abs(m.cantidad) > objetivo + TOLERANCIA)
    avisos = (
        *previo.avisos,
        *_demasiados(candidatos),
        *avisos_de_opciones,
        *((_aviso_pendiente_mayor(mayores, diferencia),) if mayores else ()),
    )
    return previo.model_copy(update={**contadas, "opciones": opciones, "sin_explicar": objetivo - suma, "avisos": avisos})


def _primer_paso(previo: ConciliacionArticulo, contado: tuple[LineaRecuento, ...]) -> ConciliacionArticulo:
    """Contado frente al ERP y documentos pendientes. Deja `veredicto` vacío si aún hay que buscar patrones."""
    if previo.articulo is None:
        return _desconocido(previo, contado)
    if not contado:
        return _sin_contar(previo)
    fisico = sum(linea.cantidad for linea in contado)
    contadas = {"por_zona": contado, "fisico": fisico, "diferencia": fisico - previo.stock_erp}
    cota = _cota(previo.historial)
    if cota is not None and fisico > cota + TOLERANCIA:
        return _dudoso(previo, contadas, cota)
    if _es_cero(contadas["diferencia"]):
        return previo.model_copy(
            update={
                **contadas,
                "veredicto": Veredicto.YA_RESUELTO,
                "sin_explicar": 0.0,
                "acciones": (Accion.NINGUNA,),
                "gravedad": Gravedad.INFORMATIVA,
            }
        )
    return _con_documentos(previo, contadas)


def _sobrantes(contado: dict[str, tuple[LineaRecuento, ...]], indice: IndiceErp) -> dict[str, float]:
    """Unidades que el ERP tiene de más en cada artículo contado y que no explica una salida pendiente.

    Son las que pueden ser de otra variante. Las que explica un documento propio no se ofrecen:
    si no, se usarían dos veces.
    """
    sobrantes = {}
    for codigo, lineas in contado.items():
        if codigo not in indice.articulos:
            continue
        de_mas = indice.stock_de(codigo) - sum(linea.cantidad for linea in lineas)
        if de_mas <= TOLERANCIA:
            continue
        pendientes = tuple(m for m in indice.movimientos.get(codigo, ()) if m.estado == EstadoMovimiento.PENDIENTE)
        explicado, _ = combinar(_candidatos(pendientes, -de_mas), de_mas)
        if de_mas - explicado > TOLERANCIA:
            sobrantes[codigo] = de_mas - explicado
    return sobrantes


def _cruces_por_codigo(reparto: Reparto) -> dict[str, tuple[Explicacion, ...]]:
    """Cada cruce explica a los dos lados: al que le faltan y al que le sobran."""
    por_codigo: dict[str, list[Explicacion]] = defaultdict(list)
    for cruce in reparto.cruces:
        for codigo, otro in ((cruce.receptor, cruce.donante), (cruce.donante, cruce.receptor)):
            por_codigo[codigo].append(
                Explicacion(origen=OrigenExplicacion.VARIANTE_CRUZADA, unidades=cruce.unidades, variante=otro)
            )
    return {codigo: tuple(explicaciones) for codigo, explicaciones in por_codigo.items()}


def _aviso_de_duda(duda: Duda) -> str:
    donantes = ", ".join(duda.donantes)
    if len(duda.receptores) > 1:
        return (
            f"Puede ser una variante cruzada con {donantes}, pero esas unidades de más también podrían ser de "
            f"{', '.join(r for r in duda.receptores if r != duda.receptor)}: no se elige. Revisadlos juntos."
        )
    return f"Puede ser una variante cruzada con {donantes}, pero no se sabe de cuál: no se elige. Revisadlos juntos."


def _acciones(
    opciones: tuple[Opcion, ...], patrones: tuple[Explicacion, ...], sin_explicar: float, hay_duda: bool
) -> tuple[Accion, ...]:
    propuestas = [ACCION_POR_TIPO[e.tipo] for opcion in opciones for e in opcion]
    propuestas += [ACCION_POR_PATRON[e.origen] for e in patrones]
    if hay_duda:
        propuestas.append(Accion.REVISAR_VARIANTE)
    if sin_explicar > TOLERANCIA:
        propuestas.append(Accion.INVESTIGAR)
    return tuple(dict.fromkeys(propuestas))


def _veredicto(opciones: tuple[Opcion, ...], patrones: tuple[Explicacion, ...], sin_explicar: float) -> Veredicto:
    if patrones:
        return Veredicto.PATRON_CONOCIDO
    if opciones:
        return Veredicto.EXPLICADO if _es_cero(sin_explicar) else Veredicto.PARCIAL
    return Veredicto.SIN_EXPLICAR


def _cerrar(
    paso: ConciliacionArticulo, cruces: tuple[Explicacion, ...], duda: Duda | None, zona_devoluciones: str
) -> ConciliacionArticulo:
    """Aplica los patrones a lo que no explican los documentos y pone el veredicto."""
    if paso.veredicto is not None:
        return paso
    patrones = list(cruces)
    resto = paso.sin_explicar - sum(e.unidades for e in cruces)
    if paso.diferencia > 0 and resto > TOLERANCIA:
        en_devoluciones = sum(linea.cantidad for linea in paso.por_zona if _misma_zona(linea.zona, zona_devoluciones))
        unidades = min(resto, en_devoluciones)
        if unidades > TOLERANCIA:
            patrones.append(Explicacion(origen=OrigenExplicacion.DEVOLUCION_SIN_REGISTRAR, unidades=unidades))
            resto -= unidades
    resto = 0.0 if _es_cero(resto) else resto
    patrones = tuple(patrones)
    return paso.model_copy(
        update={
            "patrones": patrones,
            "sin_explicar": resto,
            "veredicto": _veredicto(paso.opciones, patrones, resto),
            "acciones": _acciones(paso.opciones, patrones, resto, duda is not None),
            "gravedad": Gravedad.GRAVE if resto > 0 else Gravedad.AVISO,
            "avisos": (*paso.avisos, *((_aviso_de_duda(duda),) if duda else ())),
        }
    )


def _contado_por_codigo(recuento: Recuento) -> dict[str, tuple[LineaRecuento, ...]]:
    contado: dict[str, list[LineaRecuento]] = defaultdict(list)
    for linea in recuento.lineas:
        contado[linea.codigo].append(linea)
    return {codigo: tuple(lineas) for codigo, lineas in contado.items()}


def _despues_del_recuento(
    previos: tuple[ConciliacionArticulo, ...], recuento: Recuento, indice: IndiceErp, zona_devoluciones: str
) -> tuple[ConciliacionArticulo, ...]:
    contado = _contado_por_codigo(recuento)
    pasos = tuple(_primer_paso(previo, contado.get(previo.codigo, ())) for previo in previos)
    faltan = {
        p.codigo: p.sin_explicar
        for p in pasos
        if p.veredicto is None and p.diferencia > 0 and p.sin_explicar > TOLERANCIA
    }
    reparto = repartir(faltan, _sobrantes(contado, indice), {c: a.modelo for c, a in indice.articulos.items()})
    cruces = _cruces_por_codigo(reparto)
    dudas = {duda.receptor: duda for duda in reparto.dudas}
    return tuple(
        _cerrar(paso, cruces.get(paso.codigo, ()), dudas.get(paso.codigo), zona_devoluciones) for paso in pasos
    )


def _orden_previo(resultado: ConciliacionArticulo) -> tuple:
    return (RANGO_DE_PREVISION[resultado.prevision], resultado.modelo or "", resultado.codigo)


def _orden_final(resultado: ConciliacionArticulo) -> tuple:
    return (
        RANGO_DE_GRAVEDAD[resultado.gravedad],
        RANGO_DE_VEREDICTO[resultado.veredicto],
        resultado.modelo or "",
        resultado.codigo,
    )


def conciliar_hoja(
    hoja: HojaNegativos,
    datos: DatosErp,
    recuento: Recuento | None = None,
    referencias: dict[str, RecuentoDeReferencia] | None = None,
    zona_devoluciones: str = ZONA_DEVOLUCIONES,
) -> tuple[ConciliacionArticulo, ...]:
    """Concilia cada línea de la hoja. Sin recuento, solo el momento 1; con recuento, los dos.

    `referencias` son los últimos recuentos validados de cada artículo (ver `registro.referencias`).
    El resultado va ordenado de lo más grave a lo resuelto y, dentro de cada grupo, por modelo.
    """
    if recuento is not None and recuento.hoja != hoja.nombre:
        raise ValueError(f"El recuento es de la hoja «{recuento.hoja}», no de «{hoja.nombre}»")
    indice = indexar(datos, hoja.almacen)
    previos = tuple(
        _antes_del_recuento(linea, indice, referencias or {}, hoja.fecha_exportacion) for linea in hoja.lineas
    )
    if recuento is None:
        return tuple(sorted(previos, key=_orden_previo))
    return tuple(sorted(_despues_del_recuento(previos, recuento, indice, zona_devoluciones), key=_orden_final))
