"""Capa: evaluación. El resumen de cada línea para la oficina sale de una plantilla, sin IA."""

import pytest

from demos.demo_02_conciliacion_negativos import evaluacion
from demos.demo_02_conciliacion_negativos.resumen import resumir


@pytest.fixture(scope="module")
def escenario_conciliado():
    _, previos, finales = evaluacion.conciliar_escenario()
    return {r.codigo: r for r in previos}, {r.codigo: r for r in finales}


@pytest.mark.parametrize(
    ("codigo", "esperado"),
    [
        ("CIN-M-NEG", "-7 en el ERP: lo explica PC-118 (7). Comprueba si llegó y falta registrarlo."),
        ("CIN-L-NEG", "-7 en el ERP: PC-119 (4) explica 4 y quedan 3 sin documento."),
        ("PTT-L-NEG", "-2 en el ERP: hay 4 pendientes (PC-122). Si llegó todo, deberían quedar 2."),
        ("PTT-S-NEG", "-4 en el ERP: lo explicaría PC-125 (4) o TRE/00003 (4). Comprueba cuál llegó."),
        ("PTT-M-NEG", "-3 en el ERP y nada pendiente que lo explique: hay que contar."),
        ("CHP-M-GRI", "-1 en el ERP y nada pendiente que lo explique: hay que contar. Sin punto de partida fiable."),
        ("CIN-XXL-NEG", "El código no existe en el ERP: compruébalo con la oficina."),
    ],
)
def test_resumen_antes_de_contar(escenario_conciliado, codigo, esperado):
    previos, _ = escenario_conciliado

    assert resumir(previos[codigo]) == esperado


def test_resumen_de_lo_ya_resuelto_antes_de_contar_cita_lo_registrado(escenario_conciliado):
    previos, _ = escenario_conciliado

    assert resumir(previos["CHT-S-NEG"]).startswith("Ya no está en negativo (2 en el ERP). Desde la exportación: ENT/")


@pytest.mark.parametrize(
    ("codigo", "esperado"),
    [
        ("CIN-M-NEG", "Contado 0 frente a -7 en el ERP: faltan 7. Lo explica PC-118 (7)."),
        ("CIN-L-NEG", "Contado 0 frente a -7 en el ERP: faltan 7. PC-119 (4) explica 4 y quedan 3 sin explicar."),
        ("CJT-M-NEG", "Contado 0 frente a -7 en el ERP: faltan 7. Posible variante cruzada con CJT-L-NEG (7)."),
        (
            "CHP-L-NEG",
            "Contado 1 frente a -2 en el ERP: faltan 3. 1 en devoluciones sin devolución registrada y quedan 2 sin explicar.",
        ),
        ("CHT-L-NEG", "Contado 2 frente a -4 en el ERP: faltan 6 sin ningún documento que lo explique."),
        ("CHT-S-NEG", "Contado 2, lo mismo que el ERP: ya cuadra."),
        ("PTT-L-NEG", "Contado 200, más de lo que ha entrado nunca: repite el recuento."),
        ("PTT-S-NEG", "Contado 0 frente a -4 en el ERP: faltan 4. Lo explicaría PC-125 (4) o TRE/00003 (4)."),
        (
            "CHP-M-GRI",
            "Contado 0 frente a -1 en el ERP: falta 1 sin ningún documento que lo explique. Sin punto de partida fiable.",
        ),
        ("CIN-XXL-NEG", "El código no existe en el ERP: compruébalo con la oficina."),
    ],
)
def test_resumen_despues_de_contar(escenario_conciliado, codigo, esperado):
    _, finales = escenario_conciliado

    assert resumir(finales[codigo]) == esperado


def test_todas_las_lineas_tienen_resumen_en_los_dos_momentos(escenario_conciliado):
    previos, finales = escenario_conciliado

    assert all(resumir(r) for r in (*previos.values(), *finales.values()))
