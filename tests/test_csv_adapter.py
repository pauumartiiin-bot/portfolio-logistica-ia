"""Capa: evaluación. Leer los CSV debe devolver exactamente lo que define el catálogo."""

from comun.adaptadores import csv_adapter
from datos_ficticios import catalogo, exportar_csv


def test_leer_devuelve_el_catalogo_en_el_modelo_comun(tmp_path):
    exportar_csv.exportar(tmp_path)
    datos = csv_adapter.leer(tmp_path)
    assert datos.proveedores == catalogo.proveedores()
    assert datos.articulos == catalogo.articulos()
    assert datos.ubicaciones == catalogo.ubicaciones()
    assert datos.pedidos == catalogo.pedidos()
    assert datos.entradas == catalogo.entradas()
    assert datos.stock == catalogo.stock_final()


def test_el_stock_inicial_se_lee_aparte(tmp_path):
    exportar_csv.exportar(tmp_path)
    assert csv_adapter.leer_stock(tmp_path / "stock_inicial.csv") == catalogo.stock_inicial()


def test_los_csv_del_repositorio_estan_al_dia():
    datos = csv_adapter.leer(exportar_csv.CARPETA_CSV)
    assert datos.articulos == catalogo.articulos()
    assert datos.entradas == catalogo.entradas()
    assert datos.stock == catalogo.stock_final()
