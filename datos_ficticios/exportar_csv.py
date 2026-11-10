"""Capa: lógica. Exporta el catálogo ficticio a CSV, la fuente de la demo sin ERP.

Punto y coma y UTF-8 con BOM, para que Excel en español abra bien columnas y tildes.

Uso, desde la raíz del repositorio:
    .venv\\Scripts\\python -m datos_ficticios.exportar_csv
"""

import csv
from collections.abc import Iterable
from pathlib import Path

from comun.modelo import StockUbicacion
from datos_ficticios import catalogo

SEPARADOR = ";"
CARPETA_CSV = Path(__file__).parent / "csv"


def _cantidad(valor: float) -> str:
    return f"{valor:g}"


def _escribir(ruta: Path, columnas: tuple[str, ...], filas: Iterable[tuple]) -> None:
    with ruta.open("w", encoding="utf-8-sig", newline="") as archivo:
        escritor = csv.writer(archivo, delimiter=SEPARADOR, lineterminator="\n")
        escritor.writerow(columnas)
        escritor.writerows(filas)


def _filas_stock(stock: Iterable[StockUbicacion]) -> Iterable[tuple]:
    return ((s.ref_interna, s.ubicacion, _cantidad(s.cantidad)) for s in stock)


def exportar(carpeta: Path) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    _escribir(carpeta / "proveedores.csv", ("codigo", "nombre"), ((p.codigo, p.nombre) for p in catalogo.proveedores()))
    _escribir(
        carpeta / "articulos.csv",
        ("ref_interna", "ref_proveedor", "descripcion", "talla", "color", "ean", "proveedor", "modelo"),
        (
            (a.ref_interna, a.ref_proveedor, a.descripcion, a.talla, a.color, a.ean, a.proveedor, a.modelo)
            for a in catalogo.articulos()
        ),
    )
    _escribir(carpeta / "ubicaciones.csv", ("codigo", "almacen"), ((u.codigo, u.almacen) for u in catalogo.ubicaciones()))
    _escribir(
        carpeta / "pedidos.csv",
        ("numero", "proveedor", "almacen", "ref_interna", "cantidad"),
        (
            (p.numero, p.proveedor, p.almacen, l.ref_interna, _cantidad(l.cantidad))
            for p in catalogo.pedidos()
            for l in p.lineas
        ),
    )
    _escribir(
        carpeta / "entradas.csv",
        ("numero", "estado", "pedido_base", "ref_interna", "cantidad", "ubicacion"),
        (
            (e.numero, e.estado.value, e.pedido_base or "", l.ref_interna, _cantidad(l.cantidad), l.ubicacion)
            for e in catalogo.entradas()
            for l in e.lineas
        ),
    )
    columnas_stock = ("ref_interna", "ubicacion", "cantidad")
    _escribir(carpeta / "stock_inicial.csv", columnas_stock, _filas_stock(catalogo.stock_inicial()))
    _escribir(carpeta / "stock_final.csv", columnas_stock, _filas_stock(catalogo.stock_final()))
    _escribir(
        carpeta / "casos_entrada.csv",
        ("numero", "caso", "descripcion"),
        ((numero, c.caso, c.descripcion) for numero, c in catalogo.CASOS_ENTRADA.items()),
    )


if __name__ == "__main__":
    exportar(CARPETA_CSV)
    print(f"CSV exportados en {CARPETA_CSV}")
