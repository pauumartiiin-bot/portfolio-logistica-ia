"""Capa: evaluación. Mide la IA de la demo 02 con casos de ajuste o con casos reservados que no se usan para ajustar.

Hipótesis, por orden de importancia:
1. Ninguna cita algo que no está en la ficha. Lo garantizan los controles; se cuenta cuántas tuvieron que quitar.
2. En los casos con causa deducible, la causa real está entre las 2 primeras.
3. En los que no se puede deducir, ninguna hipótesis sale con confianza «alta».
Notas: la causa correcta, y «dudosa» cuando la nota no da para decidir.

Se repite cada caso varias veces (`--pasadas`), porque Claude Haiku 5.5 no admite temperatura 0.

Uso, desde la raíz del repositorio:
    .venv\\Scripts\\python -m demos.demo_02_conciliacion_negativos.evaluacion_ia
    .venv\\Scripts\\python -m demos.demo_02_conciliacion_negativos.evaluacion_ia --reservados --proveedor groq
"""

import argparse
import json
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

from comun.llm import ErrorLLM, ProveedorAnthropic, ProveedorGroq, ProveedorLLM, Uso
from comun.modelo import (
    TIPOS_QUE_RESTAN,
    Articulo,
    Canal,
    DatosErp,
    EstadoMovimiento,
    HojaNegativos,
    LineaHojaNegativos,
    LineaRecuento,
    MovimientoStock,
    Recuento,
    StockUbicacion,
    TipoMovimiento,
    Ubicacion,
)
from demos.demo_02_conciliacion_negativos import evaluacion, ia
from demos.demo_02_conciliacion_negativos.causas import CausaRaiz
from demos.demo_02_conciliacion_negativos.conciliacion import ConciliacionArticulo, conciliar_hoja

CARPETA_CASOS = Path(__file__).parent / "casos_ia"
CARPETA_RESULTADOS = Path(__file__).parent / "resultados"
INICIO = datetime(2026, 3, 1, 10)
EXPORTACION = datetime(2026, 11, 2, 9)
FECHA_RECUENTO = datetime(2026, 11, 4, 10)
ALMACEN = "Almacén de prueba"
UBICACION = "WH/Stock"
COLORES = {"NEG": "Negro", "AZU": "Azul", "GRI": "Gris", "ROJ": "Rojo", "BLA": "Blanco"}
PUESTOS_QUE_CUENTAN = 2


def leer_json(nombre: str) -> list[dict]:
    return json.loads((CARPETA_CASOS / f"{nombre}.json").read_text(encoding="utf-8"))


# --- Casos: del escenario o mini-escenarios escritos a mano


def _movimiento(datos: dict) -> MovimientoStock:
    tipo = TipoMovimiento(datos["tipo"])
    signo = -1 if tipo in TIPOS_QUE_RESTAN else 1
    return MovimientoStock(
        fecha=INICIO + timedelta(days=datos["dia"]),
        ref_interna=datos["ref"],
        almacen=ALMACEN,
        tipo=tipo,
        cantidad=signo * datos["unidades"],
        documento=datos["documento"],
        estado=EstadoMovimiento.PENDIENTE if datos.get("pendiente") else EstadoMovimiento.HECHO,
        canal=Canal(datos["canal"]) if datos.get("canal") else None,
        documento_base=datos.get("base"),
    )


def _articulo(ref: str, modelos: dict[str, str]) -> Articulo:
    modelo, talla, color = ref.split("-")
    return Articulo(ref_interna=ref, descripcion=modelos.get(modelo, modelo), talla=talla, color=COLORES.get(color, color), modelo=modelo)


def _suma(movimientos: tuple[MovimientoStock, ...], hasta: datetime | None = None) -> dict[str, float]:
    stock: dict[str, float] = defaultdict(float)
    for m in movimientos:
        if m.estado == EstadoMovimiento.HECHO and (hasta is None or m.fecha <= hasta):
            stock[m.ref_interna] += m.cantidad
    return stock


