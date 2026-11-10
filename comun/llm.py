"""Capa: IA/prompting (conexión con el proveedor). Interfaz única de LLM con proveedor intercambiable.

La lógica pide «este JSON con este esquema» y recibe el JSON, los tokens, el tiempo y el coste. Cambiar de
proveedor (Groq, Anthropic…) solo exige otra clase con el mismo método `completar_json`.
Temperatura 0 y salida forzada a un esquema JSON: la validación final la hace pydantic en quien llama.
"""

import json
import os
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

import httpx
from dotenv import load_dotenv

RAIZ_DEL_REPOSITORIO = Path(__file__).parents[1]

# Dólares por millón de tokens (entrada, salida), según la página de modelos de Groq, consultada el 2026-11-10
PRECIOS_GROQ_USD = {
    "openai/gpt-oss-120b": (0.15, 0.60),
    "openai/gpt-oss-20b": (0.075, 0.30),
}
MODELO_GROQ_POR_DEFECTO = "openai/gpt-oss-120b"
# Dólares por millón de tokens (entrada, salida), según la documentación de Anthropic con fecha 2026-10-06.
# Haiku 5.5: precio para peticiones de hasta 100.000 tokens, de sobra para un albarán
PRECIOS_ANTHROPIC_USD = {"claude-haiku-5-5": (0.10, 0.50)}
MODELO_ANTHROPIC_POR_DEFECTO = "claude-haiku-5-5"
MAXIMO_TOKENS_SALIDA = 16000
ESTADOS_TEMPORALES = (429, 500, 502, 503, 504)
REINTENTOS = 3
ESPERA_POR_DEFECTO_SEGUNDOS = 5.0
ESPERA_MAXIMA_SEGUNDOS = 60.0
SEGUNDOS_DE_ESPERA_HTTP = 120


class ErrorLLM(Exception):
    """Error del proveedor o respuesta inservible. Nunca incluye la clave."""


@dataclass(frozen=True)
class Uso:
    tokens_entrada: int
    tokens_salida: int
    segundos: float
    coste_usd: float


@dataclass(frozen=True)
class RespuestaLLM:
    datos: dict[str, Any]
    uso: Uso
    modelo: str


class ProveedorLLM(Protocol):
    def completar_json(self, sistema: str, usuario: str, nombre_esquema: str, esquema: dict) -> RespuestaLLM: ...


def _mensaje_de_error(respuesta: httpx.Response) -> str:
    try:
        return str(respuesta.json().get("error", {}).get("message", ""))[:300]
    except ValueError:
        return ""


def _segundos_de_espera(respuesta: httpx.Response) -> float:
    """Lo que pide `retry-after`, con un máximo; si no es un número de segundos, la espera por defecto."""
    try:
        return min(float(respuesta.headers.get("retry-after", ESPERA_POR_DEFECTO_SEGUNDOS)), ESPERA_MAXIMA_SEGUNDOS)
    except ValueError:
        return ESPERA_POR_DEFECTO_SEGUNDOS


class ProveedorGroq:
    """Groq por su API compatible con OpenAI: POST /openai/v1/chat/completions."""

    def __init__(
        self,
        clave: str,
        modelo: str = MODELO_GROQ_POR_DEFECTO,
        http: httpx.Client | None = None,
        esperar: Callable[[float], None] = time.sleep,
        esfuerzo_razonamiento: str | None = None,
    ) -> None:
        if modelo not in PRECIOS_GROQ_USD:
            raise ValueError(f"Modelo sin precio conocido: {modelo}")
        self.modelo = modelo
        self._esperar = esperar
        self._esfuerzo = esfuerzo_razonamiento
        self._http = http or httpx.Client(base_url="https://api.groq.com", timeout=SEGUNDOS_DE_ESPERA_HTTP)
        self._cabeceras = {"Authorization": f"Bearer {clave}"}

    @classmethod
    def desde_env(cls, modelo: str = MODELO_GROQ_POR_DEFECTO, **opciones: Any) -> "ProveedorGroq":
        load_dotenv(RAIZ_DEL_REPOSITORIO / ".env")
        clave = os.getenv("GROQ_API_KEY", "").strip()
        if not clave:
            raise ErrorLLM("Falta GROQ_API_KEY en .env")
        return cls(clave, modelo, **opciones)

    def _coste(self, entrada: int, salida: int) -> float:
        precio_entrada, precio_salida = PRECIOS_GROQ_USD[self.modelo]
        return (entrada * precio_entrada + salida * precio_salida) / 1_000_000

    def _enviar(self, cuerpo: dict) -> httpx.Response:
        """Reintenta los errores temporales: límite de uso, fallo del servidor o conexión cortada."""
        for intento in range(REINTENTOS + 1):
            ultimo = intento == REINTENTOS
            try:
                respuesta = self._http.post("/openai/v1/chat/completions", json=cuerpo, headers=self._cabeceras)
            except httpx.TransportError as error:
                if ultimo:
                    raise ErrorLLM(f"Sin conexión con Groq tras {REINTENTOS + 1} intentos ({type(error).__name__})") from error
                self._esperar(ESPERA_POR_DEFECTO_SEGUNDOS)
                continue
            if respuesta.status_code not in ESTADOS_TEMPORALES or ultimo:
                return respuesta
            self._esperar(_segundos_de_espera(respuesta))
        raise ErrorLLM("Groq no respondió")

    def completar_json(self, sistema: str, usuario: str, nombre_esquema: str, esquema: dict) -> RespuestaLLM:
        cuerpo = {
            "model": self.modelo,
            "temperature": 0,
            "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": usuario}],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": nombre_esquema, "strict": True, "schema": esquema},
            },
        }
        if self._esfuerzo:
            cuerpo["reasoning_effort"] = self._esfuerzo
        inicio = time.perf_counter()
        respuesta = self._enviar(cuerpo)
        segundos = time.perf_counter() - inicio
        if respuesta.status_code != 200:
            raise ErrorLLM(f"Groq HTTP {respuesta.status_code}: {_mensaje_de_error(respuesta)}")
        cuerpo_respuesta = respuesta.json()
        try:
            datos = json.loads(cuerpo_respuesta["choices"][0]["message"]["content"])
        except (KeyError, IndexError, TypeError, ValueError) as error:
            raise ErrorLLM(f"Respuesta sin JSON válido ({type(error).__name__})") from error
        uso = cuerpo_respuesta.get("usage", {})
        entrada, salida = int(uso.get("prompt_tokens", 0)), int(uso.get("completion_tokens", 0))
        return RespuestaLLM(
            datos=datos,
            uso=Uso(tokens_entrada=entrada, tokens_salida=salida, segundos=segundos, coste_usd=self._coste(entrada, salida)),
            modelo=self.modelo,
        )


