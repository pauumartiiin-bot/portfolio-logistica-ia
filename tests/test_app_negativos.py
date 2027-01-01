"""Capa: evaluación. La pantalla de la demo 02, probada sin navegador con la herramienta de pruebas de Streamlit.

Con los CSV y sin IA: no necesita claves, red ni Odoo.
"""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from demos.demo_02_conciliacion_negativos import evaluacion, registro

APP = str(Path(__file__).parents[1] / "demos" / "demo_02_conciliacion_negativos" / "app.py")


@pytest.fixture(autouse=True)
def registro_aparte(tmp_path, monkeypatch):
    """Cada test escribe en su propio registro y no ve la base de la PDA de este ordenador."""
    monkeypatch.setenv("PDA_BASE_DATOS", str(tmp_path / "pda.sqlite3"))
    ruta = tmp_path / "recuentos_validados.jsonl"
    monkeypatch.setattr(registro, "ARCHIVO_REGISTRO", ruta)
    return ruta


def _abrir(**parametros: str) -> AppTest:
    app = AppTest.from_file(APP, default_timeout=60)
    for clave, valor in parametros.items():
        app.query_params[clave] = valor
    return app.run()


def _tabla(app: AppTest):
    return app.dataframe[0].value


def test_abre_sin_errores_en_la_vista_de_oficina():
    app = _abrir()

    assert not app.exception
    assert app.title[0].value == "Conciliación de stock negativo"


def test_la_vista_de_oficina_trae_la_prevision_y_el_resumen_de_cada_linea():
    app = _abrir(hoja="Cascos")

    tabla = _tabla(app)
    assert set(tabla["Código"]) == {"CIN-M-NEG", "CIN-L-NEG", "CJT-M-NEG", "CJT-S-NEG", "CJT-S-BLA", "CIN-XXL-NEG"}
    fila = tabla[tabla["Código"] == "CIN-M-NEG"].iloc[0]
    assert fila["Antes de contar"] == "Explicado"
    assert "PC-118 (7)" in fila["Resumen"]


def test_la_hoja_de_recuento_se_puede_descargar_y_es_ciega():
    app = _abrir(hoja="Cascos")

    (descarga,) = app.get("download_button")
    assert descarga.proto.label == "Descargar la hoja de recuento (CSV)"


def test_la_vista_de_recuento_pide_cada_zona_sin_ensenar_la_cifra_del_erp():
    app = _abrir(hoja="Cascos", vista="recuento")

    etiquetas = [n.label for n in app.number_input]
    assert len(etiquetas) == 7 * 3  # 5 de la hoja y 2 variantes del mismo modelo, por 3 zonas
    textos = " ".join(m.value for m in (*app.markdown, *app.caption))
    assert "ERP" not in textos and "-7" not in textos


def test_sin_recuento_el_resultado_lo_pide():
    app = _abrir(hoja="Cascos", vista="resultado")

    assert any("Introduce el recuento" in i.value for i in app.info)


@pytest.mark.parametrize("hoja", ["Cascos", "Chaquetas", "Pantalones"])
def test_con_el_recuento_de_ejemplo_el_resultado_es_el_de_la_evaluacion(hoja):
    app = _abrir(hoja=hoja, vista="resultado", recuento="ejemplo")
    esperados = evaluacion.leer_esperados()

    assert not app.exception
    tabla = _tabla(app)
    obtenidos = dict(zip(tabla["Código"], tabla["Veredicto"]))
    from demos.demo_02_conciliacion_negativos.app import VEREDICTOS

    assert obtenidos == {codigo: VEREDICTOS[esperados[codigo].despues] for codigo in obtenidos}


def test_validar_un_recuento_lo_guarda_en_el_registro(registro_aparte):
    app = _abrir(hoja="Cascos", vista="resultado", recuento="ejemplo")
    boton = next(b for b in app.button if b.key == "validar|Cascos|CIN-M-NEG")

    boton.click().run()

    assert not app.exception
    (guardado,) = registro.leer(registro_aparte)
    assert (guardado.codigo, guardado.cantidad, guardado.accion.value) == ("CIN-M-NEG", 0, "dar_entrada")
    assert guardado.documentos_regularizados == ("ENT/00015",)
    assert any("Validado" in s.value for s in app.success)


def test_con_dos_explicaciones_hay_que_elegir_cual_se_confirmo(registro_aparte):
    app = _abrir(hoja="Pantalones", vista="resultado", recuento="ejemplo")
    opcion = next(r for r in app.radio if r.key == "opcion|Pantalones|PTT-S-NEG")

    opcion.set_value(1)
    next(b for b in app.button if b.key == "validar|Pantalones|PTT-S-NEG").click().run()

    assert not app.exception
    (guardado,) = registro.leer(registro_aparte)
    assert guardado.documentos_regularizados == ("TRE/00003",)


def test_un_recuento_dudoso_no_se_puede_validar():
    app = _abrir(hoja="Pantalones", vista="resultado", recuento="ejemplo")

    assert "validar|Pantalones|PTT-L-NEG" not in {b.key for b in app.button}
    assert any("repite el recuento" in c.value for c in app.caption)


