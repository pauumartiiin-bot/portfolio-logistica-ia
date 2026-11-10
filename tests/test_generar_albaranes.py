"""Capa: evaluación. Los albaranes generados contienen los datos de su caso, en texto y en PDF."""

import pdfplumber
import pytest

from demos.demo_01_verificacion_entradas import evaluacion, generar_albaranes

CASOS = [(c, False) for c in evaluacion.cargar_casos() if c.albaran]
RESERVADOS = [(c, True) for c in evaluacion.cargar_casos(evaluacion.CARPETA_RESERVADOS)]


def test_hay_15_casos_con_albaran_y_4_reservados():
    assert len(CASOS) == 15
    assert [c.caso for c, _ in RESERVADOS] == [101, 102, 103, 104]


@pytest.mark.parametrize("caso,reservado", CASOS + RESERVADOS, ids=lambda x: str(getattr(x, "caso", "")))
def test_el_texto_lleva_cada_dato_conocido_y_nunca_la_cantidad_dudosa(caso, reservado):
    texto = "\n".join(generar_albaranes.lineas_de_texto(caso, reservado))
    assert caso.albaran.numero in texto
    for linea in caso.albaran.lineas:
        for dato in (linea.ref_proveedor, linea.ean):
            assert dato is None or dato in texto
        if linea.cantidad is None:
            assert generar_albaranes.CANTIDAD_ILEGIBLE in texto


def test_el_pdf_se_lee_con_pdfplumber(tmp_path):
    caso = CASOS[0][0]
    lineas = generar_albaranes.lineas_de_texto(caso, False)
    ruta = tmp_path / "albaran.pdf"
    generar_albaranes.escribir_pdf(lineas, ruta)
    with pdfplumber.open(ruta) as pdf:
        texto = "\n".join(pagina.extract_text() for pagina in pdf.pages)
    assert caso.albaran.numero in texto
    assert all(l.ref_proveedor in texto for l in caso.albaran.lineas)
