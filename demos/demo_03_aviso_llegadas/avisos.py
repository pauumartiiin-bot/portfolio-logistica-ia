"""Capa: lógica (regla, sin IA). Avisos por modelo y contador de la pantalla de inicio.

Los avisos no se guardan: se calculan cada vez a partir de las llegadas (del ERP) y de las respuestas de la tienda
(lo único que guarda la web app). Así lo guardado y lo que dice el ERP no pueden desincronizarse.

Solo avisan las llegadas desde la puesta en marcha de la herramienta (`desde`): lo anterior sirve para saber si
algo es nuevo, pero nadie lo va a revisar.

Reglas, en orden de hora (a la misma hora, primero la llegada y después la respuesta):
- Una llegada que avisa de un modelo sin aviso abierto crea uno; si el modelo ya tiene aviso, se le añade la
  variante y, si estaba respondido, se reabre solo con ella (D-034).
- Una llegada de una variante que sigue pendiente suma sus unidades y su documento, avise o no por sí sola (D-038).
- Una variante ya respondida que vuelve a avisar abre un aviso nuevo del modelo; el anterior queda como histórico
  (decisión de Pau del 22 nov). Si no vuelve a avisar, no cambia nada.
- Una respuesta se aplica al aviso del modelo que tiene pendientes todas sus variantes; si no hay ninguno, es un error.
"""

from collections.abc import Iterable, Sequence
from datetime import datetime

from comun.modelo import Articulo
from demos.demo_03_aviso_llegadas.disparador import Llegada
from demos.demo_03_aviso_llegadas.modelo import Aviso, RespuestaTienda, VarianteAvisada

LLEGADA, RESPUESTA = 0, 1
"""A la misma hora, la llegada va antes que la respuesta: la tienda no puede contestar a lo que aún no ha llegado."""


def _con_cambios(aviso: Aviso, **cambios: object) -> Aviso:
    """Un aviso nuevo con los cambios, comprobado entero (`model_copy` no comprobaría nada)."""
    return Aviso.model_validate(aviso.model_dump() | cambios)


def _variante(llegada: Llegada, articulo: Articulo) -> VarianteAvisada:
    return VarianteAvisada(
        ref_interna=llegada.ref_interna,
        talla=articulo.talla,
        color=articulo.color,
        tipo=llegada.tipo,
        stock_antes=llegada.stock_antes,
        unidades_recibidas=llegada.unidades,
        documentos=(llegada.documento,),
        llegada=llegada.fecha,
    )


def _sumar(aviso: Aviso, llegada: Llegada) -> Aviso:
    variantes = tuple(
        v.model_copy(update={"unidades_recibidas": v.unidades_recibidas + llegada.unidades, "documentos": (*v.documentos, llegada.documento)})
        if v.ref_interna == llegada.ref_interna
        else v
        for v in aviso.variantes
    )
    return _con_cambios(aviso, variantes=variantes, actualizado=llegada.fecha)


def _aplicar_llegada(avisos: list[Aviso], llegada: Llegada, articulos: dict[str, Articulo]) -> None:
    """Cambia la lista de avisos del modelo en su sitio: `avisos` es solo el estado de trabajo de esta función."""
    articulo = articulos[llegada.ref_interna]
    con_la_variante_pendiente = [i for i, a in enumerate(avisos) if llegada.ref_interna in {v.ref_interna for v in a.pendientes}]
    if con_la_variante_pendiente:
        posicion = con_la_variante_pendiente[-1]
        avisos[posicion] = _sumar(avisos[posicion], llegada)
        return
    if llegada.tipo is None:
        return
    variante = _variante(llegada, articulo)
    ultimo = avisos[-1] if avisos else None
    if ultimo is not None and llegada.ref_interna not in {v.ref_interna for v in ultimo.variantes}:
        avisos[-1] = _con_cambios(ultimo, variantes=(*ultimo.variantes, variante), actualizado=llegada.fecha)
        return
    avisos.append(
        Aviso(
            modelo=llegada.modelo,
            descripcion=articulo.descripcion,
            familia=articulo.familia,
            variantes=(variante,),
            creado=llegada.fecha,
            actualizado=llegada.fecha,
        )
    )


def _aplicar_respuesta(avisos: list[Aviso], modelo: str, respuesta: RespuestaTienda) -> None:
    for posicion in reversed(range(len(avisos))):
        pendientes = {v.ref_interna for v in avisos[posicion].pendientes}
        if set(respuesta.variantes) <= pendientes:
            avisos[posicion] = avisos[posicion].con_respuesta(respuesta)
            return
    raise ValueError(
        f"Respuesta del {respuesta.fecha} a variantes que no están pendientes en ningún aviso de {modelo}: "
        f"{', '.join(respuesta.variantes)}"
    )


def avisos_en(
    momento: datetime,
    llegadas: Iterable[Llegada],
    respuestas: Iterable[tuple[str, RespuestaTienda]],
    articulos: Iterable[Articulo],
    *,
    desde: datetime,
) -> tuple[Aviso, ...]:
    """Todos los avisos de `desde` a `momento`, también los ya respondidos, en orden de creación."""
    por_ref = {a.ref_interna: a for a in articulos}
    eventos = sorted(
        [(l.fecha, LLEGADA, n, l) for n, l in enumerate(llegadas) if desde <= l.fecha <= momento]
        + [(r.fecha, RESPUESTA, n, (m, r)) for n, (m, r) in enumerate(respuestas) if r.fecha <= momento],
        key=lambda e: e[:3],
    )
    por_modelo: dict[str, list[Aviso]] = {}
    for _, clase, _, evento in eventos:
        if clase == LLEGADA:
            _aplicar_llegada(por_modelo.setdefault(evento.modelo, []), evento, por_ref)
        else:
            modelo, respuesta = evento
            _aplicar_respuesta(por_modelo.setdefault(modelo, []), modelo, respuesta)
    return tuple(sorted((a for lista in por_modelo.values() for a in lista), key=lambda a: a.creado))


def pendientes_de_revisar(avisos: Sequence[Aviso]) -> int:
    """El número en rojo: modelos con alguna variante pendiente. Dos avisos del mismo modelo cuentan una vez."""
    return len({a.modelo for a in avisos if a.esta_pendiente})
