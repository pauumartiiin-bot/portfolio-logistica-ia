"""Capa: evaluación. Pasa las tres hojas del escenario por las reglas y lo compara con `casos/esperados.json`.

Por cada línea de las hojas compara la previsión antes de contar, el veredicto después, los documentos de cada
explicación, los patrones, las unidades sin explicar y las acciones propuestas. Además comprueba que ningún
documento ni variante citados sea inventado. Los casos se diseñaron junto con las reglas: mide que las reglas
hacen lo previsto, no su acierto con hojas reales.

Uso, desde la raíz del repositorio:
    .venv\\Scripts\\python -m demos.demo_02_conciliacion_negativos.evaluacion
    .venv\\Scripts\\python -m demos.demo_02_conciliacion_negativos.evaluacion --fuente odoo

Con `--fuente odoo`, los artículos, el stock y los movimientos se leen de la base de la demo 02 en solo lectura;
la hoja de negativos y el recuento siguen saliendo del CSV, como en la realidad (los pasa la oficina y los teclea
la persona).
"""

import argparse
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

from comun.adaptadores import csv_adapter, odoo_adapter
from comun.modelo import DatosErp, EstadoMovimiento, ModeloInmutable
from demos.demo_02_conciliacion_negativos.conciliacion import (
    Accion,
    ConciliacionArticulo,
    Opcion,
    OrigenExplicacion,
    Prevision,
    Veredicto,
    conciliar_hoja,
)

CARPETA_CSV = Path(__file__).parents[2] / "datos_ficticios" / "negativos" / "csv"
ARCHIVO_ESPERADOS = Path(__file__).parent / "casos" / "esperados.json"
VARIABLE_BASE_ODOO = "ODOO_DB_NEGATIVOS"
VARIABLE_CLAVE_ODOO = "ODOO_API_KEY_LECTURA_NEGATIVOS"
PERIODO_DESDE = datetime(2026, 3, 1)
"""El primer día que trae la exportación del ERP del escenario (datos_ficticios/negativos)."""
EXPLICADOS_ANTES = {Prevision.EXPLICADO, Prevision.YA_RESUELTO}
EXPLICADOS_DESPUES = {Veredicto.EXPLICADO, Veredicto.PATRON_CONOCIDO, Veredicto.YA_RESUELTO}


class PatronEsperado(ModeloInmutable):
    origen: OrigenExplicacion
    unidades: float
    variante: str | None = None


class Esperado(ModeloInmutable):
    caso: int | None = None
    """Número de caso de evaluación; vacío en las líneas que no son ningún caso concreto."""
    descripcion: str
    antes: Prevision
    opciones_antes: tuple[tuple[str, ...], ...] = ()
    fisico_esperado: float | None = None
    despues: Veredicto
    opciones: tuple[tuple[str, ...], ...] = ()
    patrones: tuple[PatronEsperado, ...] = ()
    sin_explicar: float | None = None
    acciones: tuple[Accion, ...] = ()
    sin_punto_de_partida: bool = False


class Fallo(ModeloInmutable):
    codigo: str
    campo: str
    esperado: str
    obtenido: str


class Informe(ModeloInmutable):
    lineas: int
    codigos_conocidos: int
    fallos: tuple[Fallo, ...]
    citas_inexistentes: tuple[str, ...]
    explicados_antes: int
    explicados_despues: int
    previos: tuple[ConciliacionArticulo, ...]
    finales: tuple[ConciliacionArticulo, ...]

    @property
    def correcto(self) -> bool:
        return not self.fallos and not self.citas_inexistentes


def leer_esperados(ruta: Path = ARCHIVO_ESPERADOS) -> dict[str, Esperado]:
    return {codigo: Esperado.model_validate(valor) for codigo, valor in json.loads(ruta.read_text(encoding="utf-8")).items()}


def leer_de_odoo(lector: odoo_adapter.Lector | None = None) -> DatosErp:
    """Los datos del ERP de la base de la demo 02, desde el primer día del periodo del escenario."""
    lector = lector or odoo_adapter.LectorOdoo.desde_env(VARIABLE_BASE_ODOO, VARIABLE_CLAVE_ODOO)
    return odoo_adapter.leer_negativos(lector, PERIODO_DESDE)


def conciliar_escenario(
    carpeta: Path = CARPETA_CSV, datos: DatosErp | None = None
) -> tuple[DatosErp, tuple[ConciliacionArticulo, ...], tuple[ConciliacionArticulo, ...]]:
    """Las tres hojas, antes y después del recuento. Sin `datos`, el ERP también se lee de los CSV."""
    datos = datos or csv_adapter.leer_negativos(carpeta)
    hojas = csv_adapter.leer_hojas_negativos(carpeta / "hojas_negativos.csv")
    recuentos = {r.hoja: r for r in csv_adapter.leer_recuentos(carpeta / "recuentos.csv")}
    previos = tuple(r for hoja in hojas for r in conciliar_hoja(hoja, datos))
    finales = tuple(r for hoja in hojas for r in conciliar_hoja(hoja, datos, recuentos.get(hoja.nombre)))
    return datos, previos, finales


def _referencias(opciones: tuple[Opcion, ...]) -> tuple[tuple[str, ...], ...]:
    return tuple(tuple(e.referencia for e in opcion) for opcion in opciones)


def _patrones(resultado: ConciliacionArticulo) -> tuple[PatronEsperado, ...]:
    return tuple(PatronEsperado(origen=p.origen, unidades=p.unidades, variante=p.variante) for p in resultado.patrones)


