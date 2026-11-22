"""Capa: evaluación. Pasa el escenario por las reglas, leyendo solo CSV, y lo compara con lo esperado.

Compara, variante a variante, los avisos (tipo, stock de antes, unidades, documentos y horas), el contador en los
momentos previstos y las líneas de las listas de bajada, en su orden. Lo esperado se escribió a mano en el escenario
(Fase 1): mide que las reglas hacen lo previsto, no su acierto con datos reales.

Uso, desde la raíz del repositorio:
    .venv\\Scripts\\python -m demos.demo_03_aviso_llegadas.evaluacion
"""

import csv
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

from comun.adaptadores import csv_adapter
from comun.modelo import ModeloInmutable
from datos_ficticios.exportar_csv import formatear_cantidad
from datos_ficticios.llegadas.exportar_csv import CARPETA_CSV
from demos.demo_03_aviso_llegadas import avisos, bajada, configuracion, disparador
from demos.demo_03_aviso_llegadas.modelo import Aviso, ListaBajada

SEPARADOR = ";"


class Caso(ModeloInmutable):
    numero: int
    titulo: str
    bien: bool


class Informe(ModeloInmutable):
    variantes_esperadas: int
    variantes_iguales: int
    perdidas: tuple[str, ...]
    falsas: tuple[str, ...]
    distintas: tuple[str, ...]
    contador_momentos: int
    contador_iguales: int
    contador_fallos: tuple[str, ...]
    lineas_de_bajada_esperadas: int
    lineas_de_bajada_iguales: int
    bajada_fallos: tuple[str, ...]
    casos: tuple[Caso, ...]

    @property
    def todo_bien(self) -> bool:
        return all(c.bien for c in self.casos) and not (
            self.perdidas or self.falsas or self.distintas or self.contador_fallos or self.bajada_fallos
        )


def _filas(ruta: Path) -> list[dict[str, str]]:
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        return list(csv.DictReader(archivo, delimiter=SEPARADOR))


def _fecha(valor: datetime) -> str:
    return valor.isoformat(sep=" ", timespec="seconds")


def _filas_de_avisos(resultado: tuple[Aviso, ...]) -> Counter:
    """Una fila por variante avisada, con el mismo texto que `avisos_esperados.csv`."""
    return Counter(
        (
            a.modelo,
            a.familia or "",
            v.ref_interna,
            v.tipo.value,
            formatear_cantidad(v.stock_antes),
            formatear_cantidad(v.unidades_recibidas),
            " ".join(v.documentos),
            _fecha(v.llegada),
            _fecha(a.creado),
            _fecha(a.actualizado),
        )
        for a in resultado
        for v in a.variantes
    )


def _esperadas(carpeta: Path) -> Counter:
    return Counter(
        (
            f["modelo"],
            f["familia"],
            f["ref_interna"],
            f["tipo"],
            f["stock_antes"],
            f["unidades_recibidas"],
            f["documentos"],
            f["llegada"],
            f["creado"],
            f["actualizado"],
        )
        for f in _filas(carpeta / "avisos_esperados.csv")
    )


def _comparar_avisos(esperadas: Counter, obtenidas: Counter) -> tuple[int, tuple[str, ...], tuple[str, ...], tuple[str, ...]]:
    """Iguales, perdidas (no avisadas), falsas (avisadas de más) y distintas (avisadas con otros datos)."""
    sobran, faltan = obtenidas - esperadas, esperadas - obtenidas
    refs_que_faltan = {fila[2] for fila in faltan.elements()}
    refs_que_sobran = [fila[2] for fila in sobran.elements()]
    distintas = sorted(refs_que_faltan & set(refs_que_sobran))
    perdidas = sorted(refs_que_faltan - set(distintas))
    falsas = sorted(set(refs_que_sobran) - set(distintas))
    return (esperadas & obtenidas).total(), tuple(perdidas), tuple(falsas), tuple(distintas)


def _filas_de_bajada(listas: tuple[ListaBajada, ...]) -> list[tuple[str, ...]]:
    return [(l.dia.isoformat(), l.familia, linea.ref_interna, str(linea.cantidad)) for l in listas for linea in l.lineas]


def _fallos_de_bajada(obtenidas: list[tuple[str, ...]], esperadas: list[tuple[str, ...]]) -> list[str]:
    """Variantes de las líneas que sobran, faltan o están fuera de su sitio: un fallo de orden también cuenta."""
    fuera_de_sitio = {o[2] for o, e in zip(obtenidas, esperadas) if o != e} | {e[2] for o, e in zip(obtenidas, esperadas) if o != e}
    distintas = {fila[2] for fila in set(obtenidas) ^ set(esperadas)}
    de_mas_o_de_menos = {fila[2] for fila in (obtenidas[len(esperadas):] + esperadas[len(obtenidas):])}
    return sorted(fuera_de_sitio | distintas | de_mas_o_de_menos)


