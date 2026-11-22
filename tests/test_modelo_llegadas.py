"""Capa: evaluación. El modelo de la demo 03 rechaza avisos, respuestas y listas que no pueden ser verdad."""

from datetime import date, datetime, time, timezone

import pytest
from pydantic import ValidationError

from comun.modelo import Articulo
from demos.demo_03_aviso_llegadas.modelo import (
    Aviso,
    Calendario,
    LineaBajada,
    LineaPeticion,
    ListaBajada,
    Respuesta,
    RespuestaTienda,
    TipoAviso,
    VarianteAvisada,
)

LLEGADA = datetime(2026, 11, 20, 8, 15)
RESPUESTA = datetime(2026, 11, 20, 9, 5)


def _variante(ref: str = "CHQ-M-NEG", **cambios) -> VarianteAvisada:
    datos = {
        "ref_interna": ref,
        "talla": "M",
        "color": "Negro",
        "tipo": TipoAviso.REPOSICION,
        "stock_antes": 0,
        "unidades_recibidas": 6,
        "documentos": ("WH/IN/00042",),
        "llegada": LLEGADA,
    }
    return VarianteAvisada(**(datos | cambios))


def _respuesta(**cambios) -> RespuestaTienda:
    datos = {
        "respuesta": Respuesta.LO_PIDO,
        "fecha": RESPUESTA,
        "variantes": ("CHQ-M-NEG",),
        "lineas": (LineaPeticion(ref_interna="CHQ-M-NEG", cantidad=3),),
    }
    return RespuestaTienda(**(datos | cambios))


def _aviso(**cambios) -> Aviso:
    datos = {
        "modelo": "CHQ-TOURING",
        "descripcion": "Chaqueta Touring MotoDemo",
        "familia": "Chaquetas",
        "variantes": (_variante("CHQ-M-NEG"), _variante("CHQ-L-NEG", talla="L")),
        "creado": LLEGADA,
        "actualizado": LLEGADA,
    }
    return Aviso(**(datos | cambios))


# --- Modelo común: la familia es opcional y no cambia las demos 01 y 02


def test_un_articulo_sin_familia_sigue_valiendo():
    articulo = Articulo(ref_interna="CAS-M-NEG", descripcion="Casco", talla="M", color="Negro")

    assert articulo.familia is None


def test_un_articulo_puede_llevar_su_familia():
    articulo = Articulo(ref_interna="CAS-M-NEG", descripcion="Casco", talla="M", color="Negro", familia="Cascos")

    assert articulo.familia == "Cascos"


# --- Variante avisada


def test_una_variante_avisada_guarda_el_stock_de_antes_y_lo_recibido():
    variante = _variante(stock_antes=3, unidades_recibidas=10)

    assert variante.stock_antes == 3
    assert variante.unidades_recibidas == 10


@pytest.mark.parametrize("unidades", [0, -2])
def test_una_variante_avisada_tiene_que_haber_recibido_algo(unidades):
    with pytest.raises(ValidationError):
        _variante(unidades_recibidas=unidades)


def test_una_variante_avisada_cita_al_menos_una_entrada():
    with pytest.raises(ValidationError):
        _variante(documentos=())


def test_el_stock_de_antes_no_admite_nan():
    with pytest.raises(ValidationError):
        _variante(stock_antes=float("nan"))


# --- Respuesta de la tienda


def test_lo_pido_lleva_cantidades_por_variante():
    respuesta = _respuesta()

    assert respuesta.lineas[0].cantidad == 3


def test_lo_pido_sin_cantidades_no_vale():
    with pytest.raises(ValidationError, match="cantidades"):
        _respuesta(lineas=())


@pytest.mark.parametrize("respuesta", [Respuesta.YA_LO_TENGO, Respuesta.NO_LO_QUIERO])
def test_ya_lo_tengo_y_no_lo_quiero_no_piden_nada(respuesta):
    with pytest.raises(ValidationError, match="no pide"):
        _respuesta(respuesta=respuesta)


@pytest.mark.parametrize("respuesta", [Respuesta.YA_LO_TENGO, Respuesta.NO_LO_QUIERO])
def test_ya_lo_tengo_y_no_lo_quiero_valen_sin_lineas(respuesta):
    assert _respuesta(respuesta=respuesta, lineas=()).lineas == ()


@pytest.mark.parametrize("cantidad", [0, -1, 2.5, "2.5", True])
def test_se_piden_unidades_enteras_y_positivas(cantidad):
    with pytest.raises(ValidationError):
        LineaPeticion(ref_interna="CHQ-M-NEG", cantidad=cantidad)


