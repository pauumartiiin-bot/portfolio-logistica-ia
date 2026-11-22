"""Capa: integración. Módulo «Llegadas»: avisos de material nuevo y reposiciones, y la respuesta de la tienda.

- GET  /llegadas                     lista de avisos: los pendientes primero, del más antiguo al más nuevo
- GET  /llegadas/{modelo}            detalle con la cuadrícula de tallas y colores
- POST /llegadas/{modelo}/respuesta  guarda «lo pido», «ya lo tengo» o «no lo quiero» y vuelve a la lista
- GET  /llegadas/{modelo}/respuesta  (recargar tras un error) vuelve al detalle
Tras un POST se redirige con 303 (POST-redirect-GET): recargar la página no envía la respuesta dos veces.
"""

from fastapi import APIRouter, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, RedirectResponse

from app_pda.plantillas import pagina
from app_pda.servicio import PREFIJO_CANTIDAD, ErrorDeRespuesta
from comun.modelo import ModeloInmutable
from demos.demo_03_aviso_llegadas.bajada import orden_de_talla
from demos.demo_03_aviso_llegadas.modelo import Aviso, Respuesta, TipoAviso, VarianteAvisada

router = APIRouter()


class Celda(ModeloInmutable):
    variante: VarianteAvisada | None
    respondida: Respuesta | None = None
    pedida: int | None = None


class Cuadricula(ModeloInmutable):
    """Tallas en columnas y colores en filas, como se ve un modelo en el almacén."""

    aviso: Aviso
    tallas: tuple[str, ...]
    filas: tuple[tuple[str, tuple[Celda, ...]], ...]
    tipos: tuple[TipoAviso, ...]


def cuadricula(aviso: Aviso) -> Cuadricula:
    respuesta_de = {ref: r for r in aviso.respuestas for ref in r.variantes}
    pedida_de = {l.ref_interna: l.cantidad for r in aviso.respuestas for l in r.lineas}
    por_celda = {(v.color, v.talla): v for v in aviso.variantes}
    tallas = tuple(sorted({v.talla for v in aviso.variantes}, key=orden_de_talla))
    colores = tuple(sorted({v.color for v in aviso.variantes}))

    def celda(color: str, talla: str) -> Celda:
        variante = por_celda.get((color, talla))
        if variante is None:
            return Celda(variante=None)
        respuesta = respuesta_de.get(variante.ref_interna)
        return Celda(
            variante=variante,
            respondida=respuesta.respuesta if respuesta else None,
            pedida=pedida_de.get(variante.ref_interna),
        )

    return Cuadricula(
        aviso=aviso,
        tallas=tallas,
        filas=tuple((color, tuple(celda(color, t) for t in tallas)) for color in colores),
        tipos=tuple(dict.fromkeys(v.tipo for v in aviso.variantes)),
    )


@router.get("/llegadas", response_class=HTMLResponse)
def lista(request: Request, hecho: str | None = None) -> HTMLResponse:
    todos = request.app.state.servicio.estado().avisos
    pendientes = sorted((a for a in todos if a.esta_pendiente), key=lambda a: a.creado)
    revisados = sorted((a for a in todos if not a.esta_pendiente), key=lambda a: a.actualizado, reverse=True)
    return pagina(
        request,
        "llegadas.html",
        {
            "por_revisar": [cuadricula(a) for a in pendientes],
            "revisados": [cuadricula(a) for a in revisados],
            "hecho": hecho,
        },
    )


def _detalle(request: Request, modelo: str, error: str | None = None, estado: int = 200) -> HTMLResponse:
    servicio = request.app.state.servicio
    avisos = servicio.avisos_del_modelo(modelo)
    dia, bajada = servicio.donde_entraria()
    return pagina(
        request,
        "detalle.html",
        {
            "modelo": modelo,
            "cuadriculas": [cuadricula(a) for a in reversed(avisos)],
            "lista_dia": dia,
            "lista_bajada": bajada,
            "error": error,
        },
        estado,
    )


@router.get("/llegadas/{modelo}", response_class=HTMLResponse)
def detalle(request: Request, modelo: str) -> HTMLResponse:
    return _detalle(request, modelo)


@router.get("/llegadas/{modelo}/respuesta")
def volver_al_detalle(modelo: str) -> RedirectResponse:
    """Tras un error, el navegador se queda en esta dirección: si se recarga, vuelve al detalle en vez de dar 405."""
    return RedirectResponse(f"/llegadas/{modelo}", status_code=303)


@router.post("/llegadas/{modelo}/respuesta", response_model=None)
async def responder(request: Request, modelo: str) -> HTMLResponse | RedirectResponse:
    formulario = await request.form()
    accion = str(formulario.get("accion", ""))
    cantidades = {
        clave.removeprefix(PREFIJO_CANTIDAD): str(valor)
        for clave, valor in formulario.items()
        if clave.startswith(PREFIJO_CANTIDAD)
    }
    servicio = request.app.state.servicio
    try:
        await run_in_threadpool(servicio.responder, modelo, accion, cantidades)
    except ErrorDeRespuesta as error:
        return await run_in_threadpool(_detalle, request, modelo, str(error), 422)
    return RedirectResponse(f"/llegadas?hecho={modelo}", status_code=303)