def construir_mini_escenario(caso: dict) -> ConciliacionArticulo:
    """Convierte un caso escrito a mano en datos del ERP, hoja y recuento, y lo pasa por las reglas."""
    movimientos = tuple(_movimiento(m) for m in caso["movimientos"])
    referencias = dict.fromkeys((*(m.ref_interna for m in movimientos), *caso["hoja"], *caso["contado"]))
    stock = _suma(movimientos)
    datos = DatosErp(
        proveedores=(),
        articulos=tuple(_articulo(r, caso.get("modelos", {})) for r in referencias),
        ubicaciones=(Ubicacion(codigo=UBICACION, almacen=ALMACEN),),
        pedidos=(),
        entradas=(),
        stock=tuple(StockUbicacion(ref_interna=r, ubicacion=UBICACION, cantidad=stock[r]) for r in referencias),
        movimientos=movimientos,
    )
    en_la_exportacion = _suma(movimientos, EXPORTACION)
    por_ref = {a.ref_interna: a for a in datos.articulos}
    hoja = HojaNegativos(
        nombre="Prueba",
        almacen=ALMACEN,
        fecha_exportacion=EXPORTACION,
        lineas=tuple(
            LineaHojaNegativos(
                codigo=c,
                descripcion=f"{por_ref[c].descripcion} {por_ref[c].talla} {por_ref[c].color}",
                stock_actual=en_la_exportacion[c],
            )
            for c in caso["hoja"]
        ),
    )
    recuento = Recuento(
        hoja="Prueba",
        fecha=FECHA_RECUENTO,
        lineas=tuple(
            LineaRecuento(codigo=codigo, zona=zona, cantidad=cantidad)
            for codigo, zonas in caso["contado"].items()
            for zona, cantidad in zonas.items()
        ),
    )
    return {r.codigo: r for r in conciliar_hoja(hoja, datos, recuento)}[caso["codigo"]]


def construir_casos(conjunto: str) -> list[tuple[dict, ConciliacionArticulo]]:
    _, _, finales = evaluacion.conciliar_escenario()
    del_escenario = {r.codigo: r for r in finales}
    return [
        (caso, del_escenario[caso["codigo"]] if caso.get("fuente") == "escenario" else construir_mini_escenario(caso))
        for caso in leer_json(f"hipotesis_{conjunto}")
    ]


# --- Medir


def _juzgar_hipotesis(caso: dict, resultado: ia.ResultadoHipotesis) -> bool:
    primeras = [h.causa.value for h in resultado.hipotesis[:PUESTOS_QUE_CUENTAN]]
    if caso["deducible"]:
        return caso["esperada"] in primeras
    # Cuenta lo que pidió el modelo, no lo que dejaron los controles: una «alta» rebajada también es un fallo
    return resultado.altas_rebajadas == 0 and all(h.confianza != ia.Confianza.ALTA for h in resultado.hipotesis)


def evaluar_hipotesis(casos: list[tuple[dict, ConciliacionArticulo]], llm: ProveedorLLM, pasadas: int) -> list[dict]:
    filas = []
    for caso, conciliacion in casos:
        for pasada in range(1, pasadas + 1):
            try:
                resultado, uso = ia.proponer_hipotesis(conciliacion, llm)
            except ErrorLLM as error:
                filas.append({"id": caso["id"], "pasada": pasada, "error": str(error)})
                continue
            filas.append(
                {
                    "id": caso["id"],
                    "pasada": pasada,
                    "deducible": caso["deducible"],
                    "esperada": caso["esperada"],
                    "acierto": _juzgar_hipotesis(caso, resultado),
                    "hipotesis": [h.model_dump(mode="json") for h in resultado.hipotesis],
                    "descartadas": resultado.descartadas,
                    "textos_descartados": resultado.textos_descartados,
                    "frases_descartadas": list(resultado.frases_descartadas),
                    "altas_rebajadas": resultado.altas_rebajadas,
                    "uso": _uso(uso),
                }
            )
    return filas


def evaluar_notas(notas: list[dict], llm: ProveedorLLM, pasadas: int) -> list[dict]:
    filas = []
    for numero, nota in enumerate(notas, start=1):
        for pasada in range(1, pasadas + 1):
            try:
                clasificacion, uso = ia.clasificar_nota(nota["nota"], llm)
            except ErrorLLM as error:
                filas.append({"nota": numero, "pasada": pasada, "error": str(error)})
                continue
            obtenida = clasificacion.causa.value if clasificacion.causa else None
            filas.append(
                {
                    "nota": numero,
                    "pasada": pasada,
                    "esperada": nota["esperada"],
                    "obtenida": obtenida,
                    "acierto": obtenida == nota["esperada"],
                    "uso": _uso(uso),
                }
            )
    return filas


