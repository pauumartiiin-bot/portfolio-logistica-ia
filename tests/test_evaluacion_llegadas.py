"""Capa: evaluación. La evaluación de la demo 03 da todo bien con el escenario y detecta un fallo puesto a propósito."""

import shutil

import pytest

from datos_ficticios.llegadas.exportar_csv import CARPETA_CSV
from demos.demo_03_aviso_llegadas import evaluacion


def test_con_el_escenario_todo_sale_como_se_espera():
    informe = evaluacion.evaluar(CARPETA_CSV)

    assert informe.todo_bien
    assert (informe.variantes_esperadas, informe.variantes_iguales) == (30, 30)
    assert informe.perdidas == informe.falsas == informe.distintas == ()
    assert informe.contador_iguales == informe.contador_momentos == 6
    assert informe.lineas_de_bajada_esperadas == informe.lineas_de_bajada_iguales == 15
    assert [c.numero for c in informe.casos if c.bien] == list(range(1, 15))


@pytest.fixture
def copia(tmp_path):
    destino = tmp_path / "csv"
    shutil.copytree(CARPETA_CSV, destino)
    return destino


def test_si_los_cascos_tuvieran_minimo_5_la_evaluacion_lo_detecta(copia):
    """Con mínimo 5, el casco L (tenía 2) avisaría: es un aviso falso y el caso 7 falla."""
    texto = (copia / "familias.csv").read_text(encoding="utf-8-sig").replace("Cascos;2", "Cascos;5")
    (copia / "familias.csv").write_text(texto, encoding="utf-8")

    informe = evaluacion.evaluar(copia)

    assert not informe.todo_bien
    assert "CIR-L-NEG" in informe.falsas
    assert 7 in {c.numero for c in informe.casos if not c.bien}


def test_si_falta_una_respuesta_el_contador_y_las_listas_lo_detectan(copia):
    filas = (copia / "respuestas.csv").read_text(encoding="utf-8-sig").splitlines()
    sin_la_ventisca = [f for f in filas if ";CHV;" not in f]
    (copia / "respuestas.csv").write_text("\n".join(sin_la_ventisca) + "\n", encoding="utf-8")

    informe = evaluacion.evaluar(copia)

    assert not informe.todo_bien
    assert informe.contador_iguales < informe.contador_momentos
    assert informe.lineas_de_bajada_iguales < informe.lineas_de_bajada_esperadas
    assert 9 in {c.numero for c in informe.casos if not c.bien}
