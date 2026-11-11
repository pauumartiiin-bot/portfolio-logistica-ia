"""Capa: evaluación. La pantalla, probada sin navegador con la herramienta de pruebas de Streamlit.

Solo el modo sin IA y con los CSV: no necesita claves, red ni Odoo.
"""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from comun.modelo import AccionDecision

APP = str(Path(__file__).parents[1] / "demos" / "demo_01_verificacion_entradas" / "app.py")


def _abrir(caso: str | None = None) -> AppTest:
    app = AppTest.from_file(APP, default_timeout=60)
    if caso:
        app.query_params["caso"] = caso
    return app.run()


def _titulos_de_avisos(app: AppTest) -> list[str]:
    return [e.label for e in app.expander if not e.label.startswith("Decisiones registradas")]


def test_abre_sin_errores_con_el_primer_caso():
    app = _abrir()
    assert not app.exception
    assert app.title[0].value == "Verificación de entradas en cadena"
    assert app.success[0].value == "Todo cuadra: no hay avisos."


def test_el_caso_2_avisa_del_color_distinto_como_grave():
    app = _abrir("2")
    assert not app.exception
    assert any("Grave · Color distinto · TEJ-38-NEG" in t for t in _titulos_de_avisos(app))
    tabla = app.dataframe[0].value
    assert list(tabla["Referencia"]) == ["TEJ-38-NEG", "TEJ-38-AZU"]
    assert set(tabla[""]) == {"🔴"}


def test_el_caso_15_esta_contabilizado_y_muestra_el_stock_real():
    app = _abrir("15")
    assert not app.exception
    assert "Después de contabilizar" in app.info[0].value
    assert "Stock real" in app.dataframe[0].value.columns


def test_sin_entrada_avisa_de_que_es_antes_de_descargar():
    app = _abrir("2")
    assert "Antes de descargar" in app.info[0].value


@pytest.mark.parametrize("caso", [str(n) for n in range(1, 17)])
def test_ningun_caso_rompe_la_pantalla(caso):
    assert not _abrir(caso).exception


def test_registrar_una_decision_desde_la_pantalla(tmp_path, monkeypatch):
    from demos.demo_01_verificacion_entradas import registro

    ruta = tmp_path / "decisiones.jsonl"
    monkeypatch.setattr(registro, "ARCHIVO_REGISTRO", ruta)
    app = _abrir("2")
    decision = next(r for r in app.radio if r.label == "Decisión")
    decision.set_value(AccionDecision.CONSULTAR_PROVEEDOR)
    app.text_input[0].input("Pregunto si el pedido era azul")
    app.button[0].click().run()
    assert not app.exception
    (guardado,) = registro.leer(ruta)
    assert (guardado.tipo, guardado.linea, guardado.pedido) == ("color_distinto", "TEJ-38-NEG", "PC-DEMO-003")
    assert guardado.decision.accion.value == "consultar_proveedor"
    assert guardado.decision.nota == "Pregunto si el pedido era azul"
    assert app.success[-1].value.startswith("Decisión registrada")


def test_avisa_si_la_entrada_es_de_otro_pedido():
    app = _abrir("1")
    entrada = next(s for s in app.selectbox if s.label.startswith("Entrada a revisar"))
    entrada.select("ENT-DEMO-003").run()
    assert not app.exception
    assert any("es del pedido PC-DEMO-003" in w.value for w in app.warning)
    simbolos = set(app.dataframe[0].value[""])
    assert "🟢" not in simbolos

