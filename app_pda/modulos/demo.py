"""Capa: integración. Panel de demo: mover la hora simulada y empezar de cero. Solo existe en modo demo.

- GET  /demo             el panel
- POST /demo/reloj       pone una hora concreta (no antes de la última respuesta o recuento)
- POST /demo/siguiente   adelanta la hora hasta la próxima entrada del ERP
- POST /demo/reiniciar   borra respuestas, bajadas marcadas, recuentos y hora
"""

from datetime import datetime

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app_pda.plantillas import pagina
from app_pda.reloj import RelojAtras

router = APIRouter()


def _panel(request: Request, error: str | None = None, estado: int = 200) -> HTMLResponse:
    return pagina(request, "demo.html", {"error": error, "siguiente": request.app.state.servicio.siguiente_llegada()}, estado)


@router.get("/demo", response_class=HTMLResponse)
def panel(request: Request) -> HTMLResponse:
    return _panel(request)


@router.post("/demo/reloj", response_model=None)
def poner_hora(request: Request, momento: str = Form(...)) -> HTMLResponse | RedirectResponse:
    try:
        request.app.state.servicio.reloj.poner(datetime.fromisoformat(momento))
    except RelojAtras as error:
        return _panel(request, str(error), 422)
    except ValueError:
        return _panel(request, f"La hora «{momento}» no es válida.", 422)
    return RedirectResponse("/demo", status_code=303)


@router.post("/demo/siguiente")
def siguiente(request: Request) -> RedirectResponse:
    servicio = request.app.state.servicio
    if (momento := servicio.siguiente_llegada()) is not None:
        servicio.reloj.poner(momento)
    return RedirectResponse("/", status_code=303)


@router.post("/demo/reiniciar")
def reiniciar(request: Request) -> RedirectResponse:
    request.app.state.servicio.registro.reiniciar()
    return RedirectResponse("/", status_code=303)
