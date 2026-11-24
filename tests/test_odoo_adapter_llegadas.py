"""Capa: evaluación. Lectura de Odoo para la demo 03: horas en la de la tienda, código de modelo y familia.

Odoo guarda las fechas en UTC y las enseña en la hora del usuario. La tienda trabaja en hora de Madrid, que en
noviembre va una hora por delante de UTC y en septiembre dos (horario de verano).
"""

from datetime import datetime, timezone

import pytest

from comun.adaptadores import odoo_adapter
from tests.test_odoo_adapter_negativos import TABLAS, LectorFalso

MADRID = "Europe/Madrid"


@pytest.mark.parametrize(
    ("utc", "local"),
    [
        (datetime(2026, 11, 16, 7, 30), datetime(2026, 11, 16, 8, 30)),  # invierno: +1
        (datetime(2026, 9, 1, 8, 0), datetime(2026, 9, 1, 10, 0)),  # verano: +2
        (datetime(2026, 11, 16, 23, 30), datetime(2026, 11, 17, 0, 30)),  # cambia de día
        (datetime(2026, 10, 25, 0, 30), datetime(2026, 10, 25, 2, 30)),  # noche del cambio, aún verano
        (datetime(2026, 10, 25, 1, 30), datetime(2026, 10, 25, 2, 30)),  # ya invierno: la misma hora local otra vez
    ],
)
def test_una_hora_de_odoo_se_convierte_a_la_de_la_tienda(utc, local):
    assert odoo_adapter.hora_local(utc, MADRID) == local


@pytest.mark.parametrize(
    ("local", "utc"),
    [
        (datetime(2026, 11, 16, 8, 30), datetime(2026, 11, 16, 7, 30)),
        (datetime(2026, 9, 1, 10, 0), datetime(2026, 9, 1, 8, 0)),
        (datetime(2026, 11, 17, 0, 30), datetime(2026, 11, 16, 23, 30)),
    ],
)
def test_una_hora_de_la_tienda_se_guarda_en_odoo_en_utc(local, utc):
    assert odoo_adapter.hora_utc(local, MADRID) == utc


def test_ida_y_vuelta_da_la_misma_hora():
    hora = datetime(2026, 11, 19, 20, 0)

    assert odoo_adapter.hora_local(odoo_adapter.hora_utc(hora, MADRID), MADRID) == hora


@pytest.mark.parametrize("convertir", [odoo_adapter.hora_local, odoo_adapter.hora_utc])
def test_una_hora_que_ya_trae_zona_horaria_se_rechaza(convertir):
    with pytest.raises(ValueError, match="zona horaria"):
        convertir(datetime(2026, 11, 16, 8, 30, tzinfo=timezone.utc), MADRID)


@pytest.mark.parametrize(
    ("referencias", "codigo"),
    [
        (["CHU-M-NEG", "CHU-L-GRI", "CHU-XXL-AZU"], "CHU"),
        (["CIR-M-NEG", "CIR-M-ROJ"], "CIR"),  # misma talla: no se confunde con el modelo
        (["CAS-M-NEG"], "CAS"),  # una sola variante
        (["CH-URB-M-NEG", "CH-URB-L-NEG"], "CH-URB"),  # el código de modelo puede llevar guiones
        (["CHU-M-NEG", "CHV-M-NEG"], None),  # no comparten modelo
        (["CHAQUETA", "CHAQUETA2"], None),  # sin talla ni color en la referencia
        ([], None),
    ],
)
def test_el_codigo_de_modelo_es_la_referencia_sin_talla_ni_color(referencias, codigo):
    assert odoo_adapter.codigo_de_modelo(referencias) == codigo


# --- Lectura completa con un Odoo simulado


TABLAS_CON_FAMILIA = {
    **TABLAS,
    "product.template": [{"id": 3, "name": "Casco Demo", "categ_id": 9}],
    "product.category": [{"id": 9, "name": "Cascos", "complete_name": "Cascos"}],
}


@pytest.fixture(scope="module")
def leido():
    return odoo_adapter.leer_llegadas(LectorFalso(TABLAS_CON_FAMILIA), MADRID)


def test_cada_articulo_trae_su_familia_y_su_codigo_de_modelo(leido):
    (articulo,) = leido.articulos

    assert (articulo.ref_interna, articulo.modelo, articulo.familia) == ("CAS-M-NEG", "CAS", "Cascos")


def test_las_fechas_salen_en_la_hora_de_la_tienda(leido):
    por_documento = {m.documento: m.fecha for m in leido.movimientos}

    assert por_documento["ENT/1"] == datetime(2026, 3, 2, 11, 0)  # 10:00 UTC en marzo, antes del cambio: +1
    assert por_documento["TRS/1"] == datetime(2026, 6, 25, 18, 0)  # 16:00 UTC en junio: +2


def test_lee_toda_la_historia_y_no_solo_un_periodo(leido):
    """Para saber si un artículo es nuevo hace falta su primera entrada, aunque sea antigua."""
    assert "ENT/0" in {m.documento for m in leido.movimientos}


def test_sin_tipos_de_canal_las_ventas_salen_sin_canal(leido):
    ventas = [m for m in leido.movimientos if m.documento in ("WEB/1", "TPV/1")]

    assert ventas and all(m.canal is None for m in ventas)


def test_si_las_referencias_no_dan_un_modelo_se_usa_el_numero_de_la_plantilla():
    tablas = {
        **TABLAS_CON_FAMILIA,
        "product.product": [{**TABLAS["product.product"][0], "default_code": "CASCODEMO"}],
    }

    (articulo,) = odoo_adapter.leer_llegadas(LectorFalso(tablas), MADRID).articulos

    assert articulo.modelo == "3"


def test_un_articulo_sin_categoria_queda_sin_familia():
    tablas = {**TABLAS_CON_FAMILIA, "product.template": [{"id": 3, "name": "Casco Demo", "categ_id": False}]}

    (articulo,) = odoo_adapter.leer_llegadas(LectorFalso(tablas), MADRID).articulos

    assert articulo.familia is None


def test_dos_plantillas_con_el_mismo_codigo_no_se_mezclan():
    """Un modelo duplicado en Odoo (CAS en dos plantillas): cada una se queda con su número, no comparten avisos."""
    variante = TABLAS["product.product"][0]
    tablas = {
        **TABLAS_CON_FAMILIA,
        "product.template": [
            {"id": 3, "name": "Casco Demo", "categ_id": 9},
            {"id": 4, "name": "Casco Demo bis", "categ_id": 9},
        ],
        "product.product": [variante, {**variante, "id": 101, "default_code": "CAS-L-NEG", "product_tmpl_id": 4}],
    }

    articulos = odoo_adapter.leer_llegadas(LectorFalso(tablas), MADRID).articulos

    assert sorted(a.modelo for a in articulos) == ["3", "4"]


def test_la_familia_lleva_la_ruta_completa_de_la_categoria():
    """Dos «Cascos» bajo categorías distintas no pueden compartir mínimo."""
    tablas = {**TABLAS_CON_FAMILIA, "product.category": [{"id": 9, "name": "Cascos", "complete_name": "Moto / Cascos"}]}

    (articulo,) = odoo_adapter.leer_llegadas(LectorFalso(tablas), MADRID).articulos

    assert articulo.familia == "Moto / Cascos"
