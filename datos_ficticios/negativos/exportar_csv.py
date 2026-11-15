"""Capa: lógica. Exporta el escenario de la demo 02 a CSV, con el mismo formato que la demo 01.

`movimientos.csv` es lo que daría una exportación del ERP: solo el periodo, sin lo anterior.

Uso, desde la raíz del repositorio:
    .venv\\Scripts\\python -m datos_ficticios.negativos.exportar_csv
"""

from datetime import datetime
from pathlib import Path

from datos_ficticios.exportar_csv import escribir_csv, formatear_cantidad
from datos_ficticios.negativos import escenario

CARPETA_CSV = Path(__file__).parent / "csv"
SEPARADOR_DE_CODIGOS = " "


def _fecha(valor: datetime) -> str:
    return valor.isoformat(sep=" ", timespec="seconds")


def _exportar_erp(carpeta: Path) -> None:
    escribir_csv(carpeta / "proveedores.csv", ("codigo", "nombre"), ((p.codigo, p.nombre) for p in escenario.proveedores()))
    escribir_csv(
        carpeta / "articulos.csv",
        ("ref_interna", "ref_proveedor", "descripcion", "talla", "color", "ean", "proveedor", "modelo"),
        (
            (a.ref_interna, a.ref_proveedor, a.descripcion, a.talla, a.color, a.ean, a.proveedor, a.modelo)
            for a in escenario.articulos()
        ),
    )
    escribir_csv(carpeta / "ubicaciones.csv", ("codigo", "almacen"), ((u.codigo, u.almacen) for u in escenario.ubicaciones()))
    escribir_csv(
        carpeta / "movimientos.csv",
        ("fecha", "ref_interna", "almacen", "tipo", "cantidad", "documento", "estado", "canal", "documento_base"),
        (
            (
                _fecha(m.fecha),
                m.ref_interna,
                m.almacen,
                m.tipo.value,
                formatear_cantidad(m.cantidad),
                m.documento,
                m.estado.value,
                m.canal.value if m.canal else "",
                m.documento_base or "",
            )
            for m in escenario.movimientos_del_periodo()
        ),
    )
    escribir_csv(
        carpeta / "stock.csv",
        ("ref_interna", "ubicacion", "cantidad"),
        ((s.ref_interna, s.ubicacion, formatear_cantidad(s.cantidad)) for s in escenario.stock_actual()),
    )


def _exportar_hojas_y_recuentos(carpeta: Path) -> None:
    escribir_csv(
        carpeta / "hojas_negativos.csv",
        ("hoja", "almacen", "fecha_exportacion", "codigo", "descripcion", "stock_actual"),
        (
            (h.nombre, h.almacen, _fecha(h.fecha_exportacion), l.codigo, l.descripcion, formatear_cantidad(l.stock_actual))
            for h in escenario.hojas()
            for l in h.lineas
        ),
    )
    escribir_csv(
        carpeta / "recuentos.csv",
        ("hoja", "fecha", "codigo", "zona", "cantidad"),
        (
            (r.hoja, _fecha(r.fecha), l.codigo, l.zona, formatear_cantidad(l.cantidad))
            for r in escenario.recuentos()
            for l in r.lineas
        ),
    )
    escribir_csv(
        carpeta / "casos.csv",
        ("numero", "titulo", "hoja", "codigos", "causa_real"),
        ((c.numero, c.titulo, c.hoja, SEPARADOR_DE_CODIGOS.join(c.codigos), c.causa_real) for c in escenario.casos()),
    )


def exportar(carpeta: Path) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    _exportar_erp(carpeta)
    _exportar_hojas_y_recuentos(carpeta)


if __name__ == "__main__":
    exportar(CARPETA_CSV)
    print(f"CSV exportados en {CARPETA_CSV}")