def test_un_recuento_tecleado_a_mano_se_conserva_al_cambiar_de_vista_y_se_concilia():
    app = _abrir(hoja="Cascos", vista="recuento")
    for numero in app.number_input:
        numero.set_value(0)
    app.run()
    next(r for r in app.radio if r.key == "vista").set_value("resultado").run()

    assert not app.exception
    obtenidos = dict(zip(_tabla(app)["Código"], _tabla(app)["Veredicto"]))
    assert obtenidos["CIN-M-NEG"] == "Explicado"


@pytest.mark.parametrize("hoja", ["Cascos", "Chaquetas", "Pantalones"])
@pytest.mark.parametrize("vista", ["oficina", "recuento", "resultado"])
def test_ninguna_vista_rompe_la_pantalla(hoja, vista):
    assert not _abrir(hoja=hoja, vista=vista, recuento="ejemplo").exception


def test_sin_pulsar_nada_no_se_llama_a_la_ia(monkeypatch):
    from demos.demo_02_conciliacion_negativos import ia

    def prohibido(*_args, **_kwargs):
        raise AssertionError("no se debía llamar a la IA")

    monkeypatch.setattr(ia, "proponer_hipotesis", prohibido)
    monkeypatch.setattr(ia, "clasificar_nota", prohibido)

    assert not _abrir(hoja="Chaquetas", vista="resultado", recuento="ejemplo").exception


def test_con_dos_explicaciones_la_pantalla_no_elige_por_la_persona(registro_aparte):
    app = _abrir(hoja="Pantalones", vista="resultado", recuento="ejemplo")

    next(b for b in app.button if b.key == "validar|Pantalones|PTT-S-NEG").click().run()

    assert registro.leer(registro_aparte) == ()
    assert app.error


def test_un_recuento_corregido_despues_de_validar_se_puede_validar_otra_vez(registro_aparte):
    app = _abrir(hoja="Cascos", vista="resultado", recuento="ejemplo")
    next(b for b in app.button if b.key == "validar|Cascos|CIN-M-NEG").click().run()
    assert "validar|Cascos|CIN-M-NEG" not in {b.key for b in app.button}

    app.session_state["conteo|Cascos|CIN-M-NEG|almacén"] = 1
    app.run()

    assert "validar|Cascos|CIN-M-NEG" in {b.key for b in app.button}


def test_la_causa_que_propone_la_ia_queda_elegida_y_se_puede_cambiar(monkeypatch, registro_aparte):
    from comun import llm
    from demos.demo_02_conciliacion_negativos import ia
    from demos.demo_02_conciliacion_negativos.causas import CausaRaiz

    monkeypatch.setattr(llm.ProveedorAnthropic, "desde_env", classmethod(lambda cls: object()))
    monkeypatch.setattr(
        ia, "clasificar_nota", lambda nota, proveedor: (ia.ClasificacionNota(causa=CausaRaiz.ENTRADA_SIN_REGISTRAR, dudosa=False), None)
    )
    app = _abrir(hoja="Cascos", vista="resultado", recuento="ejemplo")
    next(t for t in app.text_input if t.key == "causa|Cascos|CIN-M-NEG").set_value("el pedido llegó y no se le dio entrada")
    next(b for b in app.button if b.key == "sugerir|Cascos|CIN-M-NEG").click().run()

    assert not app.exception
    assert next(s for s in app.selectbox if s.key == "raiz|Cascos|CIN-M-NEG").value == CausaRaiz.ENTRADA_SIN_REGISTRAR
    next(b for b in app.button if b.key == "validar|Cascos|CIN-M-NEG").click().run()
    (guardado,) = registro.leer(registro_aparte)
    assert guardado.causa_raiz == CausaRaiz.ENTRADA_SIN_REGISTRAR


def test_pedir_la_causa_sin_escribirla_avisa_y_no_llama_a_la_ia(monkeypatch):
    from demos.demo_02_conciliacion_negativos import ia

    def prohibido(*_args, **_kwargs):
        raise AssertionError("no se debía llamar a la IA")

    monkeypatch.setattr(ia, "clasificar_nota", prohibido)
    app = _abrir(hoja="Cascos", vista="resultado", recuento="ejemplo")

    next(b for b in app.button if b.key == "sugerir|Cascos|CIN-M-NEG").click().run()

    assert not app.exception
    assert any("Escribe primero la causa" in w.value for w in app.warning)


def test_avisa_de_las_zonas_sin_rellenar_y_anota_la_hora_al_teclear():
    app = _abrir(hoja="Cascos", vista="recuento")
    next(n for n in app.number_input if n.key == "conteo|Cascos|CIN-M-NEG|almacén").set_value(0).run()
    assert "fecha|Cascos" in app.session_state

    next(r for r in app.radio if r.key == "vista").set_value("resultado").run()

    assert any("CIN-M-NEG" in w.value and "como 0" in w.value for w in app.warning)
