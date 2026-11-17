"""Capa: lógica. Variantes cruzadas: lo que falta en el ERP en una talla o color y sobra en otra del mismo modelo.

El caso típico: llegaron 7 cascos de la talla M y la entrada se registró en la L. Al contar, el ERP tiene
7 de menos en la M y 7 de más en la L.

Un cruce solo se adjudica cuando no hay duda de a quién pertenecen las unidades de más:
1. Una pareja exacta (las mismas unidades) sin nadie más que coincida con ninguno de los dos.
2. Con lo que queda, si solo hay una manera de repartirlo: un artículo al que le faltan y unidades de más
   que no le sobran, o una variante con unidades de más que alcanzan para todos.
Si las mismas unidades podrían ser de dos artículos, no se elige: se devuelve como duda para los dos.
"""

from collections.abc import Mapping

from comun.modelo import ModeloInmutable
from demos.demo_02_conciliacion_negativos.historial import TOLERANCIA


class Cruce(ModeloInmutable):
    receptor: str
    """Al que le faltan unidades en el ERP."""
    donante: str
    """Al que le sobran."""
    unidades: float


class Duda(ModeloInmutable):
    """Un artículo que podría tener un cruce, pero con unidades de más que también podrían ser de otro."""

    receptor: str
    donantes: tuple[str, ...]
    receptores: tuple[str, ...]


class Reparto(ModeloInmutable):
    cruces: tuple[Cruce, ...] = ()
    dudas: tuple[Duda, ...] = ()


def _iguales(a: float, b: float) -> bool:
    return abs(a - b) <= TOLERANCIA


def _parejas_exactas(receptores: Mapping[str, float], donantes: Mapping[str, float]) -> tuple[Cruce, ...]:
    parejas = []
    for receptor in sorted(receptores):
        exactos = [d for d in sorted(donantes) if _iguales(donantes[d], receptores[receptor])]
        if len(exactos) != 1:
            continue
        rivales = [r for r in receptores if r != receptor and _iguales(receptores[r], donantes[exactos[0]])]
        if not rivales:
            parejas.append(Cruce(receptor=receptor, donante=exactos[0], unidades=receptores[receptor]))
    return tuple(parejas)


def _sin_eleccion(receptores: Mapping[str, float], donantes: Mapping[str, float]) -> tuple[Cruce, ...] | None:
    """El reparto, si solo hay una manera de hacerlo; None si habría que elegir."""
    faltan, sobran = sum(receptores.values()), sum(donantes.values())
    if len(receptores) == 1 and (len(donantes) == 1 or sobran <= faltan + TOLERANCIA):
        ((receptor, falta),) = receptores.items()
        cruces = []
        for donante in sorted(donantes):
            unidades = min(falta, donantes[donante])
            if unidades > TOLERANCIA:
                cruces.append(Cruce(receptor=receptor, donante=donante, unidades=unidades))
                falta -= unidades
        return tuple(cruces)
    if len(donantes) == 1 and sobran >= faltan - TOLERANCIA:
        (donante,) = donantes
        return tuple(Cruce(receptor=r, donante=donante, unidades=u) for r, u in sorted(receptores.items()))
    return None


def _repartir_modelo(receptores: Mapping[str, float], donantes: Mapping[str, float]) -> Reparto:
    parejas = _parejas_exactas(receptores, donantes)
    quedan_receptores = {r: u for r, u in receptores.items() if r not in {c.receptor for c in parejas}}
    quedan_donantes = {d: u for d, u in donantes.items() if d not in {c.donante for c in parejas}}
    if not quedan_receptores or not quedan_donantes:
        return Reparto(cruces=parejas)
    resto = _sin_eleccion(quedan_receptores, quedan_donantes)
    if resto is not None:
        return Reparto(cruces=(*parejas, *resto))
    dudas = tuple(
        Duda(receptor=r, donantes=tuple(sorted(quedan_donantes)), receptores=tuple(sorted(quedan_receptores)))
        for r in sorted(quedan_receptores)
    )
    return Reparto(cruces=parejas, dudas=dudas)


def repartir(faltan: Mapping[str, float], sobran: Mapping[str, float], modelo_de: Mapping[str, str | None]) -> Reparto:
    """`faltan` y `sobran` van por código, en unidades positivas; solo se cruzan artículos del mismo modelo."""
    cruces, dudas = [], []
    for modelo in sorted({modelo_de.get(c) for c in faltan} - {None}):
        receptores = {c: u for c, u in faltan.items() if modelo_de.get(c) == modelo}
        donantes = {c: u for c, u in sobran.items() if modelo_de.get(c) == modelo and c not in receptores}
        if donantes:
            reparto = _repartir_modelo(receptores, donantes)
            cruces += reparto.cruces
            dudas += reparto.dudas
    return Reparto(cruces=tuple(cruces), dudas=tuple(dudas))