def comparar(codigo: str, esperado: Esperado, previo: ConciliacionArticulo, final: ConciliacionArticulo) -> tuple[Fallo, ...]:
    comprobaciones = (
        ("previsión", esperado.antes, previo.prevision),
        ("opciones antes", esperado.opciones_antes, _referencias(previo.opciones_previas)),
        ("físico esperado", esperado.fisico_esperado, previo.fisico_esperado),
        ("veredicto", esperado.despues, final.veredicto),
        ("opciones", esperado.opciones, _referencias(final.opciones)),
        ("patrones", esperado.patrones, _patrones(final)),
        ("sin explicar", esperado.sin_explicar, final.sin_explicar),
        ("acciones", esperado.acciones, final.acciones),
        ("sin punto de partida", esperado.sin_punto_de_partida, final.sin_punto_de_partida),
    )
    return tuple(
        Fallo(codigo=codigo, campo=campo, esperado=str(valor_esperado), obtenido=str(obtenido))
        for campo, valor_esperado, obtenido in comprobaciones
        if valor_esperado != obtenido
    )


def citas_inexistentes(resultados: tuple[ConciliacionArticulo, ...], datos: DatosErp) -> tuple[str, ...]:
    """Cualquier cita que no salga de los datos: tiene que salir siempre vacío.

    Un documento citado tiene que estar pendiente y ser de ese mismo artículo, con sus mismas unidades.
    Una variante citada tiene que existir y ser del mismo modelo.
    """
    pendientes = {
        (m.ref_interna, m.documento, abs(m.cantidad)) for m in datos.movimientos if m.estado == EstadoMovimiento.PENDIENTE
    }
    modelos = {a.ref_interna: a.modelo for a in datos.articulos}
    citas = []
    for resultado in resultados:
        for opcion in (*resultado.opciones_previas, *resultado.opciones):
            citas += [
                f"{resultado.codigo}: {e.documento}"
                for e in opcion
                if (resultado.codigo, e.documento, e.unidades) not in pendientes
            ]
        citas += [
            f"{resultado.codigo}: {p.variante}"
            for p in resultado.patrones
            if p.variante and (p.variante not in modelos or modelos[p.variante] != modelos.get(resultado.codigo))
        ]
    return tuple(citas)


def evaluar(carpeta: Path = CARPETA_CSV, esperados: Path = ARCHIVO_ESPERADOS, datos: DatosErp | None = None) -> Informe:
    datos, previos, finales = conciliar_escenario(carpeta, datos)
    por_codigo_previo = {r.codigo: r for r in previos}
    por_codigo_final = {r.codigo: r for r in finales}
    fallos: list[Fallo] = []
    lista_esperada = leer_esperados(esperados)
    for codigo in sorted(set(lista_esperada) ^ set(por_codigo_final)):
        fallos.append(Fallo(codigo=codigo, campo="línea", esperado=str(codigo in lista_esperada), obtenido=str(codigo in por_codigo_final)))
    for codigo, esperado in lista_esperada.items():
        if codigo in por_codigo_final:
            fallos += comparar(codigo, esperado, por_codigo_previo[codigo], por_codigo_final[codigo])
    return Informe(
        lineas=len(finales),
        codigos_conocidos=sum(1 for r in finales if r.articulo is not None),
        fallos=tuple(fallos),
        citas_inexistentes=citas_inexistentes((*previos, *finales), datos),
        explicados_antes=sum(1 for r in previos if r.prevision in EXPLICADOS_ANTES),
        explicados_despues=sum(1 for r in finales if r.veredicto in EXPLICADOS_DESPUES and r.sin_explicar == 0),
        previos=previos,
        finales=finales,
    )


def _numero(valor: float | None) -> str:
    if valor is None:
        return "-"
    return str(int(valor)) if float(valor).is_integer() else f"{valor:g}"


def _imprimir(informe: Informe) -> None:
    previos = {r.codigo: r for r in informe.previos}
    print(f"{'Código':<12} {'Antes de contar':<19} {'Después':<19} {'Sin expl.':>9}  Acciones")
    for r in informe.finales:
        print(
            f"{r.codigo:<12} {previos[r.codigo].prevision.value:<19} {r.veredicto.value:<19} "
            f"{_numero(r.sin_explicar):>9}  {', '.join(a.value for a in r.acciones)}"
        )
    print()
    print("Veredictos:", dict(sorted(Counter(r.veredicto.value for r in informe.finales).items())))
    print(f"Explicados antes del recuento: {informe.explicados_antes} de {informe.codigos_conocidos}")
    print(f"Explicados después del recuento: {informe.explicados_despues} de {informe.codigos_conocidos}")
    print(f"Documentos o variantes citados que no existen: {len(informe.citas_inexistentes)}")
    for fallo in informe.fallos:
        print(f"  FALLO {fallo.codigo} · {fallo.campo}: esperado {fallo.esperado}, obtenido {fallo.obtenido}")
    for cita in informe.citas_inexistentes:
        print(f"  CITA INVENTADA {cita}")
    print("Resultado: todo lo esperado" if informe.correcto else "Resultado: hay diferencias")


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fuente", choices=("csv", "odoo"), default="csv", help="de dónde leer los datos del ERP")
    opciones = parser.parse_args(argumentos)
    informe = evaluar(datos=leer_de_odoo() if opciones.fuente == "odoo" else None)
    _imprimir(informe)
    return 0 if informe.correcto else 1


if __name__ == "__main__":
    sys.exit(main())
