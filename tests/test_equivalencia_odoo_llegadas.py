"""Capa: evaluación. Test de equivalencia de la demo 03: leer `motodemo03` da lo mismo que leer los CSV.

Las horas de Odoo, en UTC, se comparan ya pasadas a la hora de la tienda (D-041). Necesita Odoo en marcha con
`motodemo03` cargada. Si Odoo no responde o falta la configuración, se salta; una clave caducada es un fallo.
"""

from datetime import datetime

import httpx
import pytest
from fastapi.testclient import TestClient

from app_pda.main import Ajustes, crear_app
from comun.adaptadores import csv_adapter, odoo_adapter
from datos_ficticios.llegadas.exportar_csv import CARPETA_CSV
from demos.demo_03_aviso_llegadas import disparador, evaluacion

pytestmark = pytest.mark.odoo


@pytest.fixture(scope="module")
def lector():
    try:
        lector = odoo_adapter.LectorOdoo.desde_env(evaluacion.VARIABLE_BASE_ODOO, evaluacion.VARIABLE_CLAVE_ODOO)
    except odoo_adapter.ErrorOdoo as error:
        pytest.skip(f"Sin configuración de Odoo: {error}")
    try:
        lector.llamar("res.partner", "search_count", domain=[])
    except httpx.ConnectError as error:
        pytest.skip(f"Odoo no está en marcha: {type(error).__name__}")
    return lector


@pytest.fixture(scope="module")
def fuentes(lector):
    return csv_adapter.leer_llegadas(CARPETA_CSV), odoo_adapter.leer_llegadas(lector)


def test_mismos_proveedores_y_ubicaciones(fuentes):
    csv, odoo = fuentes

    assert sorted(odoo.proveedores, key=lambda p: p.codigo) == sorted(csv.proveedores, key=lambda p: p.codigo)
    assert [u.codigo for u in odoo.ubicaciones] == [u.codigo for u in csv.ubicaciones]


def test_mismos_articulos_con_su_familia_y_su_codigo_de_modelo(fuentes):
    csv, odoo = fuentes

    assert sorted(odoo.articulos, key=lambda a: a.ref_interna) == sorted(csv.articulos, key=lambda a: a.ref_interna)


def test_mismo_stock_negativos_incluidos(fuentes):
    csv, odoo = fuentes

    def no_nulo(stock):
        return sorted((s.ref_interna, s.ubicacion, s.cantidad) for s in stock if s.cantidad)

    assert no_nulo(odoo.stock) == no_nulo(csv.stock)


def test_mismos_movimientos_campo_a_campo_en_hora_de_la_tienda(fuentes):
    csv, odoo = fuentes

    def ordenados(movimientos):
        return sorted(movimientos, key=lambda m: (m.fecha, m.documento, m.ref_interna))

    assert len(odoo.movimientos) == 156
    assert ordenados(odoo.movimientos) == ordenados(csv.movimientos)


def test_la_primera_entrada_de_la_semana_sale_a_las_830_como_en_la_tienda(fuentes):
    _, odoo = fuentes

    assert {m.fecha for m in odoo.movimientos if m.documento == "ENT/00007"} == {datetime(2026, 11, 16, 8, 30)}


def test_las_llegadas_salen_iguales_desde_odoo_que_desde_el_csv(fuentes):
    csv, odoo = fuentes
    minimos = evaluacion.configuracion.leer(CARPETA_CSV).minimos

    def clave(llegadas):
        return sorted(llegadas, key=lambda l: (l.fecha, l.documento, l.ref_interna))

    assert clave(disparador.llegadas(odoo, minimos)) == clave(disparador.llegadas(csv, minimos))


def test_la_evaluacion_con_odoo_da_todo_lo_esperado(lector):
    informe = evaluacion.evaluar(CARPETA_CSV, datos=evaluacion.leer_de_odoo(lector))

    assert informe.todo_bien
    assert (informe.variantes_iguales, informe.contador_iguales, informe.lineas_de_bajada_iguales) == (30, 6, 15)


def test_la_pda_leyendo_de_odoo_ensena_lo_mismo_que_con_el_csv(tmp_path, lector):
    def numero(fuente: str) -> str:
        app = crear_app(Ajustes(carpeta_csv=CARPETA_CSV, base_datos=tmp_path / f"{fuente}.sqlite3", fuente=fuente))
        with TestClient(app) as cliente:
            cliente.post("/demo/reloj", data={"momento": "2026-11-18T09:05"})
            return cliente.get("/contador").text.split('data-pendientes="')[1].split('"')[0]

    assert numero("odoo") == numero("csv") == "6"  # sin respuestas: los 6 modelos llegados hasta entonces
