"""Capa: evaluación. Pasa los casos de `casos/` por las reglas y cuenta discrepancias perdidas y falsos avisos.

Cada discrepancia se compara por (comparación, tipo, línea, gravedad). Lo más importante: ninguna perdida.

Uso, desde la raíz del repositorio:
    .venv\\Scripts\\python -m demos.demo_01_verificacion_entradas.evaluacion
"""

import json
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from comun.adaptadores import csv_adapter
from comun.modelo import Albaran, DatosErp, EstadoEntrada, StockUbicacion
from demos.demo_01_verificacion_entradas.logica import ResultadoCadena, verificar_cadena

CARPETA_CASOS = Path(__file__).parent / "casos"
CARPETA_CSV = Path(__file__).parents[2] / "datos_ficticios" / "csv"

Clave = tuple[str, str, str, str]


@dataclass(frozen=True)
class Caso:
    caso: int
    descripcion: str
    pedido: str | None
    entrada: str | None
    albaran: Albaran | None
    esperado: tuple[Clave, ...]


@dataclass(frozen=True)
class DatosEvaluacion:
    erp: DatosErp
    stock_inicial: tuple[StockUbicacion, ...]


@dataclass(frozen=True)
class ResultadoCaso:
    caso: Caso
    detectadas: tuple[Clave, ...]
    perdidas: tuple[Clave, ...]
    falsos_avisos: tuple[Clave, ...]


def _leer_caso(ruta: Path) -> Caso:
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    return Caso(
        caso=datos["caso"],
        descripcion=datos["descripcion"],
        pedido=datos["pedido"],
        entrada=datos["entrada"],
        albaran=Albaran.model_validate(datos["albaran"]) if datos["albaran"] else None,
        esperado=tuple((d["comparacion"], d["tipo"], d["linea"], d["gravedad"]) for d in datos["esperado"]),
    )


def cargar_casos(carpeta: Path = CARPETA_CASOS) -> tuple[Caso, ...]:
    return tuple(sorted((_leer_caso(r) for r in carpeta.glob("caso_*/caso.json")), key=lambda c: c.caso))


def cargar_datos(carpeta: Path = CARPETA_CSV) -> DatosEvaluacion:
    return DatosEvaluacion(erp=csv_adapter.leer(carpeta), stock_inicial=csv_adapter.leer_stock(carpeta / "stock_inicial.csv"))


def verificar(caso: Caso, datos: DatosEvaluacion) -> ResultadoCadena:
    """Una entrada contabilizada se compara con el stock de antes de contabilizar y con el actual."""
    pedido = next((p for p in datos.erp.pedidos if p.numero == caso.pedido), None)
    entrada = next((e for e in datos.erp.entradas if e.numero == caso.entrada), None)
    contabilizada = entrada is not None and entrada.estado == EstadoEntrada.CONTABILIZADA
    return verificar_cadena(
        datos.erp.articulos,
        datos.erp.ubicaciones,
        pedido,
        caso.albaran,
        entrada,
        stock_antes=datos.stock_inicial if contabilizada else datos.erp.stock,
        stock_real=datos.erp.stock if contabilizada else None,
    )


def evaluar(caso: Caso, datos: DatosEvaluacion) -> ResultadoCaso:
    detectadas = tuple(
        (d.comparacion.value, str(d.tipo), d.linea, d.gravedad.value) for d in verificar(caso, datos).discrepancias
    )
    esperadas, encontradas = Counter(caso.esperado), Counter(detectadas)
    return ResultadoCaso(
        caso=caso,
        detectadas=detectadas,
        perdidas=tuple((esperadas - encontradas).elements()),
        falsos_avisos=tuple((encontradas - esperadas).elements()),
    )


def main() -> int:
    datos = cargar_datos()
    resultados = [evaluar(caso, datos) for caso in cargar_casos()]
    for r in resultados:
        estado = "OK   " if not (r.perdidas or r.falsos_avisos) else "FALLO"
        print(f"{estado} caso {r.caso.caso:2d}: {r.caso.descripcion}")
        for clave in r.perdidas:
            print(f"        perdida: {clave}")
        for clave in r.falsos_avisos:
            print(f"        falso aviso: {clave}")
    esperadas = sum(len(r.caso.esperado) for r in resultados)
    perdidas = sum(len(r.perdidas) for r in resultados)
    falsos = sum(len(r.falsos_avisos) for r in resultados)
    print(f"\nCasos: {len(resultados)} | discrepancias esperadas: {esperadas} | perdidas: {perdidas} | falsos avisos: {falsos}")
    return 0 if perdidas == falsos == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
