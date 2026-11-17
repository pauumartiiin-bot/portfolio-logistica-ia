"""Capa: diseño. Catálogo de causas raíz de un descuadre, aprobado por Pau el 17 de noviembre.

Lo usan la IA (hipótesis y clasificación de la nota) y el registro de recuentos validados. Cerrado a propósito:
una causa fuera del catálogo se descarta, y lo que no encaja va a «otra».
"""

from enum import StrEnum


class CausaRaiz(StrEnum):
    ENTRADA_SIN_REGISTRAR = "entrada_sin_registrar"
    TRASPASO_SIN_REGISTRAR = "traspaso_sin_registrar"
    DEVOLUCION_SIN_REGISTRAR = "devolucion_sin_registrar"
    VARIANTE_CRUZADA = "variante_cruzada"
    VENTA_SIN_SALIDA = "venta_sin_salida"
    ERROR_DE_RECUENTO = "error_de_recuento"
    MERMA = "merma"
    OTRA = "otra"


DESCRIPCIONES = {
    CausaRaiz.ENTRADA_SIN_REGISTRAR: "Entrada sin registrar: llegó material de un proveedor y no se le dio entrada.",
    CausaRaiz.TRASPASO_SIN_REGISTRAR: "Traspaso sin registrar: material que llegó de una franquicia o se envió a ella sin documento.",
    CausaRaiz.DEVOLUCION_SIN_REGISTRAR: "Devolución sin registrar: un cliente devolvió material y no se registró la devolución.",
    CausaRaiz.VARIANTE_CRUZADA: "Variante cruzada: se registró otra talla u otro color del mismo modelo.",
    CausaRaiz.VENTA_SIN_SALIDA: "Venta sin salida real: se registró una venta que se anuló o no llegó a salir.",
    CausaRaiz.ERROR_DE_RECUENTO: "Error de recuento: se contó mal.",
    CausaRaiz.MERMA: "Merma: robo, rotura o pérdida.",
    CausaRaiz.OTRA: "Otra: ninguna de las anteriores.",
}
