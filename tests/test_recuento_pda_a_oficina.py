"""Capa: evaluación. De la PDA a la oficina: lo contado y terminado en la PDA sale solo en la pantalla de la demo 02."""

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from app_pda.main import Ajustes, crear_app
from comun.adaptadores import csv_adapter
from datos_ficticios.llegadas.exportar_csv import CARPETA_CSV
from datos_ficticios.negativos.exportar_csv import CARPETA_CSV as CARPETA_NEGATIVOS
from demos.demo_02_conciliacion_negativos import recuento_pda, registro
from demos.demo_02_conciliacion_negativos.recuento import hoja_de_recuento

APP = str(Path(__file__).parents[1] / "demos" / "demo_02_conciliacion_negativos" / "app.py")
DATOS = csv_adapter.leer_negativos(CARPETA_NEGATIVOS)
HOJAS = {h.nombre: h for h in csv_adapter.leer_hojas_negativos(CARPETA_NEGATIVOS / "hojas_negativos.csv")}
RECUENTOS = {r.hoja: r for r in csv_adapter.leer_recuentos(CARPETA_NEGATIVOS / "recuentos.csv")}


@pytest.fixture
def base(tmp_path, monkeypatch):
    ruta = tmp_path / "pda.sqlite3"
    monkeypatch.setenv("PDA_BASE_DATOS", str(ruta))
    monkeypatch.setattr(registro, "ARCHIVO_REGISTRO", tmp_path / "validados.jsonl")
    return ruta


@pytest.fixture
def pda(base, tmp_path):
    ajustes = Ajustes(carpeta_csv=CARPETA_CSV, base_datos=base, archivo_validados=tmp_path / "validados.jsonl")
    with TestClient(crear_app(ajustes)) as cliente:
        yield cliente


def _contar(pda, hoja: str, codigo: str, zonas: dict[str, int]) -> None:
    servicio = pda.app.state.recuento
    servicio.guardar(hoja, codigo, {z: str(n) for z, n in zonas.items()}, servicio.articulo(hoja, codigo).version)


def _contar_ejemplo(pda, hoja: str) -> None:
    pedidos = {l.codigo for l in hoja_de_recuento(HOJAS[hoja], DATOS)}
    por_codigo: dict[str, dict[str, int]] = {}
    for linea in RECUENTOS[hoja].lineas:
        if linea.codigo in pedidos:
            por_codigo.setdefault(linea.codigo, {})[linea.zona] = int(linea.cantidad)
    for codigo, zonas in por_codigo.items():
        _contar(pda, hoja, codigo, zonas)


def _oficina(**parametros: str) -> AppTest:
    app = AppTest.from_file(APP, default_timeout=60)
    for clave, valor in parametros.items():
        app.query_params[clave] = valor
    app.run()
    assert not app.exception
    return app


def _casilla(app: AppTest, codigo: str, zona: str, hoja: str = "Cascos"):
    return next(n for n in app.number_input if n.key == f"conteo|{hoja}|{codigo}|{zona}")


def _pulsar(app: AppTest, clave: str) -> AppTest:
    next(b for b in app.button if b.key == clave).click().run()
    assert not app.exception
    return app


@pytest.mark.parametrize("hoja", HOJAS)
def test_lo_terminado_en_la_pda_da_en_la_oficina_el_mismo_resultado(pda, hoja):
    _contar_ejemplo(pda, hoja)
    pda.app.state.recuento.terminar(hoja)

    app = _oficina(hoja=hoja, vista="resultado")

    tabla = app.dataframe[0].value
    from app_pda.formato import VEREDICTOS

    esperado = [(r.codigo, VEREDICTOS[r.veredicto]) for r in pda.app.state.recuento.resultado(hoja)]
    assert list(zip(tabla["Código"], tabla["Veredicto"])) == esperado
    assert any("Recuento de la PDA, terminado el 16/11/2026 a las 08:45" in s.value for s in app.success)


def test_un_recuento_a_medias_no_aparece(pda):
    _contar(pda, "Cascos", "CIN-M-NEG", {"almacén": 3})

    app = _oficina(hoja="Cascos", vista="recuento")

    assert _casilla(app, "CIN-M-NEG", "almacén").value is None
    assert not app.success and not any("PDA" in i.value for i in app.info)


def test_una_zona_vacia_en_la_pda_sigue_vacia_y_se_avisa(pda):
    _contar(pda, "Cascos", "CIN-M-NEG", {"almacén": 0, "tienda": 2})
    pda.app.state.recuento.terminar("Cascos")

    app = _oficina(hoja="Cascos", vista="recuento")
    assert [_casilla(app, "CIN-M-NEG", z).value for z in ("almacén", "tienda", "devoluciones")] == [0, 2, None]

    app = _oficina(hoja="Cascos", vista="resultado")
    assert any("Zonas sin rellenar en CIN-M-NEG" in w.value for w in app.warning)


def test_lo_escrito_en_la_oficina_no_se_pisa_hasta_pulsar_el_boton(pda):
    app = _oficina(hoja="Cascos", vista="recuento")
    _casilla(app, "CIN-M-NEG", "almacén").set_value(9).run()
    _contar(pda, "Cascos", "CIN-M-NEG", {"almacén": 3})
    pda.app.state.recuento.terminar("Cascos")

    app.run()
    assert _casilla(app, "CIN-M-NEG", "almacén").value == 9
    assert any("distinto de lo que hay aquí" in i.value for i in app.info)

    _pulsar(app, "pda")
    assert _casilla(app, "CIN-M-NEG", "almacén").value == 3
    assert any("Recuento de la PDA" in s.value for s in app.success)


def test_vaciar_no_lo_vuelve_a_cargar_solo(pda):
    _contar(pda, "Cascos", "CIN-M-NEG", {"almacén": 3})
    pda.app.state.recuento.terminar("Cascos")
    app = _oficina(hoja="Cascos", vista="recuento")

    _pulsar(app, "vaciar")

    assert _casilla(app, "CIN-M-NEG", "almacén").value is None
    assert any(b.key == "pda" for b in app.button)


def test_si_en_la_pda_se_cuenta_algo_mas_la_oficina_avisa(pda):
    _contar(pda, "Cascos", "CIN-M-NEG", {"almacén": 3})
    pda.app.state.recuento.terminar("Cascos")
    app = _oficina(hoja="Cascos", vista="recuento")
    _contar(pda, "Cascos", "CIN-L-NEG", {"tienda": 1})  # había quedado sin contar

    app.run()

    assert _casilla(app, "CIN-L-NEG", "tienda").value is None
    assert any("distinto de lo que hay aquí" in i.value for i in app.info)
    assert _casilla(_pulsar(app, "pda"), "CIN-L-NEG", "tienda").value == 1


def test_sin_pda_o_con_una_base_anterior_al_modulo_no_pasa_nada(base):
    assert recuento_pda.leer(HOJAS["Cascos"]) is None
    assert not base.exists()  # leer no la crea
    conexion = sqlite3.connect(base)
    conexion.execute("CREATE TABLE ajustes (clave TEXT)")
    conexion.close()
    assert recuento_pda.leer(HOJAS["Cascos"]) is None


def test_una_base_estropeada_se_avisa_y_se_puede_teclear(base):
    base.write_bytes(b"esto no es una base de datos" * 50)

    app = _oficina(hoja="Cascos", vista="recuento")

    assert any("No se ha podido leer el recuento de la PDA" in w.value for w in app.warning)
    assert len(app.number_input) == 7 * 3
