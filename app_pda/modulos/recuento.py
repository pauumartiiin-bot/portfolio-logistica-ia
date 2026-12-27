"""Capa: integración. Módulo «Recuento»: contar una hoja de negativos por zonas, sin ver la cifra del ERP.

- GET  /recuento                               las hojas y cuánto llevan contado
- GET  /recuento/{hoja}                        los artículos de la hoja
- GET  /recuento/{hoja}/articulo/{codigo}      contar un artículo
- POST /recuento/{hoja}/articulo/{codigo}      guarda y pasa al siguiente sin contar
- GET  /recuento/{hoja}/terminar               qué falta, antes de confirmar
- POST /recuento/{hoja}/terminar               cierra el recuento
- GET  /recuento/{hoja}/resultado              el veredicto por artículo, solo con el recuento terminado
- GET  /recuento/{hoja}/recuento.csv           lo contado, con el formato de `recuentos.csv` de la demo 02
El recuento es ciego: hasta terminarlo, ninguna de estas pantallas enseña lo que dice el ERP.
"""

import csv
import io
from urllib.parse import quote

from fastapi import APIRouter, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app_pda.modulos.bajadas import celda_segura
from app_pda.plantillas import pagina
from app_pda.servicio import PREFIJO_CANTIDAD, ErrorDeRespuesta
from app_pda.servicio_recuento import CambioAjeno, ErrorDeRecuento, HojaEnCurso

router = APIRouter(prefix="/recuento")


def _ir_a(*partes: str) -> RedirectResponse:
    """Tras un POST se redirige con 303: recargar la página no envía el formulario otra vez."""
    return RedirectResponse("/recuento/" + "/".join(quote(p, safe="") for p in partes), status_code=303)


@router.get("", response_class=HTMLResponse)
def hojas(request: Request) -> HTMLResponse:
    return pagina(request, "recuento_hojas.html", {"hojas": request.app.state.recuento.hojas()})


def _hoja(request: Request, nombre: str, error: str | None = None, estado: int = 200) -> HTMLResponse:
    servicio = request.app.state.recuento
    en_curso = servicio.hoja(nombre)
    return pagina(
        request,
        "recuento_hoja.html",
        {"en_curso": en_curso, "contables": servicio.contables(en_curso), "error": error},
        estado,
    )


@router.get("/{nombre}", response_class=HTMLResponse)
def hoja(request: Request, nombre: str) -> HTMLResponse:
    return _hoja(request, nombre)


def _articulo(
    request: Request, nombre: str, codigo: str, error: str | None = None, tecleado: dict[str, str] | None = None
) -> HTMLResponse:
    """Con un error se vuelve a enseñar lo tecleado, para no tener que escribirlo otra vez."""
    servicio = request.app.state.recuento
    en_curso = servicio.hoja(nombre)
    articulo = servicio.articulo(nombre, codigo)
    guardado = {zona: "" if n is None else str(n) for zona, n in articulo.zonas}
    return pagina(
        request,
        "recuento_articulo.html",
        {
            "en_curso": en_curso,
            "articulo": articulo,
            "posicion": en_curso.articulos.index(articulo) + 1,
            "valores": guardado | {z: t for z, t in (tecleado or {}).items() if z in guardado},
            "se_puede": codigo in servicio.contables(en_curso),
            "error": error,
        },
        422 if error else 200,
    )


@router.get("/{nombre}/articulo/{codigo}", response_class=HTMLResponse)
def articulo(request: Request, nombre: str, codigo: str) -> HTMLResponse:
    return _articulo(request, nombre, codigo)


def _siguiente(en_curso: HojaEnCurso, codigo: str) -> RedirectResponse:
    """El siguiente sin contar después de este y, si no hay, el primero que falte. Con todo contado, la hoja."""
    nombre = en_curso.hoja.nombre
    if en_curso.terminada is not None:
        return _ir_a(nombre, "resultado")
    codigos = [a.codigo for a in en_curso.articulos]
    desde = codigos.index(codigo) + 1
    en_orden = (*en_curso.articulos[desde:], *en_curso.articulos[:desde])
    pendiente = next((a for a in en_orden if not a.contado and a.codigo != codigo), None)
    return _ir_a(nombre, "articulo", pendiente.codigo) if pendiente else _ir_a(nombre)


@router.post("/{nombre}/articulo/{codigo}", response_model=None)
async def guardar(request: Request, nombre: str, codigo: str) -> HTMLResponse | RedirectResponse:
    formulario = await request.form()
    cantidades = {
        clave.removeprefix(PREFIJO_CANTIDAD): str(valor)
        for clave, valor in formulario.items()
        if clave.startswith(PREFIJO_CANTIDAD)
    }
    servicio = request.app.state.recuento
    try:
        await run_in_threadpool(servicio.guardar, nombre, codigo, cantidades, str(formulario.get("version", "")))
    except CambioAjeno as error:
        return await run_in_threadpool(_articulo, request, nombre, codigo, str(error))  # con lo que guardó la otra persona
    except (ErrorDeRecuento, ErrorDeRespuesta) as error:
        return await run_in_threadpool(_articulo, request, nombre, codigo, str(error), cantidades)
    return _siguiente(await run_in_threadpool(servicio.hoja, nombre), codigo)


@router.get("/{nombre}/terminar", response_model=None)
def antes_de_terminar(request: Request, nombre: str) -> HTMLResponse | RedirectResponse:
    en_curso = request.app.state.recuento.hoja(nombre)
    if en_curso.terminada is not None:
        return _ir_a(nombre, "resultado")
    return pagina(request, "recuento_terminar.html", {"en_curso": en_curso})


@router.post("/{nombre}/terminar", response_model=None)
def terminar(request: Request, nombre: str) -> HTMLResponse | RedirectResponse:
    try:
        request.app.state.recuento.terminar(nombre)
    except ErrorDeRecuento as error:
        return _hoja(request, nombre, str(error), 422)
    return _ir_a(nombre, "resultado")


@router.get("/{nombre}/resultado", response_model=None)
def resultado(request: Request, nombre: str) -> HTMLResponse | RedirectResponse:
    servicio = request.app.state.recuento
    en_curso = servicio.hoja(nombre)
    if en_curso.terminada is None:
        return _ir_a(nombre)
    return pagina(
        request,
        "recuento_resultado.html",
        {"en_curso": en_curso, "resultados": servicio.resultado(nombre), "contables": servicio.contables(en_curso)},
    )


@router.get("/{nombre}/recuento.csv", response_model=None)
def descargar(request: Request, nombre: str) -> Response:
    en_curso = request.app.state.recuento.hoja(nombre)
    if en_curso.terminada is None or en_curso.recuento is None:
        return _ir_a(nombre)
    recuento = en_curso.recuento
    salida = io.StringIO()
    escritor = csv.writer(salida, delimiter=";", lineterminator="\n")
    escritor.writerow(("hoja", "fecha", "codigo", "zona", "cantidad"))
    escritor.writerows(
        tuple(celda_segura(v) for v in (recuento.hoja, recuento.fecha.isoformat(sep=" "), l.codigo, l.zona, int(l.cantidad)))
        for l in recuento.lineas
    )
    archivo = quote(f"recuento_{recuento.hoja}.csv")
    return Response(
        content="\ufeff" + salida.getvalue(),  # con BOM, para que Excel lea bien los acentos
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{archivo}"},
    )
