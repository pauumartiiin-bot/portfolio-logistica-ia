"""Capa: integración. Andén, el prototipo de PDA: crea la web app y monta un módulo por sección.

Para arrancarla en este equipo (solo se ve desde aquí):
    .venv\\Scripts\\python -m uvicorn app_pda.main:crear_app_desde_entorno --factory --port 8000
Para probarla desde el móvil en la misma Wi-Fi (la red tiene que ser privada), cambiar el final por
`--host 0.0.0.0 --port 8000` y abrir en el móvil http://<IP del ordenador>:8000.

`crear_app` recibe los ajustes en vez de leerlos de fuera: así cada test tiene su propia base de datos.

Seguridad mínima para un prototipo sin usuarios en la Wi-Fi de casa (ver D-040):
- Un POST que venga de otra web se rechaza (CSRF): el navegador dice de dónde viene en `Origin` o `Referer`.
- Cabeceras que impiden meter la app en un marco ajeno y cargar código de fuera (CSP).
- Sin `/docs` ni `/openapi.json`: no hay API pública que enseñar.
"""

import os
from collections.abc import Awaitable, Callable
from datetime import datetime
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app_pda.fuente import FuenteCsv, FuenteNegativos, FuenteOdoo, SinDatosDelErp
from app_pda.modulos import bajadas, demo, llegadas, recuento
from app_pda.plantillas import pagina, plantillas
from app_pda.registro import Registro
from app_pda.reloj import Reloj
from app_pda.servicio import Servicio, SinAviso
from app_pda.servicio_recuento import ServicioRecuento, SinHoja
from comun.modelo import ModeloInmutable
from datos_ficticios.llegadas.exportar_csv import CARPETA_CSV
from datos_ficticios.negativos.exportar_csv import CARPETA_CSV as CARPETA_NEGATIVOS
from demos.demo_02_conciliacion_negativos.registro import ARCHIVO_REGISTRO

CARPETA = Path(__file__).parent
INICIO_DE_LA_DEMO = datetime(2026, 11, 16, 8, 45)
"""Lunes de la semana del escenario, justo después de la primera entrada."""
CABECERAS_DE_SEGURIDAD = {
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "same-origin",
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
        "form-action 'self'; frame-ancestors 'none'; base-uri 'self'; object-src 'none'"
    ),
}


def mismo_origen(request: Request) -> bool:
    """Un navegador manda `Origin` (o al menos `Referer`) en un POST: tiene que ser esta misma app.

    Sin ninguno de los dos no es un navegador que venga de otra web (por ejemplo, los tests), y se deja pasar.
    """
    origen = request.headers.get("origin") or request.headers.get("referer")
    return origen is None or urlparse(origen).netloc == request.headers.get("host")


class Ajustes(ModeloInmutable):
    carpeta_csv: Path
    base_datos: Path
    modo_demo: bool = True
    inicio_demo: datetime = INICIO_DE_LA_DEMO
    fuente: Literal["csv", "odoo"] = "csv"
    """De dónde salen los datos del ERP. La configuración de la herramienta sale siempre de `carpeta_csv`."""
    carpeta_negativos: Path = CARPETA_NEGATIVOS
    """Las hojas de negativos y los datos de la demo 02, siempre en CSV."""
    archivo_validados: Path = ARCHIVO_REGISTRO
    """Los recuentos validados en la oficina (demo 02): la PDA solo los lee."""


