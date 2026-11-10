"""Capa: evaluación. Cliente de LLM probado sin red: respuestas simuladas con httpx.MockTransport."""

import json

import httpx
import pytest

from comun.llm import ErrorLLM, ProveedorGroq

ESQUEMA = {"type": "object", "properties": {"x": {"type": "integer"}}, "required": ["x"], "additionalProperties": False}


def _respuesta_ok(contenido: dict, entrada: int = 1000, salida: int = 500) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "choices": [{"message": {"content": json.dumps(contenido)}}],
            "usage": {"prompt_tokens": entrada, "completion_tokens": salida},
        },
    )


def _proveedor(manejador, esperas=None) -> ProveedorGroq:
    http = httpx.Client(transport=httpx.MockTransport(manejador), base_url="https://api.groq.com")
    return ProveedorGroq(
        clave="clave-de-prueba",
        modelo="openai/gpt-oss-120b",
        http=http,
        esperar=(esperas.append if esperas is not None else lambda _: None),
    )


def test_envia_temperatura_0_y_esquema_estricto_y_devuelve_el_json():
    enviados = []

    def manejador(peticion):
        enviados.append(json.loads(peticion.content))
        return _respuesta_ok({"x": 7})

    respuesta = _proveedor(manejador).completar_json("sistema", "usuario", "prueba", ESQUEMA)
    cuerpo = enviados[0]
    assert respuesta.datos == {"x": 7}
    assert cuerpo["temperature"] == 0
    assert cuerpo["response_format"]["json_schema"]["strict"] is True
    assert cuerpo["response_format"]["json_schema"]["schema"] == ESQUEMA


def test_calcula_el_coste_con_los_tokens_reales():
    respuesta = _proveedor(lambda _: _respuesta_ok({"x": 1}, entrada=1_000_000, salida=1_000_000)).completar_json(
        "s", "u", "p", ESQUEMA
    )
    assert respuesta.uso.tokens_entrada == 1_000_000
    assert respuesta.uso.coste_usd == pytest.approx(0.15 + 0.60)


def test_reintenta_tras_un_429_esperando_lo_que_pide_groq():
    llamadas, esperas = [], []

    def manejador(_):
        llamadas.append(1)
        if len(llamadas) == 1:
            return httpx.Response(429, headers={"retry-after": "3"}, json={"error": {"message": "límite"}})
        return _respuesta_ok({"x": 2})

    respuesta = _proveedor(manejador, esperas).completar_json("s", "u", "p", ESQUEMA)
    assert respuesta.datos == {"x": 2}
    assert esperas == [3.0]


def test_una_espera_enorme_o_con_formato_de_fecha_se_limita():
    llamadas, esperas = [], []

    def manejador(_):
        llamadas.append(1)
        cabecera = {1: "3600", 2: "Wed, 21 Oct 2026 07:28:00 GMT"}.get(len(llamadas))
        if cabecera:
            return httpx.Response(429, headers={"retry-after": cabecera}, json={})
        return _respuesta_ok({"x": 4})

    _proveedor(manejador, esperas).completar_json("s", "u", "p", ESQUEMA)
    assert esperas == [60.0, 5.0]


def test_un_error_que_no_es_temporal_no_se_reintenta_ni_muestra_la_clave():
    llamadas = []

    def manejador(_):
        llamadas.append(1)
        return httpx.Response(400, json={"error": {"message": "esquema no válido"}})

    with pytest.raises(ErrorLLM) as error:
        _proveedor(manejador).completar_json("s", "u", "p", ESQUEMA)
    assert len(llamadas) == 1
    assert "esquema no válido" in str(error.value)
    assert "clave-de-prueba" not in str(error.value)


def test_reintenta_si_se_corta_la_conexion():
    llamadas = []

    def manejador(peticion):
        llamadas.append(1)
        if len(llamadas) == 1:
            raise httpx.ConnectError("conexión cortada", request=peticion)
        return _respuesta_ok({"x": 3})

    assert _proveedor(manejador).completar_json("s", "u", "p", ESQUEMA).datos == {"x": 3}


def test_si_la_conexion_no_vuelve_es_un_error_controlado():
    def manejador(peticion):
        raise httpx.ConnectError("conexión cortada", request=peticion)

    with pytest.raises(ErrorLLM, match="conexión"):
        _proveedor(manejador).completar_json("s", "u", "p", ESQUEMA)


def test_se_rinde_tras_los_reintentos():
    with pytest.raises(ErrorLLM):
        _proveedor(lambda _: httpx.Response(503, json={})).completar_json("s", "u", "p", ESQUEMA)


def test_una_respuesta_que_no_es_json_es_un_error():
    def manejador(_):
        return httpx.Response(200, json={"choices": [{"message": {"content": "no es json"}}], "usage": {}})

    with pytest.raises(ErrorLLM):
        _proveedor(manejador).completar_json("s", "u", "p", ESQUEMA)
