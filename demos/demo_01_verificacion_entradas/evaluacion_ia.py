"""Capa: evaluación. Mide la IA con los albaranes de texto y PDF de cada caso.

Por cada albarán: lee el texto, extrae con IA, empareja con IA lo que las reglas no reconocen y pasa la cadena.
Mide:
- campos acertados frente al albarán estructurado a mano del `caso.json`;
- datos inventados: un valor donde la respuesta correcta era null; debe ser siempre 0;
- discrepancias perdidas y falsos avisos de la cadena;
- tiempo y coste por albarán, con los tokens que devuelve el proveedor.

Los casos reservados (`--reservados`) no se usan para ajustar los prompts: dan la medida honesta.

Uso, desde la raíz del repositorio (necesita ANTHROPIC_API_KEY en .env; con --proveedor groq, GROQ_API_KEY):
    .venv\\Scripts\\python -m demos.demo_01_verificacion_entradas.evaluacion_ia
    .venv\\Scripts\\python -m demos.demo_01_verificacion_entradas.evaluacion_ia --reservados
"""

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from comun.llm import (
    MODELO_ANTHROPIC_POR_DEFECTO,
    MODELO_GROQ_POR_DEFECTO,
    ErrorLLM,
    ProveedorAnthropic,
    ProveedorGroq,
    ProveedorLLM,
)
from comun.modelo import Albaran, Gravedad
from demos.demo_01_verificacion_entradas import ia
from demos.demo_01_verificacion_entradas.evaluacion import (
    CARPETA_CASOS,
    CARPETA_RESERVADOS,
    Caso,
    DatosEvaluacion,
    ResultadoCaso,
    cargar_casos,
    cargar_datos,
    claves,
    comparar,
    verificar,
)
from demos.demo_01_verificacion_entradas.logica import posiciones_sin_identificar

FORMATOS = ("txt", "pdf")
CAMPOS_LINEA = ("ref_proveedor", "ean", "talla", "color", "cantidad")
CAMPOS_DOCUMENTO = ("numero", "pedido_base")
CARPETA_RESULTADOS = Path(__file__).parent / "resultados"


@dataclass(frozen=True)
class ResultadoIA:
    caso: int
    formato: str
    aciertos: int
    campos: int
    campos_fallados: tuple[str, ...]
    inventados: int
    cadena: ResultadoCaso
    segundos: float
    coste_usd: float
    tokens: int
    textos: tuple[tuple[str, str, str], ...] = ()
    """(discrepancia, explicación, pregunta) para que una persona revise la redacción."""
    textos_sin_redactar: int = 0


def _normalizar(valor: object) -> object:
    if isinstance(valor, str):
        return valor.strip().lower()
    if isinstance(valor, (int, float)):
        return float(valor)
    return valor


def comparar_campos(verdad: Albaran, extraido: Albaran) -> tuple[int, int, tuple[str, ...], int]:
    """Devuelve aciertos, campos, campos fallados e inventados (valor donde la respuesta era null)."""
    pares = [(campo, getattr(verdad, campo), getattr(extraido, campo)) for campo in CAMPOS_DOCUMENTO]
    for numero in range(max(len(verdad.lineas), len(extraido.lineas))):
        linea_verdad = verdad.lineas[numero] if numero < len(verdad.lineas) else None
        linea_extraida = extraido.lineas[numero] if numero < len(extraido.lineas) else None
        for campo in CAMPOS_LINEA:
            pares.append(
                (
                    f"linea {numero + 1}: {campo}",
                    getattr(linea_verdad, campo) if linea_verdad else None,
                    getattr(linea_extraida, campo) if linea_extraida else None,
                )
            )
    fallados = tuple(nombre for nombre, v, e in pares if _normalizar(v) != _normalizar(e))
    inventados = sum(1 for _, v, e in pares if v is None and e is not None)
    return len(pares) - len(fallados), len(pares), fallados, inventados


def _leer_albaran(carpeta: Path, caso: Caso, formato: str) -> str:
    ruta = carpeta / f"caso_{caso.caso:02d}" / f"albaran.{formato}"
    return ruta.read_text(encoding="utf-8") if formato == "txt" else ia.texto_de_pdf(ruta)


def evaluar_caso(caso: Caso, formato: str, datos: DatosEvaluacion, llm: ProveedorLLM, carpeta: Path) -> ResultadoIA:
    albaran, uso_extraccion = ia.extraer_albaran(_leer_albaran(carpeta, caso, formato), llm)
    pedido = next((p for p in datos.erp.pedidos if p.numero == caso.pedido), None)
    candidatos = tuple(a for a in datos.erp.articulos if pedido is None or a.proveedor == pedido.proveedor)
    pendientes = [
        (p, ia.describir_linea(albaran.lineas[p - 1])) for p in posiciones_sin_identificar(albaran, datos.erp.articulos)
    ]
    emparejados, uso_emparejamiento = ia.emparejar_lineas(pendientes, candidatos, llm)
    resultado = verificar(caso, datos, albaran, {p: (e.ref_interna, e.confianza) for p, e in emparejados.items()})
    redactadas, uso_redaccion = ia.redactar(resultado.discrepancias, llm, datos.erp.articulos)
    a_revisar = [d for d in redactadas if d.gravedad != Gravedad.INFORMATIVA]
    aciertos, campos, fallados, inventados = comparar_campos(caso.albaran, albaran)
    usos = [u for u in (uso_extraccion, uso_emparejamiento, uso_redaccion) if u]
    return ResultadoIA(
        caso=caso.caso,
        formato=formato,
        aciertos=aciertos,
        campos=campos,
        campos_fallados=fallados,
        inventados=inventados,
        cadena=comparar(caso, claves(resultado), caso.esperado if caso.esperado_con_ia is None else caso.esperado_con_ia),
        segundos=sum(u.segundos for u in usos),
        coste_usd=sum(u.coste_usd for u in usos),
        tokens=sum(u.tokens_entrada + u.tokens_salida for u in usos),
        textos=tuple((f"{d.tipo} {d.linea}", d.explicacion, d.pregunta_proveedor) for d in a_revisar),
        textos_sin_redactar=sum(1 for d in a_revisar if not d.explicacion),
    )


