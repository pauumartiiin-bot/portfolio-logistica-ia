"""Capa: evaluación. Test de equivalencia de la demo 02: leer la base de Odoo da lo mismo que leer los CSV.

Necesita Odoo en marcha con `motodemo02` cargada (`datos_ficticios.negativos.cargar_odoo`). Si Odoo no responde
o falta la configuración, se salta; una clave caducada o sin permisos es un fallo.
"""

import json
from collections import Counter, defaultdict

import httpx
import pytest

from comun.adaptadores import csv_adapter, odoo_adapter
from datos_ficticios.negativos import escenario
from demos.demo_02_conciliacion_negativos import evaluacion

pytestmark = pytest.mark.odoo


@pytest.fixture(scope="module")
def fuentes():
    try:
        lector = odoo_adapter.LectorOdoo.desde_env(evaluacion.VARIABLE_BASE_ODOO, evaluacion.VARIABLE_CLAVE_ODOO)
    except odoo_adapter.ErrorOdoo as error:
        pytest.skip(f"Sin configuración de Odoo: {error}")
    try:
        lector.llamar("res.partner", "search_count", domain=[])
    except httpx.ConnectError as error:
        pytest.skip(f"Odoo no está en marcha: {type(error).__name__}")
    return csv_adapter.leer_negativos(evaluacion.CARPETA_CSV), evaluacion.leer_de_odoo(lector)


def _texto(objeto) -> str:
    return json.dumps(objeto.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)


def _sin_modelo(articulo):
    return articulo.model_copy(update={"modelo": None}) if articulo else None


def test_el_periodo_es_el_del_escenario():
    assert evaluacion.PERIODO_DESDE == escenario.PERIODO_DESDE


def test_mismos_proveedores_y_ubicaciones(fuentes):
    csv, odoo = fuentes

    assert set(odoo.proveedores) == set(csv.proveedores)
    assert set(odoo.ubicaciones) == set(csv.ubicaciones)


def test_mismos_articulos_y_mismas_variantes_agrupadas_por_modelo(fuentes):
    """En Odoo la clave del modelo es la plantilla; en el CSV, el prefijo (D-017). Se compara la agrupación."""
    csv, odoo = fuentes

    assert {_sin_modelo(a) for a in odoo.articulos} == {_sin_modelo(a) for a in csv.articulos}

    def grupos(articulos):
        por_modelo = defaultdict(set)
        for articulo in articulos:
            por_modelo[articulo.modelo].add(articulo.ref_interna)
        return {frozenset(refs) for refs in por_modelo.values()}

    assert grupos(odoo.articulos) == grupos(csv.articulos)


def test_mismo_stock_negativos_incluidos(fuentes):
    csv, odoo = fuentes

    def no_nulo(stock):
        return {(s.ref_interna, s.ubicacion): s.cantidad for s in stock if s.cantidad}

    assert no_nulo(odoo.stock) == no_nulo(csv.stock)


def test_mismos_movimientos_del_periodo_campo_a_campo(fuentes):
    csv, odoo = fuentes

    assert odoo.movimientos
    assert Counter(_texto(m) for m in odoo.movimientos) == Counter(_texto(m) for m in csv.movimientos)


@pytest.mark.parametrize("momento", ["antes", "despues"])
def test_cada_hoja_da_lo_mismo_desde_odoo_que_desde_el_csv(fuentes, momento):
    csv, odoo = fuentes
    _, previos_csv, finales_csv = evaluacion.conciliar_escenario(datos=csv)
    _, previos_odoo, finales_odoo = evaluacion.conciliar_escenario(datos=odoo)
    desde_csv, desde_odoo = (previos_csv, previos_odoo) if momento == "antes" else (finales_csv, finales_odoo)

    def por_codigo(resultados):
        return {r.codigo: _texto(r.model_copy(update={"articulo": _sin_modelo(r.articulo)})) for r in resultados}

    assert por_codigo(desde_odoo) == por_codigo(desde_csv)


def test_la_evaluacion_con_odoo_da_todo_lo_esperado(fuentes):
    _, odoo = fuentes

    informe = evaluacion.evaluar(datos=odoo)

    assert informe.fallos == ()
    assert informe.citas_inexistentes == ()
