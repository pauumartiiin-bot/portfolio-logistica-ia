"""Capa: lógica. Tabla de la cadena para la pantalla: una fila por variante con las cuatro fuentes y un semáforo.

No decide nada nuevo: ordena lo que ya han calculado las reglas (`logica.py`) para que una persona lo lea de un
vistazo. El semáforo de cada fila es la peor gravedad de los avisos que la nombran.
"""

import hashlib
import json
import re
from collections import defaultdict

from comun.modelo import Albaran, Discrepancia, Gravedad, ModeloInmutable, StockUbicacion
from demos.demo_01_verificacion_entradas.evaluacion import DatosEvaluacion, stocks_para
from demos.demo_01_verificacion_entradas.logica import ResultadoCadena, leer_albaran

ORDEN_DE_GRAVEDAD = {Gravedad.INFORMATIVA: 1, Gravedad.AVISO: 2, Gravedad.GRAVE: 3}
COLORES = {None: "🟢", Gravedad.INFORMATIVA: "🔵", Gravedad.AVISO: "🟠", Gravedad.GRAVE: "🔴"}
SIN_COMPROBAR = "⚪"


class FilaCadena(ModeloInmutable):
    ref_interna: str
    descripcion: str
    talla: str
    color: str
    pedido: float | None = None
    albaran: float | None = None
    albaran_dudoso: bool = False
    entrada: float | None = None
    almacen: str | None = None
    stock_antes: float | None = None
    stock_despues: float | None = None
    stock_real: float | None = None
    gravedad: Gravedad | None = None
    comprobada: bool = False
    """Si la variante entró en alguna comparación. Sin comparar no hay verde: no se ha comprobado nada."""


def _a_json(parte: object) -> object:
    if isinstance(parte, ModeloInmutable):
        return parte.model_dump(mode="json")
    if isinstance(parte, (list, tuple)):
        return [_a_json(p) for p in parte]
    if isinstance(parte, dict):
        return {str(k): _a_json(v) for k, v in parte.items()}
    return parte


def huella(*partes: object) -> str:
    """Huella del contenido. Sirve de clave para guardar lo pedido a la IA: si cambia cualquier dato, cambia la
    clave y no se reutiliza una respuesta que era para otra cosa."""
    texto = json.dumps(_a_json(list(partes)), sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:16]


def semaforo(gravedad: Gravedad | None, comprobada: bool) -> str:
    if gravedad is None and not comprobada:
        return SIN_COMPROBAR
    return COLORES[gravedad]


def _peor(gravedades: list[Gravedad]) -> Gravedad | None:
    return max(gravedades, key=ORDEN_DE_GRAVEDAD.get, default=None)


def referencias_nombradas(discrepancia: Discrepancia, conocidas: set[str]) -> set[str]:
    """Variantes que aparecen en la línea, lo esperado o lo recibido de un aviso."""
    texto = " ".join(t for t in (discrepancia.linea, discrepancia.esperado, discrepancia.recibido) if t)
    return {ref for ref in conocidas if re.search(rf"(?<![\w-]){re.escape(ref)}(?![\w-])", texto)}


def _stock_por_almacen(stock: tuple[StockUbicacion, ...], almacenes: dict[str, str]) -> dict[tuple[str, str], float]:
    totales: dict[tuple[str, str], float] = defaultdict(float)
    for s in stock:
        totales[(s.ref_interna, almacenes.get(s.ubicacion, s.ubicacion))] += s.cantidad
    return dict(totales)


def _comprobadas(pedido, albaran, entrada, pedidas: set[str], en_albaran: set[str], registradas: set[str]) -> set[str]:
    """Variantes que han entrado en alguna de las comparaciones que se han podido hacer."""
    comprobadas: set[str] = set()
    if pedido and albaran:
        comprobadas |= pedidas | en_albaran
    if albaran and entrada:
        comprobadas |= en_albaran | registradas
    if pedido and entrada and entrada.pedido_base == pedido.numero:
        comprobadas |= pedidas | registradas
    return comprobadas


def construir_tabla(
    datos: DatosEvaluacion,
    numero_pedido: str | None,
    numero_entrada: str | None,
    albaran: Albaran | None,
    resultado: ResultadoCadena,
    emparejados_por_ia: dict[int, tuple[str, float]] | None = None,
) -> tuple[tuple[FilaCadena, ...], tuple[Discrepancia, ...]]:
    """Devuelve las filas por variante y, aparte, los avisos que no son de ninguna variante (del documento)."""
    articulos = {a.ref_interna: a for a in datos.erp.articulos}
    pedido = next((p for p in datos.erp.pedidos if p.numero == numero_pedido), None)
    entrada = next((e for e in datos.erp.entradas if e.numero == numero_entrada), None)
    pedidas = {l.ref_interna: l.cantidad for l in pedido.lineas} if pedido else {}
    en_albaran = leer_albaran(albaran, datos.erp.articulos, emparejados_por_ia)[0] if albaran else {}
    registradas: dict[str, float] = defaultdict(float)
    for linea in entrada.lineas if entrada else ():
        registradas[linea.ref_interna] += linea.cantidad
    refs = list(dict.fromkeys([*pedidas, *en_albaran, *registradas]))
    comprobadas = _comprobadas(pedido, albaran, entrada, set(pedidas), set(en_albaran), set(registradas))

    gravedades: dict[str, list[Gravedad]] = defaultdict(list)
    del_documento = []
    for d in resultado.discrepancias:
        nombradas = referencias_nombradas(d, set(articulos))
        for ref in nombradas:
            gravedades[ref].append(d.gravedad)
        if not nombradas:
            del_documento.append(d)

    almacenes = {u.codigo: u.almacen for u in datos.erp.ubicaciones}
    stock_antes, stock_real = stocks_para(datos, entrada)
    antes = _stock_por_almacen(stock_antes, almacenes)
    real = _stock_por_almacen(stock_real, almacenes) if stock_real is not None else None
    prevision = {p.ref_interna: p for p in resultado.prevision}

    filas = []
    for ref in refs:
        articulo = articulos[ref]
        prevista = prevision.get(ref)
        almacen = prevista.almacen if prevista else (pedido.almacen if pedido else None)
        filas.append(
            FilaCadena(
                ref_interna=ref,
                descripcion=articulo.descripcion,
                talla=articulo.talla,
                color=articulo.color,
                pedido=pedidas.get(ref),
                albaran=en_albaran.get(ref),
                albaran_dudoso=ref in en_albaran and en_albaran[ref] is None,
                entrada=registradas.get(ref),
                almacen=almacen,
                stock_antes=prevista.antes if prevista else antes.get((ref, almacen), 0) if almacen else None,
                stock_despues=prevista.despues if prevista else None,
                stock_real=real.get((ref, almacen), 0) if real is not None and almacen else None,
                gravedad=_peor(gravedades[ref]),
                comprobada=ref in comprobadas,
            )
        )
    return tuple(filas), tuple(del_documento)


def resumen_de_lectura(albaran: Albaran) -> str:
    """Lo que ha leído la IA, para comprobarlo de un vistazo contra el papel."""
    dudosas = sum(1 for l in albaran.lineas if l.campos_dudosos)
    partes = [
        f"Leído con IA: albarán {albaran.numero or '(sin número)'}",
        f"pedido citado {albaran.pedido_base or '(ninguno)'}",
        f"{len(albaran.lineas)} línea(s)",
    ]
    if dudosas:
        partes.append(f"{dudosas} con datos dudosos")
    return " · ".join(partes)
