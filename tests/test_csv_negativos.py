"""Capa: evaluación. Los CSV de la demo 02 se leen de vuelta idénticos al escenario."""

import pytest

from comun.adaptadores import csv_adapter
from datos_ficticios.exportar_csv import formatear_cantidad
from datos_ficticios.negativos import escenario, exportar_csv

ARCHIVOS = (
    "proveedores.csv",
    "articulos.csv",
    "ubicaciones.csv",
    "movimientos.csv",
    "stock.csv",
    "hojas_negativos.csv",
    "recuentos.csv",
    "casos.csv",
)


def test_se_exportan_todos_los_archivos(tmp_path):
    exportar_csv.exportar(tmp_path)

    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(ARCHIVOS)


def test_los_datos_del_erp_se_leen_como_el_escenario(tmp_path):
    exportar_csv.exportar(tmp_path)

    datos = csv_adapter.leer_negativos(tmp_path)

    assert datos.proveedores == escenario.proveedores()
    assert datos.articulos == escenario.articulos()
    assert datos.ubicaciones == escenario.ubicaciones()
    assert datos.stock == escenario.stock_actual()
    assert datos.movimientos == escenario.movimientos_del_periodo()
    assert datos.pedidos == ()
    assert datos.entradas == ()


def test_la_exportacion_no_trae_nada_anterior_al_periodo(tmp_path):
    exportar_csv.exportar(tmp_path)

    movimientos = csv_adapter.leer_movimientos(tmp_path / "movimientos.csv")

    assert min(m.fecha for m in movimientos) >= escenario.PERIODO_DESDE
    assert len(movimientos) < len(escenario.movimientos())


def test_las_hojas_y_los_recuentos_se_leen_como_el_escenario(tmp_path):
    exportar_csv.exportar(tmp_path)

    assert csv_adapter.leer_hojas_negativos(tmp_path / "hojas_negativos.csv") == escenario.hojas()
    assert csv_adapter.leer_recuentos(tmp_path / "recuentos.csv") == escenario.recuentos()


@pytest.mark.parametrize("archivo", ARCHIVOS)
def test_los_csv_del_repositorio_son_los_que_salen_ahora(archivo, tmp_path):
    """Texto idéntico: los del repositorio se generaron en otro proceso, así que también prueba que no hay azar.

    Se compara como texto porque Git en Windows puede cambiar los saltos de línea al descargar.
    """
    exportar_csv.exportar(tmp_path)

    recien_exportado = (tmp_path / archivo).read_text(encoding="utf-8-sig")
    assert recien_exportado == (exportar_csv.CARPETA_CSV / archivo).read_text(encoding="utf-8-sig")


@pytest.mark.parametrize(
    ("valor", "texto"),
    [(7, "7"), (-7.0, "-7"), (0.1234567, "0.1234567"), (1234567.0, "1234567"), (-0.0, "0"), (2.5, "2.5")],
)
def test_las_cantidades_se_escriben_sin_perder_precision(valor, texto):
    assert formatear_cantidad(valor) == texto
    assert float(formatear_cantidad(valor)) == valor


def test_una_hoja_con_dos_fechas_de_exportacion_se_rechaza(tmp_path):
    exportar_csv.exportar(tmp_path)
    ruta = tmp_path / "hojas_negativos.csv"
    texto = ruta.read_text(encoding="utf-8-sig")
    ruta.write_text(texto.replace("2026-11-02 09:00:00", "2026-11-03 09:00:00", 1), encoding="utf-8")

    with pytest.raises(ValueError, match="fecha_exportacion"):
        csv_adapter.leer_hojas_negativos(ruta)


def test_un_movimiento_sin_canal_ni_documento_base_se_lee_como_vacio(tmp_path):
    exportar_csv.exportar(tmp_path)

    movimientos = csv_adapter.leer_movimientos(tmp_path / "movimientos.csv")
    traspaso = next(m for m in movimientos if m.documento.startswith("TRS/"))

    assert traspaso.canal is None
    assert traspaso.documento_base is None
