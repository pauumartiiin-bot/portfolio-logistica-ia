"""Capa: integración. Lee exportaciones CSV y las convierte al modelo común.

Formato: punto y coma, UTF-8 (con o sin BOM), una fila por línea de documento. Es el formato que genera
`datos_ficticios/exportar_csv.py`; otro ERP solo tendría que exportar estas mismas columnas.
"""

import csv
from datetime import datetime
from pathlib import Path

from comun.modelo import (
    Articulo,
    Canal,
    DatosErp,
    Entrada,
    EstadoEntrada,
    EstadoMovimiento,
    HojaNegativos,
    LineaEntrada,
    LineaHojaNegativos,
    LineaPedido,
    LineaRecuento,
    MovimientoStock,
    PedidoCompra,
    Proveedor,
    Recuento,
    StockUbicacion,
    TipoMovimiento,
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


def leer_articulos(ruta: Path) -> tuple[Articulo, ...]:
    """La columna `familia` es opcional: los CSV de las demos 01 y 02 no la traen."""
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
            familia=_vacio_a_none(f.get("familia") or ""),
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
        articulos=leer_articulos(carpeta / "articulos.csv"),
        ubicaciones=tuple(Ubicacion(codigo=f["codigo"], almacen=f["almacen"]) for f in _filas(carpeta / "ubicaciones.csv")),
        pedidos=_leer_pedidos(carpeta / "pedidos.csv"),
        entradas=_leer_entradas(carpeta / "entradas.csv"),
        stock=leer_stock(carpeta / "stock_final.csv"),
    )


def _leer_proveedores(ruta: Path) -> tuple[Proveedor, ...]:
    return tuple(Proveedor(codigo=f["codigo"], nombre=f["nombre"]) for f in _filas(ruta))


def _leer_ubicaciones(ruta: Path) -> tuple[Ubicacion, ...]:
    return tuple(Ubicacion(codigo=f["codigo"], almacen=f["almacen"]) for f in _filas(ruta))


def leer_movimientos(ruta: Path) -> tuple[MovimientoStock, ...]:
    """Una fila por línea de documento, con la cantidad con signo: positiva si entra y negativa si sale."""
    return tuple(
        MovimientoStock(
            fecha=datetime.fromisoformat(f["fecha"]),
            ref_interna=f["ref_interna"],
            almacen=f["almacen"],
            tipo=TipoMovimiento(f["tipo"]),
            cantidad=float(f["cantidad"]),
            documento=f["documento"],
            estado=EstadoMovimiento(f["estado"]),
            canal=Canal(f["canal"]) if f["canal"] else None,
            documento_base=_vacio_a_none(f["documento_base"]),
        )
        for f in _filas(ruta)
    )


def _unico(lineas: list[dict[str, str]], campo: str, documento: str) -> str:
    """Dato de cabecera repetido en cada línea: si no es el mismo en todas, el archivo está mal y se dice."""
    valores = {linea[campo] for linea in lineas}
    if len(valores) != 1:
        raise ValueError(f"«{documento}» trae varios valores de {campo}: {sorted(valores)}")
    return valores.pop()


def leer_hojas_negativos(ruta: Path) -> tuple[HojaNegativos, ...]:
    return tuple(
        HojaNegativos(
            nombre=nombre,
            almacen=_unico(lineas, "almacen", nombre),
            fecha_exportacion=datetime.fromisoformat(_unico(lineas, "fecha_exportacion", nombre)),
            lineas=tuple(
                LineaHojaNegativos(codigo=l["codigo"], descripcion=l["descripcion"], stock_actual=float(l["stock_actual"]))
                for l in lineas
            ),
        )
        for nombre, lineas in _agrupar(_filas(ruta), "hoja").items()
    )


def leer_recuentos(ruta: Path) -> tuple[Recuento, ...]:
    return tuple(
        Recuento(
            hoja=nombre,
            fecha=datetime.fromisoformat(_unico(lineas, "fecha", nombre)),
            lineas=tuple(
                LineaRecuento(codigo=l["codigo"], zona=l["zona"], cantidad=float(l["cantidad"])) for l in lineas
            ),
        )
        for nombre, lineas in _agrupar(_filas(ruta), "hoja").items()
    )


def leer_negativos(carpeta: Path) -> DatosErp:
    """Lee la exportación de la demo 02: artículos, stock actual e historial de movimientos del periodo.

    No trae pedidos ni entradas aparte: lo pendiente de entrar viene como movimiento en estado «pendiente».
    """
    return _leer_exportacion_de_movimientos(carpeta)


def leer_llegadas(carpeta: Path) -> DatosErp:
    """Lee la exportación de la demo 03: el mismo formato que la de la demo 02, con la familia de cada artículo.

    El historial llega entero, desde la primera entrada: la demo necesita saber si un artículo ya había entrado.
    """
    return _leer_exportacion_de_movimientos(carpeta)


def _leer_exportacion_de_movimientos(carpeta: Path) -> DatosErp:
    return DatosErp(
        proveedores=_leer_proveedores(carpeta / "proveedores.csv"),
        articulos=leer_articulos(carpeta / "articulos.csv"),
        ubicaciones=_leer_ubicaciones(carpeta / "ubicaciones.csv"),
        pedidos=(),
        entradas=(),
        stock=leer_stock(carpeta / "stock.csv"),
        movimientos=leer_movimientos(carpeta / "movimientos.csv"),
    )
