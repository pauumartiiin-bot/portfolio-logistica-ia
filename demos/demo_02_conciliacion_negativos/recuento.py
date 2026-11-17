"""Capa: lógica. Hoja de recuento de una hoja de negativos, para contar por zona.

Es ciega: no enseña cuánto dice el ERP, para que quien cuenta no se deje llevar por la cifra.
Además de los artículos de la hoja, pide contar las otras tallas y colores del mismo modelo que el ERP
da con stock: son las que destapan una variante cruzada. Un código que no existe en el ERP no se pide:
primero hay que saber qué artículo es.
"""

from enum import StrEnum

from comun.modelo import DatosErp, HojaNegativos, LineaRecuento, ModeloInmutable, Recuento
from demos.demo_02_conciliacion_negativos.conciliacion import TOLERANCIA, indexar

ZONAS_POR_DEFECTO = ("almacén", "tienda", "devoluciones")
"""Las zonas físicas del almacén de la demo; otro almacén puede tener otras."""


class MotivoRecuento(StrEnum):
    EN_LA_HOJA = "en_la_hoja"
    MISMO_MODELO = "mismo_modelo"
    """Otra talla o color del mismo modelo, por si hay un cruce."""


class LineaHojaRecuento(ModeloInmutable):
    codigo: str
    descripcion: str
    motivo: MotivoRecuento
    zonas: tuple[str, ...]


def hoja_de_recuento(
    hoja: HojaNegativos, datos: DatosErp, zonas: tuple[str, ...] = ZONAS_POR_DEFECTO
) -> tuple[LineaHojaRecuento, ...]:
    indice = indexar(datos, hoja.almacen)
    de_la_hoja = tuple(linea for linea in hoja.lineas if linea.codigo in indice.articulos)
    codigos = {linea.codigo for linea in de_la_hoja}
    modelos = {indice.articulos[linea.codigo].modelo for linea in de_la_hoja} - {None}
    otras_variantes = tuple(
        articulo
        for articulo in indice.articulos.values()
        if articulo.modelo in modelos
        and articulo.ref_interna not in codigos
        and indice.stock_de(articulo.ref_interna) > TOLERANCIA
    )
    return (
        *(
            LineaHojaRecuento(
                codigo=linea.codigo, descripcion=linea.descripcion, motivo=MotivoRecuento.EN_LA_HOJA, zonas=zonas
            )
            for linea in de_la_hoja
        ),
        *(
            LineaHojaRecuento(
                codigo=a.ref_interna,
                descripcion=f"{a.descripcion} {a.talla} {a.color}",
                motivo=MotivoRecuento.MISMO_MODELO,
                zonas=zonas,
            )
            for a in otras_variantes
        ),
    )


def lineas_sin_casar(hoja: HojaNegativos, datos: DatosErp, recuento: Recuento) -> tuple[LineaRecuento, ...]:
    """Lo contado que no es de la hoja ni de ningún artículo del ERP: casi siempre, un código mal tecleado.

    La conciliación no puede usarlo, así que se enseña aparte para que no se pierda en silencio.
    """
    de_la_hoja = {linea.codigo for linea in hoja.lineas}
    del_erp = {articulo.ref_interna for articulo in datos.articulos}
    return tuple(linea for linea in recuento.lineas if linea.codigo not in de_la_hoja | del_erp)