def _imprimir(r: ResultadoIA) -> None:
    correcto = not (r.campos_fallados or r.inventados or r.cadena.perdidas or r.cadena.falsos_avisos)
    print(f"{'OK   ' if correcto else 'FALLO'} caso {r.caso:3d} {r.formato}: {r.aciertos}/{r.campos} campos, {r.segundos:.1f} s")
    for detalle in (*r.campos_fallados, *(f"perdida {c}" for c in r.cadena.perdidas), *(f"falso aviso {c}" for c in r.cadena.falsos_avisos)):
        print(f"        {detalle}")


def resumir(resultados: list[ResultadoIA], errores: int) -> dict:
    total = len(resultados) or 1
    return {
        "albaranes": len(resultados),
        "errores_del_proveedor": errores,
        "campos_acertados_pct": round(100 * sum(r.aciertos for r in resultados) / max(1, sum(r.campos for r in resultados)), 1),
        "datos_inventados": sum(r.inventados for r in resultados),
        "discrepancias_perdidas": sum(len(r.cadena.perdidas) for r in resultados),
        "falsos_avisos": sum(len(r.cadena.falsos_avisos) for r in resultados),
        "textos_sin_redactar": sum(r.textos_sin_redactar for r in resultados),
        "segundos_por_albaran": round(sum(r.segundos for r in resultados) / total, 2),
        "coste_usd_por_albaran": round(sum(r.coste_usd for r in resultados) / total, 6),
        "coste_usd_total": round(sum(r.coste_usd for r in resultados), 6),
    }


def main() -> int:
    argumentos = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    argumentos.add_argument("--reservados", action="store_true", help="evalúa los 4 casos reservados")
    argumentos.add_argument("--repeticiones", type=int, default=1)
    # Por defecto, Claude Haiku 5.5 (D-014); Groq queda como alternativa
    argumentos.add_argument("--proveedor", choices=("anthropic", "groq"), default="anthropic")
    argumentos.add_argument("--modelo", help="por defecto, el del proveedor")
    argumentos.add_argument("--formatos", nargs="+", default=list(FORMATOS), choices=FORMATOS)
    opciones = argumentos.parse_args()

    carpeta = CARPETA_RESERVADOS if opciones.reservados else CARPETA_CASOS
    casos = [c for c in cargar_casos(carpeta) if c.albaran]
    if opciones.proveedor == "anthropic":
        opciones.modelo = opciones.modelo or MODELO_ANTHROPIC_POR_DEFECTO
        llm = ProveedorAnthropic.desde_env(opciones.modelo)
    else:
        opciones.modelo = opciones.modelo or MODELO_GROQ_POR_DEFECTO
        llm = ProveedorGroq.desde_env(opciones.modelo)
    datos = cargar_datos()
    resultados, errores = [], 0
    for _ in range(opciones.repeticiones):
        for caso in casos:
            for formato in opciones.formatos:
                try:
                    resultado = evaluar_caso(caso, formato, datos, llm, carpeta)
                except (ErrorLLM, KeyError, TypeError, ValueError) as error:
                    # Una respuesta inservible cuenta como error y no para la evaluación; ValueError cubre pydantic
                    errores += 1
                    print(f"ERROR caso {caso.caso:3d} {formato}: {type(error).__name__}: {str(error)[:200]}")
                    continue
                resultados.append(resultado)
                _imprimir(resultado)
    resumen = {
        "fecha": datetime.now().isoformat(timespec="minutes"),
        "modelo": opciones.modelo,
        "conjunto": "reservados" if opciones.reservados else "casos",
        "prompts": [ia.VERSION_PROMPT_EXTRACCION, ia.VERSION_PROMPT_EMPAREJAMIENTO, ia.VERSION_PROMPT_REDACCION],
        "repeticiones": opciones.repeticiones,
        **resumir(resultados, errores),
        "nota_coste": "mínimo: no incluye lo cobrado en albaranes que acabaron en error",
    }
    CARPETA_RESULTADOS.mkdir(exist_ok=True)
    marca_de_tiempo = resumen["fecha"].replace(":", "")
    nombre = f"{marca_de_tiempo}_{resumen['conjunto']}_{opciones.modelo.split('/')[-1]}_{ia.VERSION_PROMPT_EXTRACCION}.json"
    (CARPETA_RESULTADOS / nombre).write_text(
        json.dumps({**resumen, "detalle": [asdict(r) | {"cadena": None} for r in resultados]}, ensure_ascii=False, indent=2, default=str)
        + "\n",
        encoding="utf-8",
    )
    print("\n" + "\n".join(f"{clave}: {valor}" for clave, valor in resumen.items()))
    # Con errores, las métricas solo cubren parte de los albaranes: no es un resultado limpio
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