class ProveedorAnthropic:
    """Claude por el SDK oficial `anthropic`, con la salida forzada a un esquema JSON (`output_config.format`).

    Diferencia con Groq: Claude Haiku 5.5 no admite fijar la temperatura (la API devuelve error), así que no se
    envía. Siempre razona antes de responder; ese razonamiento se cobra como salida y entra en el coste.
    """

    def __init__(self, cliente: Any, modelo: str = MODELO_ANTHROPIC_POR_DEFECTO, esfuerzo: str | None = None) -> None:
        if modelo not in PRECIOS_ANTHROPIC_USD:
            raise ValueError(f"Modelo sin precio conocido: {modelo}")
        self.modelo = modelo
        self._cliente = cliente
        self._esfuerzo = esfuerzo

    @classmethod
    def desde_env(cls, modelo: str = MODELO_ANTHROPIC_POR_DEFECTO, **opciones: Any) -> "ProveedorAnthropic":
        import anthropic

        load_dotenv(RAIZ_DEL_REPOSITORIO / ".env")
        if not os.getenv("ANTHROPIC_API_KEY", "").strip():
            raise ErrorLLM("Falta ANTHROPIC_API_KEY en .env")
        return cls(anthropic.Anthropic(), modelo, **opciones)

    def _coste(self, entrada: int, salida: int) -> float:
        precio_entrada, precio_salida = PRECIOS_ANTHROPIC_USD[self.modelo]
        return (entrada * precio_entrada + salida * precio_salida) / 1_000_000

    def completar_json(self, sistema: str, usuario: str, nombre_esquema: str, esquema: dict) -> RespuestaLLM:
        configuracion: dict[str, Any] = {"format": {"type": "json_schema", "schema": esquema}}
        if self._esfuerzo:
            configuracion["effort"] = self._esfuerzo
        try:
            import anthropic

            errores_api: tuple[type[Exception], ...] = (anthropic.APIError,)
        except ImportError:
            errores_api = ()
        inicio = time.perf_counter()
        try:
            respuesta = self._cliente.messages.create(
                model=self.modelo,
                max_tokens=MAXIMO_TOKENS_SALIDA,
                system=sistema,
                messages=[{"role": "user", "content": usuario}],
                output_config=configuracion,
            )
        except errores_api as error:
            raise ErrorLLM(f"Anthropic: {type(error).__name__}") from error
        segundos = time.perf_counter() - inicio
        if respuesta.stop_reason in ("refusal", "max_tokens"):
            raise ErrorLLM(f"Anthropic terminó con stop_reason={respuesta.stop_reason}")
        texto = next((b.text for b in respuesta.content if b.type == "text"), "")
        try:
            datos = json.loads(texto)
        except ValueError as error:
            raise ErrorLLM("Respuesta sin JSON válido") from error
        entrada, salida = respuesta.usage.input_tokens, respuesta.usage.output_tokens
        return RespuestaLLM(
            datos=datos,
            uso=Uso(tokens_entrada=entrada, tokens_salida=salida, segundos=segundos, coste_usd=self._coste(entrada, salida)),
            modelo=self.modelo,
        )