def _uso(uso: Uso | None) -> dict | None:
    if uso is None:
        return None
    return {"tokens_entrada": uso.tokens_entrada, "tokens_salida": uso.tokens_salida, "segundos": uso.segundos, "coste_usd": uso.coste_usd}


def resumir(hipotesis: list[dict], notas: list[dict]) -> dict:
    validas_h = [f for f in hipotesis if "error" not in f]
    validas_n = [f for f in notas if "error" not in f]
    usos = [f["uso"] for f in (*validas_h, *validas_n) if f.get("uso")]
    deducibles = [f for f in validas_h if f["deducible"]]
    no_deducibles = [f for f in validas_h if not f["deducible"]]
    con_causa = [f for f in validas_n if f["esperada"] is not None]
    dudosas = [f for f in validas_n if f["esperada"] is None]
    return {
        "hipotesis": {
            "pasadas": len(validas_h),
            "errores": len(hipotesis) - len(validas_h),
            "deducibles_acertadas": f"{sum(f['acierto'] for f in deducibles)} de {len(deducibles)}",
            "no_deducibles_sin_confianza_alta": f"{sum(f['acierto'] for f in no_deducibles)} de {len(no_deducibles)}",
            "hipotesis_quitadas_por_los_controles": sum(f["descartadas"] for f in validas_h),
            "textos_quitados_por_los_controles": sum(f["textos_descartados"] for f in validas_h),
            "altas_rebajadas_por_los_controles": sum(f.get("altas_rebajadas", 0) for f in validas_h),
        },
        "notas": {
            "pasadas": len(validas_n),
            "errores": len(notas) - len(validas_n),
            "causa_correcta": f"{sum(f['acierto'] for f in con_causa)} de {len(con_causa)}",
            "dudosa_cuando_toca": f"{sum(f['acierto'] for f in dudosas)} de {len(dudosas)}",
            "causa_inventada_en_nota_dudosa": sum(1 for f in dudosas if f["obtenida"] is not None),
        },
        "coste_usd": round(sum(u["coste_usd"] for u in usos), 5),
        "segundos_por_llamada": round(sum(u["segundos"] for u in usos) / len(usos), 2) if usos else None,
        "coste_por_llamada_usd": round(sum(u["coste_usd"] for u in usos) / len(usos), 6) if usos else None,
    }


def _proveedor(nombre: str, modelo: str | None) -> ProveedorLLM:
    if nombre == "groq":
        return ProveedorGroq.desde_env(modelo) if modelo else ProveedorGroq.desde_env()
    return ProveedorAnthropic.desde_env(modelo) if modelo else ProveedorAnthropic.desde_env()


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reservados", action="store_true", help="usar los casos reservados")
    parser.add_argument("--proveedor", choices=("anthropic", "groq"), default="anthropic")
    parser.add_argument("--modelo", default=None)
    parser.add_argument("--pasadas", type=int, default=3)
    opciones = parser.parse_args(argumentos)
    conjunto = "reservados" if opciones.reservados else "ajuste"
    llm = _proveedor(opciones.proveedor, opciones.modelo)
    hipotesis = evaluar_hipotesis(construir_casos(conjunto), llm, opciones.pasadas)
    notas = evaluar_notas(leer_json("notas_reservadas" if opciones.reservados else "notas_ajuste"), llm, opciones.pasadas)
    resumen = resumir(hipotesis, notas)
    modelo = getattr(llm, "modelo", opciones.proveedor).replace("/", "-")
    nombre = f"{date.today():%Y-%m-%d}_demo02_{conjunto}_{modelo}_{ia.VERSION_PROMPT_HIPOTESIS}_{ia.VERSION_PROMPT_NOTA}.json"
    CARPETA_RESULTADOS.mkdir(exist_ok=True)
    (CARPETA_RESULTADOS / nombre).write_text(
        json.dumps({"resumen": resumen, "hipotesis": hipotesis, "notas": notas}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    print(json.dumps(resumen, ensure_ascii=False, indent=1))
    print(f"Detalle en {CARPETA_RESULTADOS / nombre}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
