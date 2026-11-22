"""Capa: evaluación. Lo que la herramienta lee de CSV y no es del ERP: mínimos, calendario, puesta en marcha y respuestas."""

import pytest

from datos_ficticios.llegadas import escenario, exportar_csv
from demos.demo_03_aviso_llegadas import configuracion


@pytest.fixture
def carpeta(tmp_path):
    exportar_csv.exportar(tmp_path)
    return tmp_path


def test_se_leen_como_el_escenario(carpeta):
    leida = configuracion.leer(carpeta)

    assert leida.minimos == escenario.MINIMOS_POR_FAMILIA
    assert leida.calendario == escenario.calendario()
    assert leida.puesta_en_marcha == escenario.PUESTA_EN_MARCHA
    assert configuracion.leer_respuestas(carpeta / "respuestas.csv") == escenario.respuestas()


def test_un_tipo_de_dia_desconocido_en_el_calendario_se_rechaza(carpeta):
    (carpeta / "calendario.csv").write_text("fecha;tipo\n2026-12-24;vispera\n", encoding="utf-8")

    with pytest.raises(ValueError, match="vispera"):
        configuracion.leer(carpeta)


def test_un_minimo_que_no_es_un_numero_entero_se_rechaza(carpeta):
    (carpeta / "familias.csv").write_text("familia;minimo\nCascos;dos\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Cascos"):
        configuracion.leer(carpeta)


def test_lo_pido_sin_cantidad_en_el_csv_se_rechaza(carpeta):
    (carpeta / "respuestas.csv").write_text(
        "fecha;modelo;respuesta;ref_interna;cantidad\n2026-11-16 10:00:00;CIR;lo_pido;CIR-M-NEG;\n", encoding="utf-8"
    )

    with pytest.raises(ValueError):
        configuracion.leer_respuestas(carpeta / "respuestas.csv")


def test_dos_respuestas_seguidas_iguales_de_otro_modelo_no_se_mezclan(carpeta):
    (carpeta / "respuestas.csv").write_text(
        "fecha;modelo;respuesta;ref_interna;cantidad\n"
        "2026-11-16 10:00:00;CIR;ya_lo_tengo;CIR-M-NEG;\n"
        "2026-11-16 10:00:00;CJA;ya_lo_tengo;CJA-S-BLA;\n",
        encoding="utf-8",
    )

    leidas = configuracion.leer_respuestas(carpeta / "respuestas.csv")

    assert [(m, r.variantes) for m, r in leidas] == [("CIR", ("CIR-M-NEG",)), ("CJA", ("CJA-S-BLA",))]