def _casos(carpeta: Path, con_fallo: set[str], contador_bien: bool) -> tuple[Caso, ...]:
    """Un caso va bien si ninguna diferencia toca sus referencias (modelo o variante). Sin referencias, manda el contador."""
    casos = []
    for f in _filas(carpeta / "casos.csv"):
        referencias = f["referencias"].split()
        # Una referencia del caso es un modelo («CIR») o una variante («CIR-M-NEG»)
        afectado = any(ref == r or ref.startswith(f"{r}-") for ref in con_fallo for r in referencias)
        casos.append(Caso(numero=int(f["numero"]), titulo=f["titulo"], bien=not afectado and (bool(referencias) or contador_bien)))
    return tuple(casos)


def evaluar(carpeta: Path) -> Informe:
    datos = csv_adapter.leer_llegadas(carpeta)
    config = configuracion.leer(carpeta)
    respuestas = configuracion.leer_respuestas(carpeta / "respuestas.csv")
    llegadas = disparador.llegadas(datos, config.minimos)
    fechas = [m.fecha for m in datos.movimientos] + [r.fecha for _, r in respuestas]
    if not fechas:
        raise ValueError("No hay movimientos ni respuestas que evaluar")
    fin = max(fechas)

    def avisos_en(momento: datetime) -> tuple[Aviso, ...]:
        return avisos.avisos_en(momento, llegadas, respuestas, datos.articulos, desde=config.puesta_en_marcha)

    esperadas = _esperadas(carpeta)
    iguales, perdidas, falsas, distintas = _comparar_avisos(esperadas, _filas_de_avisos(avisos_en(fin)))

    contador_fallos = []
    momentos = _filas(carpeta / "contador_esperado.csv")
    for f in momentos:
        obtenido = avisos.pendientes_de_revisar(avisos_en(datetime.fromisoformat(f["momento"])))
        if obtenido != int(f["pendientes"]):
            contador_fallos.append(f"{f['momento']}: {obtenido} en lugar de {f['pendientes']}")

    obtenidas = _filas_de_bajada(bajada.listas_de_bajada((r for _, r in respuestas), datos.articulos, config.calendario))
    esperadas_bajada = [(f["dia"], f["familia"], f["ref_interna"], f["cantidad"]) for f in _filas(carpeta / "bajadas_esperadas.csv")]
    bajada_fallos = _fallos_de_bajada(obtenidas, esperadas_bajada)
    lineas_iguales = sum(1 for o, e in zip(obtenidas, esperadas_bajada) if o == e)

    con_fallo = set(perdidas) | set(falsas) | set(distintas) | set(bajada_fallos)
    return Informe(
        variantes_esperadas=esperadas.total(),
        variantes_iguales=iguales,
        perdidas=perdidas,
        falsas=falsas,
        distintas=distintas,
        contador_momentos=len(momentos),
        contador_iguales=len(momentos) - len(contador_fallos),
        contador_fallos=tuple(contador_fallos),
        lineas_de_bajada_esperadas=len(esperadas_bajada),
        lineas_de_bajada_iguales=lineas_iguales,
        bajada_fallos=tuple(bajada_fallos),
        casos=_casos(carpeta, con_fallo, not contador_fallos),
    )


def imprimir(informe: Informe) -> None:
    print(f"Variantes avisadas: {informe.variantes_iguales} de {informe.variantes_esperadas} iguales")
    for nombre, refs in (("perdidas", informe.perdidas), ("falsas", informe.falsas), ("con otros datos", informe.distintas)):
        print(f"  {nombre}: {', '.join(refs) or 'ninguna'}")
    print(f"Contador: {informe.contador_iguales} de {informe.contador_momentos} momentos")
    for fallo in informe.contador_fallos:
        print(f"  {fallo}")
    print(f"Listas de bajada: {informe.lineas_de_bajada_iguales} de {informe.lineas_de_bajada_esperadas} líneas iguales y en su orden")
    for fallo in informe.bajada_fallos:
        print(f"  distinta: {fallo}")
    for caso in informe.casos:
        print(f"  {'OK   ' if caso.bien else 'FALLO'}  caso {caso.numero}: {caso.titulo}")
    print("Resultado: todo lo esperado" if informe.todo_bien else "Resultado: hay diferencias")


def main() -> int:
    informe = evaluar(CARPETA_CSV)
    imprimir(informe)
    return 0 if informe.todo_bien else 1


if __name__ == "__main__":
    sys.exit(main())
