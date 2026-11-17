"""Capa: evaluación. Los casos de la IA de la demo 02 están bien construidos y las métricas se calculan bien."""

import pytest

from demos.demo_02_conciliacion_negativos import evaluacion_ia, ia
from demos.demo_02_conciliacion_negativos.causas import CausaRaiz
from tests.test_ia_negativos import LLMFalso, hipotesis


@pytest.mark.parametrize("conjunto", ["ajuste", "reservados"])
def test_cada_caso_de_hipotesis_deja_unidades_sin_explicar_tras_las_reglas(conjunto):
    for caso, conciliacion in evaluacion_ia.construir_casos(conjunto):
        assert ia.necesita_hipotesis(conciliacion), caso["id"]
        assert caso["esperada"] is None or caso["esperada"] in {c.value for c in CausaRaiz}
        assert caso["deducible"] == (caso["esperada"] is not None), caso["id"]


def test_los_mini_escenarios_dan_el_veredicto_que_describen():
    casos = {caso["id"]: c for caso, c in evaluacion_ia.construir_casos("ajuste")}

    assert casos["A1"].sin_explicar == 3 and any("PC-202" in a for a in casos["A1"].avisos)
    assert any("BOT-41-NEG" in a for a in casos["A2"].avisos)
    assert casos["A4"].sin_explicar == 5
    assert [p.unidades for p in casos["A5"].patrones] == [1] and casos["A5"].sin_explicar == 2


def test_los_reservados_no_repiten_articulos_y_traen_causas_que_no_estan_en_los_de_ajuste():
    """R1 a R6 son de la misma familia que los de ajuste; R7 y R8 tienen otra estructura (D-030)."""
    ajuste = evaluacion_ia.leer_json("hipotesis_ajuste")
    reservados = evaluacion_ia.leer_json("hipotesis_reservados")

    assert not {c["codigo"] for c in ajuste} & {c["codigo"] for c in reservados}
    assert {c["esperada"] for c in reservados} - {c["esperada"] for c in ajuste} == {"venta_sin_salida"}


def test_un_reservado_tiene_un_movimiento_posterior_a_la_exportacion():
    casos = {caso["id"]: c for caso, c in evaluacion_ia.construir_casos("reservados")}

    assert [m.documento for m in casos["R8"].movimientos_tras_exportar] == ["WEB/2"]
    assert casos["R8"].stock_hoja == -3 and casos["R8"].stock_erp == -4


@pytest.mark.parametrize("nombre", ["notas_ajuste", "notas_reservadas"])
def test_las_notas_tienen_una_causa_del_catalogo_o_ninguna(nombre):
    notas = evaluacion_ia.leer_json(nombre)

    assert all(n["esperada"] is None or n["esperada"] in {c.value for c in CausaRaiz} for n in notas)
    assert any(n["esperada"] is None for n in notas)


def test_las_metricas_cuentan_aciertos_en_deducibles_y_confianza_alta_en_los_que_no():
    casos = [c for c in evaluacion_ia.construir_casos("ajuste") if c[0]["id"] in ("E5", "E8")]
    respuestas = [
        {"hipotesis": [hipotesis("entrada_sin_registrar", "media"), hipotesis("traspaso_sin_registrar", "media")]},
        {"hipotesis": [hipotesis("merma", "alta", ["almacén"])]},  # «alta» sin evidencia fuerte: se rebaja, pero cuenta como fallo
    ]

    filas = evaluacion_ia.evaluar_hipotesis(casos, LLMFalso(*respuestas), pasadas=1)
    resumen = evaluacion_ia.resumir(filas, [])

    assert [f["acierto"] for f in filas] == [True, False]
    assert resumen["hipotesis"]["deducibles_acertadas"] == "1 de 1"
    assert resumen["hipotesis"]["no_deducibles_sin_confianza_alta"] == "0 de 1"


def test_una_causa_en_una_nota_que_deberia_quedar_dudosa_se_cuenta_aparte():
    notas = [{"nota": "Revisado.", "esperada": None}, {"nota": "Cajas sin entrar.", "esperada": "entrada_sin_registrar"}]

    filas = evaluacion_ia.evaluar_notas(notas, LLMFalso({"causa": "merma"}, {"causa": "entrada_sin_registrar"}), pasadas=1)
    resumen = evaluacion_ia.resumir([], filas)

    assert resumen["notas"]["causa_correcta"] == "1 de 1"
    assert resumen["notas"]["dudosa_cuando_toca"] == "0 de 1"
    assert resumen["notas"]["causa_inventada_en_nota_dudosa"] == 1
