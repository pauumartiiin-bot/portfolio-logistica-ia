"""Capa: evaluación. Test de equivalencia: leer de Odoo da lo mismo que leer los CSV.

Necesita Odoo en marcha con los datos recién cargados (restaurar la copia limpia y lanzar
`datos_ficticios.cargar_odoo`). Si Odoo no responde o falta la clave de lectura, se salta.
"""

import json

import httpx
import pytest

from comun.adaptadores import odoo_adapter
from demos.demo_01_verificacion_entradas import evaluacion

pytestmark = pytest.mark.odoo

# Recepciones que Odoo crea solas y el CSV no recoge: el resto de la entrega parcial y el pedido de la recepción a mano
PENDIENTES_ESPERADAS = {("PC-DEMO-006", (("CAS-M-NEG", 8.0),)), ("PC-DEMO-008", (("PAN-L-GRI", 5.0), ("PAN-M-GRI", 5.0)))}


def _lector() -> odoo_adapter.LectorOdoo:
    """Se salta si falta la configuración o Odoo no está encendido. Una clave caducada o sin permisos es un fallo."""
    try:
        lector = odoo_adapter.LectorOdoo.desde_env()
    except odoo_adapter.ErrorOdoo as error:
        pytest.skip(f"Sin configuración de Odoo: {error}")
    try:
        lector.llamar("res.partner", "search_count", domain=[])
    except httpx.ConnectError as error:
        pytest.skip(f"Odoo no está en marcha: {type(error).__name__}")
    return lector


@pytest.fixture(scope="module")
def fuentes():
    return evaluacion.cargar_datos(), evaluacion.cargar_datos_odoo(_lector())


def _texto(objeto, **opciones) -> str:
    return json.dumps(objeto.model_dump(mode="json", **opciones), sort_keys=True, ensure_ascii=False)


def _ordenados(objetos, **opciones) -> list[str]:
    """Los modelos no se pueden ordenar entre sí; su JSON, sí."""
    return sorted(_texto(o, **opciones) for o in objetos)


def _documentos(documentos) -> list[tuple[str, list[str]]]:
    return sorted((_texto(d, exclude={"lineas"}), _ordenados(d.lineas)) for d in documentos)


def test_proveedores_ubicaciones_y_stock_iguales(fuentes):
    csv, odoo = fuentes
    for atributo in ("proveedores", "ubicaciones", "stock"):
        assert _ordenados(getattr(odoo.erp, atributo)) == _ordenados(getattr(csv.erp, atributo)), atributo


def test_articulos_iguales_salvo_la_clave_de_modelo(fuentes):
    csv, odoo = fuentes

    def sin_modelo(datos):
        return _ordenados(datos.erp.articulos, exclude={"modelo"})

    assert sin_modelo(odoo) == sin_modelo(csv)


def test_las_variantes_se_agrupan_igual_por_modelo(fuentes):
    def grupos(datos):
        por_modelo = {}
        for a in datos.erp.articulos:
            por_modelo.setdefault(a.modelo, set()).add(a.ref_interna)
        return sorted(sorted(g) for g in por_modelo.values())

    csv, odoo = fuentes
    assert grupos(odoo) == grupos(csv)


def test_pedidos_iguales(fuentes):
    csv, odoo = fuentes
    assert _documentos(odoo.erp.pedidos) == _documentos(csv.erp.pedidos)


def test_entradas_del_csv_iguales_y_solo_las_pendientes_conocidas_de_mas(fuentes):
    csv, odoo = fuentes
    numeros = {e.numero for e in csv.erp.entradas}
    assert _documentos(e for e in odoo.erp.entradas if e.numero in numeros) == _documentos(csv.erp.entradas)
    pendientes = {
        (e.pedido_base, tuple(sorted((l.ref_interna, l.cantidad) for l in e.lineas)))
        for e in odoo.erp.entradas
        if e.numero not in numeros
    }
    assert pendientes == PENDIENTES_ESPERADAS


def test_el_stock_de_antes_de_cada_entrada_contabilizada_coincide(fuentes):
    csv, odoo = fuentes
    for entrada in (e for e in csv.erp.entradas if e.estado == "contabilizada"):
        refs = {l.ref_interna for l in entrada.lineas}
        de_odoo = _ordenados(s for s in odoo.stock_antes_por_entrada[entrada.numero] if s.ref_interna in refs)
        del_csv = _ordenados(s for s in csv.stock_inicial if s.ref_interna in refs)
        assert de_odoo == del_csv, entrada.numero


@pytest.mark.parametrize("caso", evaluacion.cargar_casos(), ids=lambda c: f"caso_{c.caso:02d}")
def test_cada_caso_da_el_mismo_resultado_desde_odoo(fuentes, caso):
    csv, odoo = fuentes
    assert evaluacion.verificar(caso, odoo) == evaluacion.verificar(caso, csv)
