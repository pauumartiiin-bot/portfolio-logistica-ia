"""Capa: lógica. Reglas que rodean a la IA en todas las demos: lo que devuelve tiene que salir de los datos.

La IA propone; estas reglas, deterministas, deciden qué se acepta. Un dato que no aparece en la fuente
o una cifra que no está en los datos se descarta, nunca se rellena (regla 4).
"""

import re


def aparece(valor: str, texto: str) -> bool:
    """El valor está en el texto como palabra completa, no dentro de otro código."""
    return re.search(rf"(?<![\w-]){re.escape(valor)}(?![\w-])", texto) is not None


def cantidad_aparece(cantidad: float, texto: str) -> bool:
    """La cifra está suelta en el texto: «1» no vale si lo que pone es «1?» o «0001»."""
    return re.search(rf"(?<![\w.,-]){re.escape(f'{cantidad:g}')}(?![\w.,?-])", texto) is not None


def cifras_permitidas(texto: str, datos: str) -> bool:
    """El texto redactado no puede traer cifras que no estén en los datos que se le dieron a la IA."""
    return set(re.findall(r"\d+", texto)) <= set(re.findall(r"\d+", datos))
