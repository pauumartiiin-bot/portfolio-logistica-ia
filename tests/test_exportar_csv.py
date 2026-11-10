"""Capa: evaluación. Comprueba que los CSV contienen lo mismo que el catálogo."""

import csv

from datos_ficticios import catalogo, exportar_csv


def _leer(ruta):
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        return list(csv.DictReader(archivo, delimiter=exportar_csv.SEPARADOR))


def test_crea_todos_los_archivos(tmp_path):
    exportar_csv.exportar(tmp_path)
    assert {r.name for r in tmp_path.iterdir()} == {
        "proveedores.csv",
        "articulos.csv",
        "ubicaciones.csv",
        "pedidos.csv",
        "entradas.csv",
        "stock_inicial.csv",
        "stock_final.csv",
        "casos_entrada.csv",
    }


def test_una_fila_por_articulo_con_tildes_intactas(tmp_path):
    exportar_csv.exportar(tmp_path)
    filas = _leer(tmp_path / "articulos.csv")
    assert len(filas) == len(catalogo.articulos())
    assert any(f["descripcion"] == "Pantalón Demo Asfalto" for f in filas)


def test_una_fila_por_linea_de_pedido_y_de_entrada(tmp_path):
    exportar_csv.exportar(tmp_path)
    assert len(_leer(tmp_path / "pedidos.csv")) == sum(len(p.lineas) for p in catalogo.pedidos())
    assert len(_leer(tmp_path / "entradas.csv")) == sum(len(e.lineas) for e in catalogo.entradas())


def test_la_entrada_sin_pedido_deja_el_pedido_vacio(tmp_path):
    exportar_csv.exportar(tmp_path)
    fila = next(f for f in _leer(tmp_path / "entradas.csv") if f["numero"] == "ENT-DEMO-SP1")
    assert fila["pedido_base"] == ""


def test_las_cantidades_enteras_salen_sin_decimales_y_conservan_el_signo(tmp_path):
    exportar_csv.exportar(tmp_path)
    fila = next(f for f in _leer(tmp_path / "stock_inicial.csv") if f["ref_interna"] == "IMP-L-NEG")
    assert fila["cantidad"] == "-3"


def test_exportar_dos_veces_da_el_mismo_contenido(tmp_path):
    primera, segunda = tmp_path / "a", tmp_path / "b"
    exportar_csv.exportar(primera)
    exportar_csv.exportar(segunda)
    assert (primera / "stock_final.csv").read_bytes() == (segunda / "stock_final.csv").read_bytes()