@pytest.mark.parametrize("cantidad", ["3", 3.0])
def test_una_cantidad_tecleada_en_un_formulario_se_acepta(cantidad):
    assert LineaPeticion(ref_interna="CHQ-M-NEG", cantidad=cantidad).cantidad == 3


def test_lo_pido_tiene_que_dar_cantidad_a_cada_variante_que_responde():
    with pytest.raises(ValidationError, match="CHQ-L-NEG"):
        _respuesta(variantes=("CHQ-M-NEG", "CHQ-L-NEG"))


def test_una_respuesta_no_repite_variantes():
    with pytest.raises(ValidationError, match="repite"):
        _respuesta(respuesta=Respuesta.YA_LO_TENGO, variantes=("CHQ-M-NEG", "CHQ-M-NEG"), lineas=())


def test_no_se_pide_una_variante_que_no_se_esta_respondiendo():
    with pytest.raises(ValidationError, match="CHQ-XL-NEG"):
        _respuesta(lineas=(LineaPeticion(ref_interna="CHQ-XL-NEG", cantidad=2),))


def test_no_se_pide_dos_veces_la_misma_variante_en_una_respuesta():
    linea = LineaPeticion(ref_interna="CHQ-M-NEG", cantidad=2)
    with pytest.raises(ValidationError, match="repite"):
        _respuesta(lineas=(linea, linea))


def test_una_respuesta_tiene_que_responder_a_alguna_variante():
    with pytest.raises(ValidationError):
        _respuesta(respuesta=Respuesta.YA_LO_TENGO, variantes=(), lineas=())


def test_las_fechas_con_zona_horaria_se_rechazan():
    with pytest.raises(ValidationError):
        _respuesta(fecha=RESPUESTA.replace(tzinfo=timezone.utc))


# --- Aviso por modelo


def test_un_aviso_nuevo_tiene_todas_sus_variantes_pendientes():
    aviso = _aviso()

    assert aviso.esta_pendiente
    assert [v.ref_interna for v in aviso.pendientes] == ["CHQ-M-NEG", "CHQ-L-NEG"]


def test_tras_responder_una_variante_solo_queda_la_otra():
    aviso = _aviso(respuestas=(_respuesta(),))

    assert [v.ref_interna for v in aviso.pendientes] == ["CHQ-L-NEG"]
    assert aviso.esta_pendiente


def test_con_todas_las_variantes_respondidas_el_aviso_deja_de_estar_pendiente():
    ya_lo_tiene = _respuesta(respuesta=Respuesta.YA_LO_TENGO, variantes=("CHQ-M-NEG", "CHQ-L-NEG"), lineas=())
    aviso = _aviso(respuestas=(ya_lo_tiene,))

    assert aviso.pendientes == ()
    assert not aviso.esta_pendiente


def test_un_aviso_sin_variantes_no_vale():
    with pytest.raises(ValidationError):
        _aviso(variantes=())


def test_un_aviso_no_repite_variantes():
    with pytest.raises(ValidationError, match="repite"):
        _aviso(variantes=(_variante(), _variante()))


def test_un_aviso_no_se_actualiza_antes_de_crearse():
    with pytest.raises(ValidationError, match="actualiz"):
        _aviso(actualizado=datetime(2026, 11, 19, 8, 0))


def test_una_respuesta_no_puede_ser_de_una_variante_que_no_esta_en_el_aviso():
    otra = _respuesta(variantes=("GUA-M-NEG",), lineas=(LineaPeticion(ref_interna="GUA-M-NEG", cantidad=1),))
    with pytest.raises(ValidationError, match="GUA-M-NEG"):
        _aviso(respuestas=(otra,))


def test_una_variante_no_se_responde_dos_veces():
    with pytest.raises(ValidationError, match="dos veces"):
        _aviso(respuestas=(_respuesta(), _respuesta(fecha=datetime(2026, 11, 20, 9, 30))))


def test_una_respuesta_no_puede_ser_anterior_al_aviso():
    with pytest.raises(ValidationError, match="anterior"):
        _aviso(respuestas=(_respuesta(fecha=datetime(2026, 11, 20, 7, 0)),))


def test_una_respuesta_no_puede_ser_anterior_a_la_llegada_de_su_variante():
    tarde = datetime(2026, 11, 20, 13, 0)
    variantes = (_variante("CHQ-M-NEG"), _variante("CHQ-L-NEG", talla="L", llegada=tarde))
    a_la_l = _respuesta(variantes=("CHQ-L-NEG",), lineas=(LineaPeticion(ref_interna="CHQ-L-NEG", cantidad=1),))

    with pytest.raises(ValidationError, match="CHQ-L-NEG"):
        _aviso(variantes=variantes, actualizado=tarde, respuestas=(a_la_l,))


