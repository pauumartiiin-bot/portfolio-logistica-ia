"""Capa: diseño. Plantillas HTML (Jinja2) y lo que todas las pantallas comparten: la hora, el número y las secciones.

Jinja2 escapa el texto por defecto: una descripción con `<script>` sale como texto, no se ejecuta.
"""

from pathlib import Path
from typing import Any
from urllib.parse import quote

from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app_pda import formato
from comun.modelo import ModeloInmutable
from demos.demo_02_conciliacion_negativos.resumen import resumir

CARPETA = Path(__file__).parent / "plantillas"


class Seccion(ModeloInmutable):
    """Una sección de la pantalla de inicio: un módulo de la PDA. Las que aún no existen salen desactivadas."""

    nombre: str
    ruta: str | None
    descripcion: str
    activa: bool


SECCIONES = (
    Seccion(nombre="Llegadas", ruta="/llegadas", descripcion="Material nuevo y reposiciones", activa=True),
    Seccion(nombre="Bajadas", ruta="/bajadas", descripcion="Listas para bajar a la tienda", activa=True),
    Seccion(nombre="Recuento", ruta="/recuento", descripcion="Contar los negativos por zona", activa=True),
)

plantillas = Jinja2Templates(directory=CARPETA)
for nombre in ("dia", "dia_con_mes", "reloj", "hora", "bajada", "cantidad"):
    plantillas.env.filters[nombre] = getattr(formato, nombre)
plantillas.env.filters["ruta"] = lambda texto: quote(str(texto), safe="")
plantillas.env.globals["TIPOS"] = formato.TIPOS
plantillas.env.globals["RESPUESTAS"] = formato.RESPUESTAS
plantillas.env.globals["VEREDICTOS"] = formato.VEREDICTOS
plantillas.env.globals["ACCIONES"] = formato.ACCIONES
plantillas.env.globals["GRAVEDADES"] = formato.GRAVEDADES
plantillas.env.globals["resumir"] = resumir
plantillas.env.globals["hace"] = formato.hace


def pagina(request: Request, nombre: str, contexto: dict[str, Any] | None = None, estado: int = 200) -> HTMLResponse:
    """Pinta una plantilla con lo común: hora, número de pendientes, secciones y si es una demo."""
    servicio = request.app.state.servicio
    situacion = servicio.estado()
    comun = {
        "ahora": situacion.ahora,
        "pendientes": situacion.pendientes,
        "secciones": SECCIONES,
        "modo_demo": servicio.reloj.modo_demo,
        "aviso_fuente": getattr(servicio.fuente, "aviso", None),
    }
    return plantillas.TemplateResponse(request, nombre, comun | (contexto or {}), status_code=estado)
