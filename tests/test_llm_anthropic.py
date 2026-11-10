"""Capa: evaluación. Proveedor de Anthropic probado sin red ni SDK, con un cliente simulado."""

import json
from types import SimpleNamespace

import pytest

from comun.llm import ErrorLLM, ProveedorAnthropic

ESQUEMA = {"type": "object", "properties": {"x": {"type": "integer"}}, "required": ["x"], "additionalProperties": False}


class MensajesFalsos:
    def __init__(self, respuesta):
        self.respuesta = respuesta
        self.peticiones = []

    def create(self, **peticion):
        self.peticiones.append(peticion)
        return self.respuesta


def _respuesta(texto, stop_reason="end_turn", entrada=1_000_000, salida=1_000_000):
    return SimpleNamespace(
        content=[SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text=texto)],
        stop_reason=stop_reason,
        usage=SimpleNamespace(input_tokens=entrada, output_tokens=salida),
    )


def _proveedor(respuesta):
    mensajes = MensajesFalsos(respuesta)
    return ProveedorAnthropic(cliente=SimpleNamespace(messages=mensajes)), mensajes


def test_pide_el_esquema_en_output_config_sin_temperatura_y_lee_el_json():
    proveedor, mensajes = _proveedor(_respuesta(json.dumps({"x": 5})))
    respuesta = proveedor.completar_json("sistema", "usuario", "prueba", ESQUEMA)
    peticion = mensajes.peticiones[0]
    assert respuesta.datos == {"x": 5}
    assert peticion["model"] == "claude-haiku-5-5"
    assert peticion["output_config"]["format"] == {"type": "json_schema", "schema": ESQUEMA}
    assert "temperature" not in peticion
    assert peticion["system"] == "sistema"


def test_calcula_el_coste_con_el_precio_de_haiku_5_5():
    proveedor, _ = _proveedor(_respuesta(json.dumps({"x": 1})))
    assert proveedor.completar_json("s", "u", "p", ESQUEMA).uso.coste_usd == pytest.approx(0.10 + 0.50)


def test_un_rechazo_es_un_error_controlado():
    proveedor, _ = _proveedor(_respuesta("", stop_reason="refusal"))
    with pytest.raises(ErrorLLM, match="refusal"):
        proveedor.completar_json("s", "u", "p", ESQUEMA)


def test_una_respuesta_cortada_es_un_error_controlado():
    proveedor, _ = _proveedor(_respuesta('{"x": ', stop_reason="max_tokens"))
    with pytest.raises(ErrorLLM, match="max_tokens"):
        proveedor.completar_json("s", "u", "p", ESQUEMA)


def test_un_modelo_sin_precio_conocido_no_se_acepta():
    with pytest.raises(ValueError):
        ProveedorAnthropic(cliente=SimpleNamespace(messages=None), modelo="claude-inventado")
