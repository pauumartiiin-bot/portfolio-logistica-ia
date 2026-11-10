"""Capa: integración. Lee exportaciones CSV y las convierte al modelo común.

Formato: punto y coma, UTF-8 (con o sin BOM), una fila por línea de documento. Es el formato que genera
`datos_ficticios/exportar_csv.py`; otro ERP solo tendría que exportar estas mismas columnas.
"""

import csv
from pathlib import Path

from comun.modelo import (
    Articulo,
    DatosErp,
    Entrada,
    EstadoEntrada,
    LineaEntrada,
    LineaPedido,
    PedidoCompra,
    Proveedor,
    StockUbicacion,
    Ubicacion,
)

SEPARADOR = ";"


def _filas(ruta: Path) -> list[dict[str, str]]:
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        return list(csv.DictReader(archivo, delimiter=SEPARADOR))


def _vacio_a_none(valor: str) -> str | None:
    return valor or None


def _agrupar(filas: list[dict[str, str]], clave: str) -> dict[str, list[dict[str, str]]]:
    """Agrupa las líneas por documento, conservando el orden del archivo."""
    grupos: dict[str, list[dict[str, str]]] = {}
    for fila in filas:
        grupos.setdefault(fila[clave], []).append(fila)
    return grupos


def leer_stock(ruta: Path) -> tuple[StockUbicacion, ...]:
    return tuple(
        StockUbicacion(ref_interna=f["ref_interna"], ubicacion=f["ubicacion"], cantidad=float(f["cantidad"]))
        for f in _filas(ruta)
    )


def _leer_articulos(ruta: Path) -> tuple[Articulo, ...]:
    return tuple(
        Articulo(
            ref_interna=f["ref_interna"],
            ref_proveedor=_vacio_a_none(f["ref_proveedor"]),
            descripcion=f["descripcion"],
            talla=f["talla"],
            color=f["color"],
            ean=_vacio_a_none(f["ean"]),
            proveedor=_vacio_a_none(f["proveedor"]),
            modelo=_vacio_a_none(f["modelo"]),
        )
        for f in _filas(ruta)
    )


def _leer_pedidos(ruta: Path) -> tuple[PedidoCompra, ...]:
    return tuple(
        PedidoCompra(
            numero=numero,
            proveedor=lineas[0]["proveedor"],
            almacen=lineas[0]["almacen"],
            lineas=tuple(LineaPedido(ref_interna=l["ref_interna"], cantidad=float(l["cantidad"])) for l in lineas),
        )
        for numero, lineas in _agrupar(_filas(ruta), "numero").items()
    )


def _leer_entradas(ruta: Path) -> tuple[Entrada, ...]:
    return tuple(
        Entrada(
            numero=numero,
            estado=EstadoEntrada(lineas[0]["estado"]),
            pedido_base=_vacio_a_none(lineas[0]["pedido_base"]),
            lineas=tuple(
                LineaEntrada(ref_interna=l["ref_interna"], cantidad=float(l["cantidad"]), ubicacion=l["ubicacion"])
                for l in lineas
            ),
        )
        for numero, lineas in _agrupar(_filas(ruta), "numero").items()
    )


def leer(carpeta: Path) -> DatosErp:
    """Lee una carpeta de exportación. El stock actual sale de `stock_final.csv`."""
    return DatosErp(
        proveedores=tuple(Proveedor(codigo=f["codigo"], nombre=f["nombre"]) for f in _filas(carpeta / "proveedores.csv")),
        articulos=_leer_articulos(carpeta / "articulos.csv"),
        ubicaciones=tuple(Ubicacion(codigo=f["codigo"], almacen=f["almacen"]) for f in _filas(carpeta / "ubicaciones.csv")),
        pedidos=_leer_pedidos(carpeta / "pedidos.csv"),
        entradas=_leer_entradas(carpeta / "entradas.csv"),
        stock=leer_stock(carpeta / "stock_final.csv"),
    )
