"""Capa: lógica. Exporta el escenario de la demo 03 a CSV, con el mismo formato que la demo 02.

Lo del ERP (artículos con su familia, movimientos y stock) va con el formato de una exportación. Lo que el ERP
no tiene (mínimos, calendario de las listas y respuestas de la tienda) y lo esperado de cada caso van en archivos aparte.

Uso, desde la raíz del repositorio:
    .venv\\Scripts\\python -m datos_ficticios.llegadas.exportar_csv
"""

from datetime import datetime
from pathlib import Path

from datos_ficticios.exportar_csv import escribir_csv, formatear_cantidad
from datos_ficticios.llegadas import escenario

CARPETA_CSV = Path(__file__).parent / "csv"
SEPARADOR_DE_CODIGOS = " "


def _fecha(valor: datetime) -> str:
    return valor.isoformat(sep=" ", timespec="seconds")



def _exportar_erp(carpeta: Path) -> None:
    escribir_csv(carpeta / "proveedores.csv", ("codigo", "nombre"), ((p.codigo, p.nombre) for p in escenario.proveedores()))
    escribir_csv(
        carpeta / "articulos.csv",
        ("ref_interna", "ref_proveedor", "descripcion", "talla", "color", "ean", "proveedor", "modelo", "familia"),
        (
            (a.ref_interna, a.ref_proveedor, a.descripcion, a.talla, a.color, a.ean, a.proveedor, a.modelo, a.familia)
            for a in escenario.articulos()
        ),
    )
    escribir_csv(carpeta / "ubicaciones.csv", ("codigo", "almacen"), ((u.codigo, u.almacen) for u in escenario.ubicaciones()))
    escribir_csv(
        carpeta / "movimientos.csv",
        ("fecha", "ref_interna", "almacen", "tipo", "cantidad", "documento", "estado", "canal", "documento_base"),
        (
            (_fecha(m.fecha), m.ref_interna, m.almacen, m.tipo.value, formatear_cantidad(m.cantidad), m.documento, m.estado.value, "", "")
            for m in escenario.movimientos()
        ),
    )
    escribir_csv(
        carpeta / "stock.csv",
        ("ref_interna", "ubicacion", "cantidad"),
        ((s.ref_interna, s.ubicacion, formatear_cantidad(s.cantidad)) for s in escenario.stock_actual()),
    )


def _exportar_configuracion_y_respuestas(carpeta: Path) -> None:
    escribir_csv(carpeta / "familias.csv", ("familia", "minimo"), escenario.MINIMOS_POR_FAMILIA.items())
    escribir_csv(carpeta / "herramienta.csv", ("clave", "valor"), (("puesta_en_marcha", _fecha(escenario.PUESTA_EN_MARCHA)),))
    escribir_csv(
        carpeta / "calendario.csv",
        ("fecha", "tipo"),
        sorted(
            [(d.isoformat(), "sabado_abierto") for d in escenario.calendario().sabados_abiertos]
            + [(d.isoformat(), "festivo") for d in escenario.calendario().festivos]
        ),
    )
    escribir_csv(
        carpeta / "respuestas.csv",
        ("fecha", "modelo", "respuesta", "ref_interna", "cantidad"),
        (
            (_fecha(r.fecha), modelo, r.respuesta.value, ref, {l.ref_interna: l.cantidad for l in r.lineas}.get(ref, ""))
            for modelo, r in escenario.respuestas()
            for ref in r.variantes
        ),
    )


def _exportar_lo_esperado(carpeta: Path) -> None:
    escribir_csv(
        carpeta / "avisos_esperados.csv",
        (
            "modelo",
            "familia",
            "creado",
            "actualizado",
            "ref_interna",
            "talla",
            "color",
            "tipo",
            "stock_antes",
            "unidades_recibidas",
            "documentos",
            "llegada",
        ),
        (
            (
                a.modelo,
                a.familia,
                _fecha(a.creado),
                _fecha(a.actualizado),
                v.ref_interna,
                v.talla,
                v.color,
                v.tipo.value,
                formatear_cantidad(v.stock_antes),
                formatear_cantidad(v.unidades_recibidas),
                SEPARADOR_DE_CODIGOS.join(v.documentos),
                _fecha(v.llegada),
            )
            for a in escenario.avisos_esperados()
            for v in a.variantes
        ),
    )
    escribir_csv(
        carpeta / "bajadas_esperadas.csv",
        ("dia", "familia", "modelo", "ref_interna", "talla", "color", "cantidad"),
        (
            (lista.dia.isoformat(), lista.familia, l.modelo, l.ref_interna, l.talla, l.color, l.cantidad)
            for lista in escenario.bajadas_esperadas()
            for l in lista.lineas
        ),
    )
    escribir_csv(
        carpeta / "contador_esperado.csv",
        ("momento", "pendientes"),
        ((_fecha(momento), pendientes) for momento, pendientes in escenario.contador_esperado().items()),
    )
    escribir_csv(
        carpeta / "casos.csv",
        ("numero", "titulo", "referencias", "que_pasa", "esperado"),
        ((c.numero, c.titulo, SEPARADOR_DE_CODIGOS.join(c.referencias), c.que_pasa, c.esperado) for c in escenario.casos()),
    )


def exportar(carpeta: Path) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    _exportar_erp(carpeta)
    _exportar_configuracion_y_respuestas(carpeta)
    _exportar_lo_esperado(carpeta)


if __name__ == "__main__":
    exportar(CARPETA_CSV)
    print(f"CSV exportados en {CARPETA_CSV}")
