"""Capa: integración. Prueba de la Fase 0: conexión con Odoo por JSON-2 y permisos de las claves.

No modifica datos: las peticiones de escritura van vacías y se espera que Odoo las rechace.

Uso, desde la raíz del repositorio:
    .venv\\Scripts\\python odoo\\probar_conexion.py
"""

import os
import sys

import httpx
from dotenv import load_dotenv

MODELOS_CADENA = (
    "purchase.order",
    "purchase.order.line",
    "stock.picking",
    "stock.move",
    "stock.move.line",
    "stock.quant",
    "stock.location",
    "stock.warehouse",
    "product.product",
    "res.partner",
)
MODELOS_SIN_ESCRITURA = ("purchase.order", "stock.picking", "stock.quant")
SEGUNDOS_DE_ESPERA = 30


def leer_variable(nombre: str) -> str:
    """Devuelve una variable de .env o termina con un mensaje claro si está vacía."""
    valor = os.getenv(nombre, "").strip()
    if not valor:
        sys.exit(f"Falta {nombre} en .env")
    return valor


def crear_cliente(url: str, base_datos: str, clave: str) -> httpx.Client:
    return httpx.Client(
        base_url=url,
        headers={"Authorization": f"bearer {clave}", "X-Odoo-Database": base_datos},
        timeout=SEGUNDOS_DE_ESPERA,
    )


def llamar(cliente: httpx.Client, modelo: str, metodo: str, **argumentos) -> httpx.Response:
    """Llama a /json/2/<modelo>/<método>. En JSON-2 todos los argumentos van con nombre."""
    return cliente.post(f"/json/2/{modelo}/{metodo}", json=argumentos)


def nombre_del_error(respuesta: httpx.Response) -> str:
    try:
        return str(respuesta.json().get("name", "sin nombre"))
    except ValueError:
        return "respuesta que no es JSON"


def comprobar_lectura(cliente: httpx.Client, modelos: tuple[str, ...]) -> bool:
    todo_bien = True
    for modelo in modelos:
        respuesta = llamar(cliente, modelo, "search_count", domain=[])
        if respuesta.status_code == 200:
            print(f"  OK     leer {modelo}: {respuesta.json()} registros")
        else:
            print(f"  FALLO  leer {modelo}: HTTP {respuesta.status_code}, {nombre_del_error(respuesta)}")
            todo_bien = False
    return todo_bien


def comprobar_rechazo_de_escritura(cliente: httpx.Client, modelos: tuple[str, ...]) -> bool:
    todo_bien = True
    for modelo in modelos:
        respuesta = llamar(cliente, modelo, "create", vals_list=[{}])
        error = nombre_del_error(respuesta)
        if respuesta.status_code != 200 and "AccessError" in error:
            print(f"  OK     crear en {modelo}: rechazado por permisos")
        else:
            print(f"  FALLO  crear en {modelo}: HTTP {respuesta.status_code}, {error}")
            todo_bien = False
    return todo_bien


def main() -> int:
    load_dotenv()
    url = leer_variable("ODOO_URL")
    base_datos = leer_variable("ODOO_DB")
    clave_lectura = leer_variable("ODOO_API_KEY_LECTURA")
    clave_carga = leer_variable("ODOO_API_KEY_CARGA")

    try:
        with crear_cliente(url, base_datos, clave_lectura) as cliente:
            print("Clave de lectura: debe leer la cadena")
            lee_cadena = comprobar_lectura(cliente, MODELOS_CADENA)
            print("Clave de lectura: Odoo debe rechazar la escritura")
            no_escribe = comprobar_rechazo_de_escritura(cliente, MODELOS_SIN_ESCRITURA)
        with crear_cliente(url, base_datos, clave_carga) as cliente:
            print("Clave de carga: debe conectar")
            conecta_carga = comprobar_lectura(cliente, ("stock.quant",))
    except httpx.TransportError as error:
        print(f"No se puede conectar con Odoo en {url}. ¿Está arrancado Docker? ({type(error).__name__})")
        return 1

    if lee_cadena and no_escribe and conecta_carga:
        print("Resultado: todo correcto")
        return 0
    print("Resultado: hay fallos")
    return 1


if __name__ == "__main__":
    sys.exit(main())
