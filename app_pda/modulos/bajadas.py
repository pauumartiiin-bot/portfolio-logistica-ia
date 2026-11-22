"""Capa: integración. Módulo «Bajadas»: las listas para el almacén, por día y familia (D-038).

- GET  /bajadas                              listas por bajar y ya bajadas
- GET  /bajadas/{dia}/{familia}.csv          descarga en CSV, para el sistema de la tienda o una hoja de cálculo
- GET  /bajadas/{dia}/{familia}/imprimir     vista para imprimir
- POST /bajadas/{dia}/{familia}/hecha        marca la lista como bajada (en la PDA, no en el ERP)
"""

import csv
import io
from datetime import date
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app_pda.plantillas import pagina
from demos.demo_03_aviso_llegadas.modelo import ListaBajada

router = APIRouter()
INICIO_DE_FORMULA = ("=", "+", "-", "@", "\t", "\r")


def celda_segura(valor: object) -> object:
    """Un texto que empieza como una fórmula se abriría en Excel como fórmula: se le antepone un apóstrofo."""
    if isinstance(valor, str) and valor.startswith(INICIO_DE_FORMULA):
        return f"'{valor}"
    return valor


def _lista(request: Request, dia: str, familia: str) -> ListaBajada:
    try:
        fecha = date.fromisoformat(dia)
    except ValueError as error:
        raise HTTPException(status_code=404, detail="Fecha no válida") from error
    lista = request.app.state.servicio.lista(fecha, familia)
    if lista is None:
        raise HTTPException(status_code=404, detail="No hay ninguna lista de ese día y familia")
    return lista


def _descripciones(request: Request) -> dict[str, str]:
    return {a.ref_interna: a.descripcion for a in request.app.state.servicio.fuente.leer().articulos}


@router.get("/bajadas", response_class=HTMLResponse)
def listas(request: Request) -> HTMLResponse:
    servicio = request.app.state.servicio
    marcadas = servicio.registro.bajadas_marcadas()
    filas = [(l, servicio.bajada_de(l.dia), marcadas.get((l.dia, l.familia))) for l in servicio.listas()]
    return pagina(
        request,
        "bajadas.html",
        {
            "por_bajar": [f for f in filas if f[2] is None],
            "bajadas": sorted((f for f in filas if f[2] is not None), key=lambda f: f[2], reverse=True),
            "descripciones": _descripciones(request),
        },
    )


@router.get("/bajadas/{dia}/{familia}.csv")
def descargar(request: Request, dia: str, familia: str) -> Response:
    lista = _lista(request, dia, familia)
    descripciones = _descripciones(request)
    salida = io.StringIO()
    escritor = csv.writer(salida, delimiter=";", lineterminator="\n")
    escritor.writerow(("ref_interna", "modelo", "descripcion", "talla", "color", "cantidad"))
    escritor.writerows(
        tuple(celda_segura(v) for v in (l.ref_interna, l.modelo, descripciones.get(l.ref_interna, ""), l.talla, l.color, l.cantidad))
        for l in lista.lineas
    )
    nombre = quote(f"bajada_{lista.dia.isoformat()}_{lista.familia}.csv")
    return Response(
        content="﻿" + salida.getvalue(),  # con BOM, para que Excel lea bien los acentos
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{nombre}"},
    )


@router.get("/bajadas/{dia}/{familia}/imprimir", response_class=HTMLResponse)
def imprimir(request: Request, dia: str, familia: str) -> HTMLResponse:
    lista = _lista(request, dia, familia)
    return pagina(
        request,
        "imprimir.html",
        {
            "lista": lista,
            "bajada_prevista": request.app.state.servicio.bajada_de(lista.dia),
            "descripciones": _descripciones(request),
        },
    )


@router.post("/bajadas/{dia}/{familia}/hecha")
def marcar(request: Request, dia: str, familia: str) -> RedirectResponse:
    lista = _lista(request, dia, familia)
    request.app.state.servicio.marcar_bajada(lista.dia, lista.familia)
    return RedirectResponse("/bajadas", status_code=303)
