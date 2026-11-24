"""Capa: lógica (plantilla, sin IA). El resumen del día para la tienda, en una frase.

«Llegadas de hoy: 1 modelo nuevo de chaquetas; reposición de 1 modelo de cascos. Quedan 3 por revisar.»

Cada tipo va separado por «;» y, dentro de un tipo, las familias se unen con «y»: así no se encadenan las «y».

Todos los datos de la frase ya los tienen las reglas (cuántos modelos, de qué familia y de qué tipo), así que una
plantilla la escribe siempre bien, gratis y sin poder inventar nada. Por eso no usa IA, aunque el plan la dejaba
como opción (D-042), igual que el resumen de la demo 02 (D-030).
"""

from collections import Counter
from collections.abc import Iterable
from datetime import datetime

from demos.demo_03_aviso_llegadas import avisos as reglas_de_avisos
from demos.demo_03_aviso_llegadas.modelo import Aviso, TipoAviso

SIN_FAMILIA = "otros artículos"
ORDEN_DE_TIPOS = (TipoAviso.NUEVO, TipoAviso.VARIANTE_NUEVA, TipoAviso.REPOSICION)


def _modelos(n: int) -> str:
    return "1 modelo" if n == 1 else f"{n} modelos"


def _familia(familia: str | None) -> str:
    """En minúscula y solo el último tramo: Odoo da la ruta de la categoría («Moto / Cascos» → «cascos»)."""
    return (familia or SIN_FAMILIA).rsplit(" / ", 1)[-1].lower()


def _tipo_del_dia(aviso: Aviso, momento: datetime) -> TipoAviso | None:
    """El tipo más llamativo de lo que llegó hoy de un modelo: nuevo, luego variante nueva, luego reposición."""
    de_hoy = {v.tipo for v in aviso.variantes if v.llegada.date() == momento.date() and v.llegada <= momento}
    return next((t for t in ORDEN_DE_TIPOS if t in de_hoy), None)


def _y(partes: list[str]) -> str:
    return partes[0] if len(partes) == 1 else f"{', '.join(partes[:-1])} y {partes[-1]}"


def _parte(tipo: TipoAviso, por_familia: list[tuple[str, int]]) -> str:
    if tipo == TipoAviso.NUEVO:
        return _y([f"{_modelos(n)} {'nuevo' if n == 1 else 'nuevos'} de {f}" for f, n in por_familia])
    if tipo == TipoAviso.VARIANTE_NUEVA:
        return _y([f"{_modelos(n)} de {f} con tallas o colores nuevos" for f, n in por_familia])
    primera, *resto = por_familia
    return "reposición de " + _y([f"{_modelos(primera[1])} de {primera[0]}", *(f"{n} de {f}" for f, n in resto)])


def _pendientes(lista: tuple[Aviso, ...]) -> str:
    n = reglas_de_avisos.pendientes_de_revisar(lista)
    if n == 0:
        return "Todo está revisado."
    return "Queda 1 por revisar." if n == 1 else f"Quedan {n} por revisar."


def del_dia(avisos: Iterable[Aviso], momento: datetime) -> str:
    """Lo llegado hoy hasta `momento`, por tipo y familia, y cuántos modelos quedan por revisar."""
    lista = tuple(avisos)
    cuenta: Counter[tuple[TipoAviso, str]] = Counter()
    for aviso in lista:
        if (tipo := _tipo_del_dia(aviso, momento)) is not None:
            cuenta[(tipo, _familia(aviso.familia))] += 1
    partes = [
        _parte(tipo, sorted((f, n) for (t, f), n in cuenta.items() if t == tipo))
        for tipo in ORDEN_DE_TIPOS
        if any(t == tipo for t, _ in cuenta)
    ]
    llegadas = f"Llegadas de hoy: {'; '.join(partes)}." if partes else "Hoy no ha llegado nada para la tienda."
    return f"{llegadas} {_pendientes(lista)}"
