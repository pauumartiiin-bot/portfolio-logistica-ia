"""Capa: evaluación. Los CSV de la demo 03 se leen de vuelta idénticos al escenario."""

import csv
from pathlib import Path

import pytest

from comun.adaptadores import csv_adapter
from datos_ficticios.llegadas import escenario, exportar_csv

ARCHIVOS = (
    "proveedores.csv",
    "articulos.csv",
    "ubicaciones.csv",
    "movimientos.csv",
    "stock.csv",
    "familias.csv",
    "herramienta.csv",
    "calendario.csv",
    "respuestas.csv",
    "avisos_esperados.csv",
    "bajadas_esperadas.csv",
    "contador_esperado.csv",
    "casos.csv",
)
CSV_DE_LA_DEMO_01 = Path(__file__).parents[1] / "datos_ficticios" / "csv"


def _filas(ruta: Path) -> list[dict[str, str]]:
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        return list(csv.DictReader(archivo, delimiter=";"))


def test_se_exportan_todos_los_archivos(tmp_path):
    exportar_csv.exportar(tmp_path)

    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(ARCHIVOS)


def test_los_datos_del_erp_se_leen_como_el_escenario(tmp_path):
    exportar_csv.exportar(tmp_path)

    datos = csv_adapter.leer_llegadas(tmp_path)

    assert datos.proveedores == escenario.proveedores()
    assert datos.articulos == escenario.articulos()
    assert datos.ubicaciones == escenario.ubicaciones()
    assert datos.stock == escenario.stock_actual()
    assert datos.movimientos == escenario.movimientos()


def test_la_familia_de_cada_articulo_llega_desde_el_csv(tmp_path):
    exportar_csv.exportar(tmp_path)

    articulos = csv_adapter.leer_articulos(tmp_path / "articulos.csv")

    assert {a.ref_interna: a.familia for a in articulos}["CIR-M-NEG"] == "Cascos"
    assert all(a.familia for a in articulos)


def test_un_csv_sin_columna_de_familia_se_sigue_leyendo():
    """Los CSV de la demo 01 no tienen familia: tienen que seguir valiendo, con la familia vacía."""
    articulos = csv_adapter.leer_articulos(CSV_DE_LA_DEMO_01 / "articulos.csv")

    assert articulos
    assert all(a.familia is None for a in articulos)


def test_los_minimos_y_el_calendario_se_exportan(tmp_path):
    exportar_csv.exportar(tmp_path)

    minimos = {f["familia"]: int(f["minimo"]) for f in _filas(tmp_path / "familias.csv")}
    calendario = [(f["fecha"], f["tipo"]) for f in _filas(tmp_path / "calendario.csv")]

    assert minimos == escenario.MINIMOS_POR_FAMILIA
    assert calendario == [
        ("2026-11-07", "sabado_abierto"),
        ("2026-12-05", "sabado_abierto"),
        ("2026-12-08", "festivo"),
        ("2026-12-25", "festivo"),
    ]


def test_cada_respuesta_sale_con_una_fila_por_variante(tmp_path):
    exportar_csv.exportar(tmp_path)

    filas = _filas(tmp_path / "respuestas.csv")

    assert len(filas) == sum(len(r.variantes) for _, r in escenario.respuestas())
    assert {f["respuesta"] for f in filas} == {"lo_pido", "ya_lo_tengo", "no_lo_quiero"}
    assert all(f["cantidad"] == "" for f in filas if f["respuesta"] != "lo_pido")
    assert all(int(f["cantidad"]) > 0 for f in filas if f["respuesta"] == "lo_pido")


def test_lo_esperado_sale_con_una_fila_por_variante(tmp_path):
    exportar_csv.exportar(tmp_path)

    avisos = _filas(tmp_path / "avisos_esperados.csv")
    bajadas = _filas(tmp_path / "bajadas_esperadas.csv")

    assert len(avisos) == sum(len(a.variantes) for a in escenario.avisos_esperados())
    assert len(bajadas) == sum(len(l.lineas) for l in escenario.bajadas_esperadas())
    assert len(_filas(tmp_path / "casos.csv")) == 14
    contador = {f["momento"]: int(f["pendientes"]) for f in _filas(tmp_path / "contador_esperado.csv")}
    assert contador["2026-11-20 12:00:00"] == 0
    assert len(contador) == len(escenario.contador_esperado())


@pytest.mark.parametrize("archivo", ARCHIVOS)
def test_los_csv_del_repositorio_son_los_que_salen_ahora(archivo, tmp_path):
    """Texto idéntico: si el escenario cambia, hay que volver a exportar antes de subirlo."""
    exportar_csv.exportar(tmp_path)

    assert (tmp_path / archivo).read_text(encoding="utf-8-sig") == (exportar_csv.CARPETA_CSV / archivo).read_text(
        encoding="utf-8-sig"
    )
