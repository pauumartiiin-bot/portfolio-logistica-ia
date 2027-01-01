"""Capa: evaluación. Reparto de variantes cruzadas: solo se adjudica lo que no obliga a elegir."""

from demos.demo_02_conciliacion_negativos.cruces import Cruce, Duda, repartir

MODELOS = {"M": "CAS", "S": "CAS", "L": "CAS", "XL": "CAS", "J": "JET"}


def test_una_pareja_con_las_mismas_unidades_se_cruza():
    reparto = repartir({"M": 7}, {"L": 7}, MODELOS)

    assert reparto.cruces == (Cruce(receptor="M", donante="L", unidades=7),)
    assert reparto.dudas == ()


def test_solo_se_cruzan_variantes_del_mismo_modelo():
    assert repartir({"M": 7}, {"J": 7}, MODELOS).cruces == ()


def test_dos_articulos_sin_modelo_no_se_cruzan_entre_si():
    assert repartir({"A": 7}, {"B": 7}, {"A": None, "B": None}).cruces == ()


def test_un_donante_que_no_llega_explica_lo_que_tiene():
    assert repartir({"M": 7}, {"L": 4}, MODELOS).cruces == (Cruce(receptor="M", donante="L", unidades=4),)


def test_varios_donantes_que_juntos_no_llegan_se_usan_todos():
    reparto = repartir({"M": 7}, {"L": 3, "XL": 2}, MODELOS)

    assert {(c.donante, c.unidades) for c in reparto.cruces} == {("L", 3), ("XL", 2)}


def test_varios_donantes_que_se_pasan_son_una_duda():
    reparto = repartir({"M": 3}, {"L": 2, "XL": 2}, MODELOS)

    assert reparto.cruces == ()
    assert reparto.dudas == (Duda(receptor="M", donantes=("L", "XL"), receptores=("M",)),)


def test_la_coincidencia_exacta_gana_si_no_tiene_rival():
    reparto = repartir({"M": 3}, {"L": 3, "XL": 2}, MODELOS)

    assert reparto.cruces == (Cruce(receptor="M", donante="L", unidades=3),)


def test_dos_receptores_que_coinciden_exacto_con_el_mismo_donante_son_una_duda():
    reparto = repartir({"M": 7, "S": 7}, {"L": 7}, MODELOS)

    assert reparto.cruces == ()
    assert [d.receptor for d in reparto.dudas] == ["M", "S"]


def test_un_donante_con_unidades_para_todos_los_reparte_sin_elegir():
    reparto = repartir({"M": 3, "S": 4}, {"L": 10}, MODELOS)

    assert reparto.cruces == (Cruce(receptor="M", donante="L", unidades=3), Cruce(receptor="S", donante="L", unidades=4))
