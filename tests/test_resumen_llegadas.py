"""Capa: evaluación. Resumen del día por plantilla, sin IA: las cifras salen de los avisos y no se inventa nada."""

from datetime import datetime

from comun.modelo import DatosErp
from datos_ficticios.llegadas import escenario
from demos.demo_03_aviso_llegadas import avisos, disparador, resumen


def _avisos_en(momento: datetime, con_respuestas: bool = False):
    datos = DatosErp(
        proveedores=(),
        articulos=escenario.articulos(),
        ubicaciones=(),
        pedidos=(),
        entradas=(),
        stock=escenario.stock_actual(),
        movimientos=escenario.movimientos(),
    )
    llegadas = disparador.llegadas(datos, escenario.MINIMOS_POR_FAMILIA)
    respuestas = escenario.respuestas() if con_respuestas else ()
    return avisos.avisos_en(momento, llegadas, respuestas, datos.articulos, desde=escenario.PUESTA_EN_MARCHA)


def test_un_dia_con_una_reposicion():
    momento = datetime(2026, 11, 16, 8, 45)

    assert resumen.del_dia(_avisos_en(momento), momento) == (
        "Llegadas de hoy: reposición de 1 modelo de pantalones. Queda 1 por revisar."
    )


def test_un_dia_con_un_modelo_nuevo_y_reposiciones_de_dos_familias():
    momento = datetime(2026, 11, 17, 23, 0)

    assert resumen.del_dia(_avisos_en(momento), momento) == (
        "Llegadas de hoy: 1 modelo nuevo de chaquetas; reposición de 1 modelo de cascos y 1 de guantes. "
        "Quedan 5 por revisar."
    )


def test_un_color_nuevo_de_un_modelo_que_ya_estaba_cuenta_aparte():
    momento = datetime(2026, 11, 18, 10, 30)

    assert resumen.del_dia(_avisos_en(momento), momento) == (
        "Llegadas de hoy: 1 modelo nuevo de chaquetas; 1 modelo de chaquetas con tallas o colores nuevos. "
        "Quedan 6 por revisar."
    )


def test_lo_que_llego_otro_dia_no_cuenta_como_de_hoy_pero_si_como_pendiente():
    momento = datetime(2026, 11, 20, 12, 0)

    assert resumen.del_dia(_avisos_en(momento), momento) == "Hoy no ha llegado nada para la tienda. Quedan 7 por revisar."


def test_sin_nada_pendiente_lo_dice():
    momento = datetime(2026, 11, 20, 12, 0)

    assert resumen.del_dia(_avisos_en(momento, con_respuestas=True), momento) == (
        "Hoy no ha llegado nada para la tienda. Todo está revisado."
    )


def test_un_modelo_respondido_hoy_sigue_contando_como_llegada_de_hoy():
    momento = datetime(2026, 11, 16, 12, 0)

    assert resumen.del_dia(_avisos_en(momento, con_respuestas=True), momento) == (
        "Llegadas de hoy: reposición de 1 modelo de chaquetas y 1 de pantalones. Todo está revisado."
    )


def test_un_modelo_sin_familia_sale_como_sin_familia():
    momento = datetime(2026, 11, 16, 8, 45)
    (aviso,) = _avisos_en(momento)
    sin_familia = aviso.model_copy(update={"familia": None})

    assert "1 modelo de otros artículos" in resumen.del_dia((sin_familia,), momento)


def _aviso_hecho_a_mano(modelo: str, familia: str, tipo, momento: datetime):
    from demos.demo_03_aviso_llegadas.modelo import Aviso, VarianteAvisada

    variante = VarianteAvisada(
        ref_interna=f"{modelo}-M-NEG", talla="M", color="Negro", tipo=tipo, stock_antes=0, unidades_recibidas=2,
        documentos=("ENT/1",), llegada=momento,
    )
    return Aviso(modelo=modelo, descripcion=modelo, familia=familia, variantes=(variante,), creado=momento, actualizado=momento)


def test_varios_tipos_y_familias_a_la_vez_se_leen_sin_ambiguedad():
    from demos.demo_03_aviso_llegadas.modelo import TipoAviso

    momento = datetime(2026, 11, 16, 9, 0)
    lista = [
        _aviso_hecho_a_mano("A", "Cascos", TipoAviso.NUEVO, momento),
        _aviso_hecho_a_mano("B", "Cascos", TipoAviso.NUEVO, momento),
        _aviso_hecho_a_mano("C", "Guantes", TipoAviso.NUEVO, momento),
        _aviso_hecho_a_mano("D", "Chaquetas", TipoAviso.VARIANTE_NUEVA, momento),
        _aviso_hecho_a_mano("E", "Cascos", TipoAviso.REPOSICION, momento),
        _aviso_hecho_a_mano("F", "Guantes", TipoAviso.REPOSICION, momento),
    ]

    assert resumen.del_dia(lista, momento) == (
        "Llegadas de hoy: 2 modelos nuevos de cascos y 1 modelo nuevo de guantes; "
        "1 modelo de chaquetas con tallas o colores nuevos; reposición de 1 modelo de cascos y 1 de guantes. "
        "Quedan 6 por revisar."
    )


def test_una_familia_de_odoo_con_ruta_sale_solo_con_su_nombre():
    """Odoo da la ruta de la categoría («Moto / Cascos»): en la frase basta con «cascos»."""
    from demos.demo_03_aviso_llegadas.modelo import TipoAviso

    momento = datetime(2026, 11, 16, 9, 0)

    assert "1 modelo nuevo de cascos" in resumen.del_dia([_aviso_hecho_a_mano("A", "Moto / Cascos", TipoAviso.NUEVO, momento)], momento)

