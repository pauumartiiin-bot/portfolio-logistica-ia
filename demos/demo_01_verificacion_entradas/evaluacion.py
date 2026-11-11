"""Capa: evaluación. Pasa los casos de `casos/` por las reglas y cuenta discrepancias perdidas y falsos avisos.

Cada discrepancia se compara por (comparación, tipo, línea, gravedad). Lo más importante: ninguna perdida.

Uso, desde la raíz del repositorio:
    .venv\\Scripts\\python -m demos.demo_01_verificacion_entradas.evaluacion
    .venv\\Scripts\\python -m demos.demo_01_verificacion_entradas.evaluacion --fuente odoo
"""

import argparse
import json
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from comun.adaptadores import csv_adapter, odoo_adapter
from comun.modelo import Albaran, DatosErp, Entrada, EstadoEntrada, StockUbicacion
from demos.demo_01_verificacion_entradas.logica import ResultadoCadena, verificar_cadena

CARPETA_CASOS = Path(__file__).parent / "casos"
CARPETA_RESERVADOS = Path(__file__).parent / "casos_reservados"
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
    esperado_con_ia: tuple[Clave, ...] | None = None
    """Solo cuando la IA debe cambiar el resultado (caso 8: empareja la línea que las reglas no reconocen)."""


@dataclass(frozen=True)
class DatosEvaluacion:
    erp: DatosErp
    stock_inicial: tuple[StockUbicacion, ...]
    stock_antes_por_entrada: dict[str, tuple[StockUbicacion, ...]] = field(default_factory=dict)
    """Stock justo antes de validar cada entrada contabilizada; si falta, se usa `stock_inicial`."""


@dataclass(frozen=True)
class ResultadoCaso:
    caso: Caso
    detectadas: tuple[Clave, ...]
    perdidas: tuple[Clave, ...]
    falsos_avisos: tuple[Clave, ...]


def _claves(discrepancias: list[dict]) -> tuple[Clave, ...]:
    return tuple((d["comparacion"], d["tipo"], d["linea"], d["gravedad"]) for d in discrepancias)


def _leer_caso(ruta: Path) -> Caso:
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    return Caso(
        caso=datos["caso"],
        descripcion=datos["descripcion"],
        pedido=datos["pedido"],
        entrada=datos["entrada"],
        albaran=Albaran.model_validate(datos["albaran"]) if datos["albaran"] else None,
        esperado=_claves(datos["esperado"]),
        esperado_con_ia=_claves(datos["esperado_con_ia"]) if "esperado_con_ia" in datos else None,
    )


def cargar_casos(carpeta: Path = CARPETA_CASOS) -> tuple[Caso, ...]:
    return tuple(sorted((_leer_caso(r) for r in carpeta.glob("caso_*/caso.json")), key=lambda c: c.caso))


def cargar_datos(carpeta: Path = CARPETA_CSV) -> DatosEvaluacion:
    return DatosEvaluacion(erp=csv_adapter.leer(carpeta), stock_inicial=csv_adapter.leer_stock(carpeta / "stock_inicial.csv"))


def cargar_datos_odoo(lector: odoo_adapter.Lector | None = None) -> DatosEvaluacion:
    """Los mismos datos, leídos de Odoo: el stock de antes sale del historial de movimientos."""
    lector = lector or odoo_adapter.LectorOdoo.desde_env()
    return DatosEvaluacion(
        erp=odoo_adapter.leer(lector),
        stock_inicial=(),
        stock_antes_por_entrada=odoo_adapter.leer_stock_antes_de_entradas(lector),
    )


def stocks_para(datos: DatosEvaluacion, entrada: Entrada | None) -> tuple[tuple[StockUbicacion, ...], tuple[StockUbicacion, ...] | None]:
    """Stock de antes y stock real según el momento: una entrada contabilizada se compara con el de antes de
    contabilizar y con el actual; si no, el stock actual es el de antes y no hay control posterior."""
    if entrada is not None and entrada.estado == EstadoEntrada.CONTABILIZADA:
        return datos.stock_antes_por_entrada.get(entrada.numero, datos.stock_inicial), datos.erp.stock
    return datos.erp.stock, None


def verificar_documentos(
    datos: DatosEvaluacion,
    numero_pedido: str | None,
    numero_entrada: str | None,
    albaran: Albaran | None,
    emparejados_por_ia: dict[int, tuple[str, float]] | None = None,
) -> ResultadoCadena:
    pedido = next((p for p in datos.erp.pedidos if p.numero == numero_pedido), None)
    entrada = next((e for e in datos.erp.entradas if e.numero == numero_entrada), None)
    stock_antes, stock_real = stocks_para(datos, entrada)
    return verificar_cadena(
        datos.erp.articulos,
        datos.erp.ubicaciones,
        pedido,
        albaran,
        entrada,
        stock_antes=stock_antes,
        stock_real=stock_real,
        emparejados_por_ia=emparejados_por_ia,
    )


def verificar(
    caso: Caso,
    datos: DatosEvaluacion,
    albaran: Albaran | None = None,
    emparejados_por_ia: dict[int, tuple[str, float]] | None = None,
) -> ResultadoCadena:
    """`albaran` sustituye al del caso (por ejemplo, el que extrae la IA); sin él se usa el estructurado a mano."""
    return verificar_documentos(datos, caso.pedido, caso.entrada, albaran or caso.albaran, emparejados_por_ia)


def claves(resultado: ResultadoCadena) -> tuple[Clave, ...]:
    return tuple((d.comparacion.value, str(d.tipo), d.linea, d.gravedad.value) for d in resultado.discrepancias)


def comparar(caso: Caso, detectadas: tuple[Clave, ...], esperadas: tuple[Clave, ...]) -> ResultadoCaso:
    contadas_esperadas, contadas_detectadas = Counter(esperadas), Counter(detectadas)
    return ResultadoCaso(
        caso=caso,
        detectadas=detectadas,
        perdidas=tuple((contadas_esperadas - contadas_detectadas).elements()),
        falsos_avisos=tuple((contadas_detectadas - contadas_esperadas).elements()),
    )


def evaluar(caso: Caso, datos: DatosEvaluacion) -> ResultadoCaso:
    detectadas = claves(verificar(caso, datos))
    esperadas, encontradas = Counter(caso.esperado), Counter(detectadas)
    return ResultadoCaso(
        caso=caso,
        detectadas=detectadas,
        perdidas=tuple((esperadas - encontradas).elements()),
        falsos_avisos=tuple((encontradas - esperadas).elements()),
    )


def main() -> int:
    argumentos = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    argumentos.add_argument("--fuente", choices=("csv", "odoo"), default="csv")
    datos = cargar_datos_odoo() if argumentos.parse_args().fuente == "odoo" else cargar_datos()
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
