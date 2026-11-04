"""Capa: evaluación. La comparación del verificador no debe dejar pasar diferencias, tampoco duplicados."""

from datos_ficticios.verificar_carga import informar


def test_iguales_en_otro_orden_es_correcto():
    assert informar("prueba", [("a", 1), ("b", 2)], [("b", 2), ("a", 1)]) is True


def test_una_fila_distinta_es_fallo():
    assert informar("prueba", [("a", 1)], [("a", 2)]) is False


def test_una_fila_duplicada_en_odoo_es_fallo(capsys):
    assert informar("prueba", [("a", 1)], [("a", 1), ("a", 1)]) is False
    assert "sobra en Odoo" in capsys.readouterr().out


def test_una_fila_que_falta_en_odoo_es_fallo(capsys):
    assert informar("prueba", [("a", 1), ("b", 2)], [("a", 1)]) is False
    assert "falta en Odoo" in capsys.readouterr().out
