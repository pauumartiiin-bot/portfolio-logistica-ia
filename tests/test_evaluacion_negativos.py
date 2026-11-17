"""Capa: evaluación. Las tres hojas del escenario dan exactamente lo esperado en casos/esperados.json."""

import json

from datos_ficticios.negativos import escenario
from demos.demo_02_conciliacion_negativos import evaluacion


def test_las_tres_hojas_dan_lo_esperado_sin_citas_inventadas():
    informe = evaluacion.evaluar()

    assert informe.fallos == ()
    assert informe.citas_inexistentes == ()
    assert informe.lineas == 16
    assert informe.correcto is True


def test_las_metricas_de_explicados_antes_y_despues_del_recuento():
    informe = evaluacion.evaluar()

    assert informe.explicados_antes == 8
    assert informe.explicados_despues == 9


def test_hay_un_esperado_por_cada_linea_de_las_hojas_y_estan_los_trece_casos():
    esperados = evaluacion.leer_esperados()
    codigos = {l.codigo for h in escenario.hojas() for l in h.lineas}

    assert set(esperados) == codigos
    assert {e.caso for e in esperados.values()} - {None} == set(range(1, 14))


def test_la_evaluacion_detecta_un_esperado_que_no_se_cumple(tmp_path):
    datos = json.loads(evaluacion.ARCHIVO_ESPERADOS.read_text(encoding="utf-8"))
    datos["CIN-M-NEG"]["despues"] = "sin_explicar"
    ruta = tmp_path / "esperados.json"
    ruta.write_text(json.dumps(datos), encoding="utf-8")

    informe = evaluacion.evaluar(esperados=ruta)

    assert [(f.codigo, f.campo) for f in informe.fallos] == [("CIN-M-NEG", "veredicto")]
    assert informe.correcto is False


def test_main_termina_bien_y_ensena_las_metricas(capsys):
    assert evaluacion.main([]) == 0
    salida = capsys.readouterr().out
    assert "Explicados antes del recuento: 8 de 15" in salida
    assert "Resultado: todo lo esperado" in salida
