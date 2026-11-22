"""Capa: evaluación. El registro SQLite de la PDA guarda y devuelve exactamente lo que se le da."""

import sqlite3
from datetime import date, datetime

from app_pda.registro import Registro
from demos.demo_03_aviso_llegadas.modelo import LineaPeticion, Respuesta, RespuestaTienda

LUNES = datetime(2026, 11, 16, 10, 30)


def _pide(*lineas: tuple[str, int], fecha: datetime = LUNES) -> RespuestaTienda:
    return RespuestaTienda(
        respuesta=Respuesta.LO_PIDO,
        fecha=fecha,
        variantes=tuple(r for r, _ in lineas),
        lineas=tuple(LineaPeticion(ref_interna=r, cantidad=c) for r, c in lineas),
    )


def test_una_base_nueva_empieza_vacia(tmp_path):
    registro = Registro(tmp_path / "datos" / "pda.sqlite3")

    assert registro.respuestas() == ()
    assert registro.bajadas_marcadas() == {}
    assert registro.leer_ajuste("reloj") is None


def test_las_respuestas_vuelven_iguales_y_en_orden_de_hora(tmp_path):
    registro = Registro(tmp_path / "pda.sqlite3")
    tarde = _pide(("CIR-M-NEG", 1), ("CIR-S-NEG", 2), fecha=datetime(2026, 11, 16, 18))
    pronto = RespuestaTienda(respuesta=Respuesta.YA_LO_TENGO, fecha=LUNES, variantes=("PTR-S-NEG", "PTR-M-NEG"))

    registro.guardar_respuesta("CIR", tarde)
    registro.guardar_respuesta("PTR", pronto)

    assert registro.respuestas() == (("PTR", pronto), ("CIR", tarde))


def test_lo_guardado_sigue_ahi_al_abrir_la_base_otra_vez(tmp_path):
    Registro(tmp_path / "pda.sqlite3").guardar_respuesta("CIR", _pide(("CIR-M-NEG", 1)))

    assert len(Registro(tmp_path / "pda.sqlite3").respuestas()) == 1


def test_un_texto_con_comillas_se_guarda_tal_cual_y_no_rompe_la_consulta(tmp_path):
    """Las consultas van con parámetros: un dato nunca se ejecuta como SQL."""
    registro = Registro(tmp_path / "pda.sqlite3")
    raro = "X'); DROP TABLE respuestas; --"

    registro.guardar_respuesta(raro, _pide(("CIR-M-NEG", 1)))

    assert registro.respuestas()[0][0] == raro


def test_si_falla_a_medias_no_queda_una_respuesta_sin_sus_lineas(tmp_path, monkeypatch):
    registro = Registro(tmp_path / "pda.sqlite3")
    original = registro._insertar_lineas

    def falla(*args):
        original(*args)
        raise sqlite3.OperationalError("disco lleno")

    monkeypatch.setattr(registro, "_insertar_lineas", falla)
    try:
        registro.guardar_respuesta("CIR", _pide(("CIR-M-NEG", 1)))
    except sqlite3.OperationalError:
        pass

    assert registro.respuestas() == ()


def test_las_bajadas_marcadas_y_los_ajustes_se_guardan(tmp_path):
    registro = Registro(tmp_path / "pda.sqlite3")

    registro.marcar_bajada(date(2026, 11, 16), "Chaquetas", datetime(2026, 11, 17, 10, 15))
    registro.guardar_ajuste("reloj", "2026-11-16T08:45:00")

    assert registro.bajadas_marcadas() == {(date(2026, 11, 16), "Chaquetas"): datetime(2026, 11, 17, 10, 15)}
    assert registro.leer_ajuste("reloj") == "2026-11-16T08:45:00"


def test_reiniciar_borra_respuestas_bajadas_y_ajustes(tmp_path):
    registro = Registro(tmp_path / "pda.sqlite3")
    registro.guardar_respuesta("CIR", _pide(("CIR-M-NEG", 1)))
    registro.marcar_bajada(date(2026, 11, 16), "Cascos", LUNES)
    registro.guardar_ajuste("reloj", "x")

    registro.reiniciar()

    assert (registro.respuestas(), registro.bajadas_marcadas(), registro.leer_ajuste("reloj")) == ((), {}, None)