def crear_app(ajustes: Ajustes) -> FastAPI:
    app = FastAPI(title="Andén · prototipo de PDA", docs_url=None, redoc_url=None, openapi_url=None)
    registro = Registro(ajustes.base_datos)
    reloj = Reloj(registro, ajustes.modo_demo, ajustes.inicio_demo)
    fuente = FuenteOdoo(ajustes.carpeta_csv) if ajustes.fuente == "odoo" else FuenteCsv(ajustes.carpeta_csv)
    app.state.servicio = Servicio(fuente, registro, reloj)
    app.state.recuento = ServicioRecuento(
        FuenteNegativos(ajustes.carpeta_negativos), registro, reloj, ajustes.archivo_validados
    )
    app.mount("/estaticos", StaticFiles(directory=CARPETA / "estaticos"), name="estaticos")

    @app.get("/", response_class=HTMLResponse)
    def inicio(request: Request) -> HTMLResponse:
        servicio = request.app.state.servicio
        por_bajar = [l for l in servicio.listas() if (l.dia, l.familia) not in servicio.registro.bajadas_marcadas()]
        contexto = {
            "lineas_por_bajar": sum(len(l.lineas) for l in por_bajar),
            "hojas_por_contar": request.app.state.recuento.por_terminar(),
            "resumen": servicio.resumen_del_dia(),
        }
        return pagina(request, "inicio.html", contexto)

    @app.get("/favicon.ico", include_in_schema=False)
    def icono() -> FileResponse:
        """Los navegadores piden el icono aquí aunque la página diga otra cosa: se sirve el mismo dibujo."""
        return FileResponse(CARPETA / "estaticos" / "icono.svg", media_type="image/svg+xml")

    @app.get("/contador", response_class=HTMLResponse)
    def contador(request: Request) -> HTMLResponse:
        """Solo el número en rojo: HTMX lo pide cada minuto y lo cambia en la página sin recargarla."""
        return pagina(request, "_contador.html")

    @app.middleware("http")
    async def seguridad(request: Request, siguiente: Callable[[Request], Awaitable[Response]]) -> Response:
        if request.method == "POST" and not mismo_origen(request):
            return HTMLResponse("Petición rechazada: viene de otra página web.", status_code=403)
        respuesta = await siguiente(request)
        respuesta.headers.update(CABECERAS_DE_SEGURIDAD)
        return respuesta

    @app.exception_handler(SinDatosDelErp)
    def sin_erp(request: Request, error: SinDatosDelErp) -> HTMLResponse:
        """Sin datos del ERP no se puede pintar nada: una pantalla propia, que no los pide."""
        return plantillas.TemplateResponse(request, "sin_erp.html", {"motivo": str(error)}, status_code=503)

    @app.exception_handler(SinAviso)
    def sin_aviso(request: Request, error: SinAviso) -> HTMLResponse:
        return pagina(request, "no_encontrado.html", {"que": f"No hay ningún aviso de «{error}»."}, estado=404)

    @app.exception_handler(SinHoja)
    def sin_hoja(request: Request, error: SinHoja) -> HTMLResponse:
        return pagina(request, "no_encontrado.html", {"que": str(error)}, estado=404)

    @app.exception_handler(StarletteHTTPException)
    def error_http(request: Request, error: StarletteHTTPException) -> HTMLResponse:
        """Los errores se ven como una pantalla más, no como JSON (HTMX los pinta tal cual)."""
        que = error.detail if error.status_code != 404 or error.detail != "Not Found" else "Esa página no existe."
        return pagina(request, "no_encontrado.html", {"que": que}, estado=error.status_code)

    @app.exception_handler(RequestValidationError)
    def formulario_incompleto(request: Request, error: RequestValidationError) -> HTMLResponse:
        return pagina(request, "no_encontrado.html", {"que": "Falta un dato en el formulario."}, estado=422)

    app.include_router(llegadas.router)
    app.include_router(bajadas.router)
    app.include_router(recuento.router)
    if ajustes.modo_demo:
        app.include_router(demo.router)
    return app


FUENTES = ("csv", "odoo")


def ajustes_desde_entorno() -> Ajustes:
    fuente = os.getenv("PDA_FUENTE", "csv")
    if fuente not in FUENTES:
        raise ValueError(f"PDA_FUENTE tiene que ser «csv» u «odoo», no «{fuente}»")
    return Ajustes(
        carpeta_csv=Path(os.getenv("PDA_CARPETA_CSV", str(CARPETA_CSV))),
        base_datos=Path(os.getenv("PDA_BASE_DATOS", str(CARPETA / "datos" / "pda.sqlite3"))),
        modo_demo=os.getenv("PDA_MODO_DEMO", "1") != "0",
        fuente=fuente,
    )


def crear_app_desde_entorno() -> FastAPI:
    """Para uvicorn con `--factory`: la app se crea al arrancar, no al importar el módulo."""
    return crear_app(ajustes_desde_entorno())