def test_un_aviso_se_crea_con_la_primera_llegada_de_sus_variantes():
    with pytest.raises(ValidationError, match="primera llegada"):
        _aviso(creado=datetime(2026, 11, 20, 8, 0))


def test_un_aviso_no_puede_tener_una_variante_que_llega_despues_de_su_ultima_actualizacion():
    tarde = datetime(2026, 11, 20, 13, 0)
    variantes = (_variante("CHQ-M-NEG"), _variante("CHQ-L-NEG", talla="L", llegada=tarde))

    with pytest.raises(ValidationError, match="actualiz"):
        _aviso(variantes=variantes)


def test_el_aviso_no_cambia_al_responder_sino_que_se_crea_otro():
    aviso = _aviso()
    respondido = aviso.con_respuesta(_respuesta())

    assert aviso.respuestas == ()
    assert len(respondido.respuestas) == 1
    with pytest.raises(ValidationError):
        aviso.modelo = "OTRO"


def test_al_responder_tambien_se_comprueba_la_respuesta():
    aviso = _aviso().con_respuesta(_respuesta())

    with pytest.raises(ValidationError, match="dos veces"):
        aviso.con_respuesta(_respuesta(fecha=datetime(2026, 11, 20, 9, 30)))


def test_un_aviso_con_fecha_con_zona_horaria_se_rechaza():
    with pytest.raises(ValidationError):
        _aviso(creado=LLEGADA.replace(tzinfo=timezone.utc))


def test_una_variante_sin_talla_o_color_no_vale():
    with pytest.raises(ValidationError):
        _variante(talla="")
    with pytest.raises(ValidationError):
        _variante(color="")


# --- Calendario y lista de bajada


def test_el_calendario_cierra_a_las_20_y_a_las_18_la_vispera_de_un_sabado_abierto():
    calendario = Calendario()

    assert calendario.hora_cierre == time(20, 0)
    assert calendario.hora_cierre_vispera_sabado == time(18, 0)


def test_un_sabado_abierto_tiene_que_ser_sabado():
    with pytest.raises(ValidationError, match="sábado"):
        Calendario(sabados_abiertos=frozenset({date(2026, 12, 4)}))


def test_un_dia_no_puede_ser_festivo_y_sabado_abierto_a_la_vez():
    with pytest.raises(ValidationError, match="festivo"):
        Calendario(sabados_abiertos=frozenset({date(2026, 12, 5)}), festivos=frozenset({date(2026, 12, 5)}))


def test_la_vispera_de_un_sabado_abierto_no_puede_cerrar_mas_tarde_que_un_dia_normal():
    with pytest.raises(ValidationError, match="víspera"):
        Calendario(hora_cierre_vispera_sabado=time(21, 0))


def test_las_horas_del_calendario_van_sin_zona_horaria():
    with pytest.raises(ValidationError, match="zona horaria"):
        Calendario(hora_cierre=time(20, 0, tzinfo=timezone.utc))


def _linea_bajada(ref: str = "CHQ-M-NEG", **cambios) -> LineaBajada:
    datos = {"modelo": "CHQ-TOURING", "ref_interna": ref, "talla": "M", "color": "Negro", "cantidad": 3}
    return LineaBajada(**(datos | cambios))


def test_una_lista_de_bajada_es_de_un_dia_y_una_familia():
    lista = ListaBajada(dia=date(2026, 11, 20), familia="Chaquetas", lineas=(_linea_bajada(),))

    assert lista.familia == "Chaquetas"
    assert lista.lineas[0].cantidad == 3


def test_una_lista_de_bajada_puede_estar_vacia():
    assert ListaBajada(dia=date(2026, 11, 20), familia="Chaquetas", lineas=()).lineas == ()


def test_una_lista_de_bajada_no_repite_variantes_porque_la_regla_las_suma():
    with pytest.raises(ValidationError, match="repite"):
        ListaBajada(dia=date(2026, 11, 20), familia="Chaquetas", lineas=(_linea_bajada(), _linea_bajada()))


@pytest.mark.parametrize("cantidad", [0, 1.5])
def test_en_la_lista_de_bajada_van_unidades_enteras_y_positivas(cantidad):
    with pytest.raises(ValidationError):
        _linea_bajada(cantidad=cantidad)
