"""Capa: integración. Cliente mínimo de la API JSON-2 para el generador de datos ficticios.

Solo acepta el Odoo de prácticas en este equipo: el generador escribe y no debe poder llegar a otro sitio.
La herramienta de la demo no usa este cliente; leerá con su propio adaptador y la clave de lectura.
"""

import os
from typing import Any
from urllib.parse import urlparse

import httpx
from dotenv import load_dotenv

BASE_DEMO_01 = "motodemo"
BASE_DEMO_02 = "motodemo02"
"""Cada demo tiene su base en el Odoo local, y cada cargador solo admite la suya."""
HOSTS_LOCALES = ("localhost", "127.0.0.1")
SEGUNDOS_DE_ESPERA = 120


class ErrorOdoo(Exception):
    """Error devuelto por Odoo: conserva su nombre para poder distinguir, por ejemplo, AccessError."""

    def __init__(self, modelo: str, metodo: str, estado: int, nombre: str, mensaje: str) -> None:
        super().__init__(f"{modelo}.{metodo}: HTTP {estado}, {nombre}: {mensaje}")
        self.nombre = nombre


def comprobar_destino(url: str, base_datos: str, base_admitida: str = BASE_DEMO_01) -> None:
    """El mensaje no repite la dirección entera: podría llevar un usuario y una contraseña."""
    partes = urlparse(url)
    if partes.scheme != "http" or partes.username or partes.hostname not in HOSTS_LOCALES:
        raise ValueError(f"Solo se admite un Odoo local, por http y sin usuario en la dirección, no {partes.hostname}")
    if base_datos != base_admitida:
        raise ValueError(f"Aquí solo se admite la base {base_admitida}, no {base_datos}")


def direccion_directa(url: str) -> str:
    """Cambia «localhost» por 127.0.0.1, que es donde Docker publica Odoo.

    En Windows, «localhost» prueba antes la dirección IPv6 y espera unos dos segundos en cada llamada,
    porque Odoo cierra la conexión tras cada respuesta. Con cientos de llamadas, la carga pasa de minutos a segundos.
    """
    partes = urlparse(url)
    if partes.hostname != "localhost":
        return url
    puerto = f":{partes.port}" if partes.port else ""
    return partes._replace(netloc=f"127.0.0.1{puerto}").geturl()


def _leer_variable(nombre: str) -> str:
    valor = os.getenv(nombre, "").strip()
    if not valor:
        raise ValueError(f"Falta {nombre} en .env")
    return valor


class ClienteOdoo:
    def __init__(self, url: str, base_datos: str, clave: str, base_admitida: str = BASE_DEMO_01) -> None:
        comprobar_destino(url, base_datos, base_admitida)
        self._http = httpx.Client(
            base_url=direccion_directa(url),
            headers={"Authorization": f"bearer {clave}", "X-Odoo-Database": base_datos},
            timeout=SEGUNDOS_DE_ESPERA,
        )

    @classmethod
    def desde_env(
        cls, variable_clave: str, variable_base: str = "ODOO_DB", base_admitida: str = BASE_DEMO_01
    ) -> "ClienteOdoo":
        """Cada base tiene sus propias claves: la variable de la base y la de la clave van juntas.

        Por defecto solo admite la base de la demo 01, para que sus cargadores no puedan escribir en otra.
        """
        load_dotenv()
        return cls(
            _leer_variable("ODOO_URL"), _leer_variable(variable_base), _leer_variable(variable_clave), base_admitida
        )

    def __enter__(self) -> "ClienteOdoo":
        return self

    def __exit__(self, *_: object) -> None:
        self._http.close()

    def llamar(self, modelo: str, metodo: str, **argumentos: Any) -> Any:
        respuesta = self._http.post(f"/json/2/{modelo}/{metodo}", json=argumentos)
        if respuesta.status_code == 200:
            return respuesta.json()
        try:
            error = respuesta.json()
        except ValueError:
            error = {}
        raise ErrorOdoo(
            modelo,
            metodo,
            respuesta.status_code,
            str(error.get("name", "sin nombre")),
            str(error.get("message", ""))[:300],
        )

    def buscar(self, modelo: str, dominio: list, campos: list[str], **argumentos: Any) -> list[dict]:
        """Con load=None, Odoo devuelve las relaciones como id, no como [id, nombre]."""
        return self.llamar(modelo, "search_read", domain=dominio, fields=campos, load=None, **argumentos)

    def crear(self, modelo: str, valores: dict, **argumentos: Any) -> int:
        return self.llamar(modelo, "create", vals_list=[valores], **argumentos)[0]

    def modificar(self, modelo: str, ids: list[int], valores: dict) -> None:
        self.llamar(modelo, "write", ids=ids, vals=valores)
