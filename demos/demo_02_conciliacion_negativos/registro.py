"""Capa: lógica. Registro de los recuentos validados: un archivo local, una línea JSON por recuento.

Cada recuento validado es el punto de partida de la próxima revisión del artículo (D-024, regla 1) y guarda
la acción y la causa que decidió la persona: así se crean los recuentos de referencia que hoy no existen.
La herramienta nunca escribe en el ERP: lo que haya que corregir allí lo hace la persona.
La carpeta `registros/` está fuera de Git porque son datos de uso, no código.
"""

from collections.abc import Iterable
from datetime import datetime
from pathlib import Path

from pydantic import Field, NaiveDatetime, ValidationError

from comun.modelo import CodigoObligatorio, HojaNegativos, LineaRecuento, ModeloInmutable, NumeroFinito, Recuento
from demos.demo_02_conciliacion_negativos.causas import CausaRaiz
from demos.demo_02_conciliacion_negativos.conciliacion import Accion, ConciliacionArticulo, Opcion, Veredicto
from demos.demo_02_conciliacion_negativos.historial import RecuentoDeReferencia

ARCHIVO_REGISTRO = Path(__file__).parents[2] / "registros" / "recuentos_validados.jsonl"
NO_VALIDABLES = {
    Veredicto.RECUENTO_DUDOSO: "Un recuento dudoso no se valida: repite el recuento.",
    Veredicto.SIN_CONTAR: "No se puede validar lo que no se ha contado.",
    Veredicto.CODIGO_DESCONOCIDO: "No se puede validar un código que no existe en el ERP.",
}


class RecuentoValidado(ModeloInmutable):
    momento: NaiveDatetime
    """Cuándo lo validó la persona."""
    hoja: str
    almacen: CodigoObligatorio
    codigo: CodigoObligatorio
    fecha_recuento: NaiveDatetime
    cantidad: NumeroFinito = Field(ge=0)
    por_zona: tuple[LineaRecuento, ...] = ()
    veredicto: Veredicto
    accion: Accion
    causa: str = ""
    """La causa en palabras de la persona."""
    causa_raiz: CausaRaiz | None = None
    """La causa del catálogo que confirmó la persona; la IA puede proponerla a partir de `causa`."""
    nota: str = ""
    documentos_regularizados: tuple[str, ...] = ()
    """Los documentos pendientes de la explicación confirmada: cuando se registren, no son material nuevo."""
    por_regularizar: NumeroFinito = 0
    """Lo que queda por corregir en el ERP sin documento, con signo: el ajuste o la devolución que vendrán."""


def _comprobar_coherencia(conciliacion: ConciliacionArticulo, hoja: HojaNegativos, recuento: Recuento) -> None:
    if recuento.hoja != hoja.nombre:
        raise ValueError(f"El recuento es de la hoja «{recuento.hoja}», no de «{hoja.nombre}».")
    if conciliacion.codigo not in {linea.codigo for linea in hoja.lineas}:
        raise ValueError(f"{conciliacion.codigo} no está en la hoja «{hoja.nombre}».")
    if conciliacion.veredicto is None or conciliacion.fisico is None:
        raise ValueError("Solo se valida un artículo contado y conciliado.")
    if conciliacion.veredicto in NO_VALIDABLES:
        raise ValueError(NO_VALIDABLES[conciliacion.veredicto])
    contado = tuple(linea for linea in recuento.lineas if linea.codigo == conciliacion.codigo)
    if contado != conciliacion.por_zona:
        raise ValueError("Lo contado no es lo que se ha conciliado: vuelve a conciliar con este recuento.")


def _opcion_confirmada(conciliacion: ConciliacionArticulo, opcion: int | None) -> Opcion:
    if not conciliacion.opciones:
        return ()
    if opcion is None:
        if len(conciliacion.opciones) > 1:
            raise ValueError("Hay varias explicaciones posibles: indica cuál se ha confirmado.")
        opcion = 0
    if not 0 <= opcion < len(conciliacion.opciones):
        raise ValueError(f"No hay una explicación número {opcion}.")
    return conciliacion.opciones[opcion]


