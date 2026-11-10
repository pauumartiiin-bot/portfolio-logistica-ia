"""Capa: evaluación. Los 16 casos de la demo: ninguna discrepancia perdida y ningún falso aviso."""

import pytest

from demos.demo_01_verificacion_entradas import evaluacion

CASOS = evaluacion.cargar_casos()
DATOS = evaluacion.cargar_datos()


def test_estan_los_16_casos():
    assert [c.caso for c in CASOS] == list(range(1, 17))


@pytest.mark.parametrize("caso", CASOS, ids=lambda c: f"caso_{c.caso:02d}")
def test_el_caso_da_exactamente_lo_esperado(caso):
    resultado = evaluacion.evaluar(caso, DATOS)
    assert resultado.perdidas == () and resultado.falsos_avisos == ()


def test_los_casos_2_y_3_dan_el_mismo_resultado_con_los_dos_origenes():
    caso_2, caso_3 = CASOS[1], CASOS[2]
    a = evaluacion.verificar(caso_2, DATOS).discrepancias
    b = evaluacion.verificar(caso_3, DATOS).discrepancias
    assert a == b
    assert {o.value for o in a[0].origen_posible} == {"material", "documento"}