def validar(
    conciliacion: ConciliacionArticulo,
    hoja: HojaNegativos,
    recuento: Recuento,
    accion: Accion,
    momento: datetime,
    causa: str = "",
    nota: str = "",
    opcion: int | None = None,
    causa_raiz: CausaRaiz | None = None,
) -> RecuentoValidado:
    """Convierte lo que ha confirmado la persona en un registro. No lo guarda: eso lo hace `guardar`.

    Si hay varias explicaciones posibles, `opcion` dice cuál se ha confirmado (empezando por 0).
    """
    _comprobar_coherencia(conciliacion, hoja, recuento)
    confirmada = _opcion_confirmada(conciliacion, opcion)
    signo = 1 if conciliacion.diferencia > 0 else -1
    sin_documento = abs(conciliacion.diferencia) - sum(e.unidades for e in confirmada)
    return RecuentoValidado(
        momento=momento,
        hoja=hoja.nombre,
        almacen=hoja.almacen,
        codigo=conciliacion.codigo,
        fecha_recuento=recuento.fecha,
        cantidad=conciliacion.fisico,
        por_zona=conciliacion.por_zona,
        veredicto=conciliacion.veredicto,
        accion=accion,
        causa=causa,
        causa_raiz=causa_raiz,
        nota=nota,
        documentos_regularizados=tuple(e.documento for e in confirmada),
        por_regularizar=signo * sin_documento,
    )


def guardar(registro: RecuentoValidado, ruta: Path | None = None) -> None:
    """Añade el recuento al final; nunca reescribe los anteriores."""
    ruta = ruta or ARCHIVO_REGISTRO
    ruta.parent.mkdir(parents=True, exist_ok=True)
    # Si la última línea quedó cortada, se empieza en una nueva: si no, se perderían las dos
    separador = "\n" if ruta.exists() and ruta.stat().st_size and not ruta.read_bytes().endswith(b"\n") else ""
    with ruta.open("a", encoding="utf-8") as archivo:
        archivo.write(separador + registro.model_dump_json() + "\n")


def leer_con_avisos(ruta: Path | None = None) -> tuple[tuple[RecuentoValidado, ...], int]:
    """Devuelve los recuentos legibles y cuántas líneas no se han podido leer (cortadas o editadas a mano)."""
    ruta = ruta or ARCHIVO_REGISTRO
    if not ruta.exists():
        return (), 0
    registros, ilegibles = [], 0
    # Con errors="replace", un byte estropeado deja ilegible su línea, no todo el archivo
    with ruta.open(encoding="utf-8", errors="replace") as archivo:
        for linea in (texto for texto in archivo if texto.strip()):
            try:
                registros.append(RecuentoValidado.model_validate_json(linea))
            except ValidationError:
                ilegibles += 1
    return tuple(registros), ilegibles


def leer(ruta: Path | None = None) -> tuple[RecuentoValidado, ...]:
    return leer_con_avisos(ruta)[0]


def referencias(
    registros: Iterable[RecuentoValidado], almacen: str, antes_de: datetime | None = None
) -> dict[str, RecuentoDeReferencia]:
    """El último recuento validado de cada artículo en ese almacén: su punto de partida para la próxima vez.

    Con `antes_de` (la exportación de la hoja que se revisa), solo cuentan los recuentos anteriores: los de la
    propia revisión no pueden cambiar su resultado mientras se valida.
    """
    ultimos: dict[str, RecuentoValidado] = {}
    for registro in registros:
        if registro.almacen != almacen or (antes_de is not None and registro.fecha_recuento >= antes_de):
            continue
        anterior = ultimos.get(registro.codigo)
        if anterior is None or (registro.fecha_recuento, registro.momento) > (anterior.fecha_recuento, anterior.momento):
            ultimos[registro.codigo] = registro
    return {
        codigo: RecuentoDeReferencia(
            fecha=r.fecha_recuento,
            cantidad=r.cantidad,
            documentos_regularizados=r.documentos_regularizados,
            por_regularizar=r.por_regularizar,
        )
        for codigo, r in ultimos.items()
    }
