"""Capa: evaluación. Reglas de la cadena con datos mínimos escritos a mano."""

from comun.modelo import (
    Albaran,
    Articulo,
    Comparacion,
    Entrada,
    EstadoEntrada,
    Gravedad,
    LineaAlbaran,
    LineaEntrada,
    LineaPedido,
    OrigenPosible,
    PedidoCompra,
    StockUbicacion,
    Ubicacion,
)
from demos.demo_01_verificacion_entradas.logica import verificar_cadena

ARTICULOS = (
    Articulo(ref_interna="T-38-N", ref_proveedor="P1", descripcion="Tejano", talla="38", color="Negro", ean="E1", modelo="T"),
    Articulo(ref_interna="T-38-A", ref_proveedor="P2", descripcion="Tejano", talla="38", color="Azul", ean="E2", modelo="T"),
    Articulo(ref_interna="T-40-N", ref_proveedor="P3", descripcion="Tejano", talla="40", color="Negro", ean="E3", modelo="T"),
    Articulo(ref_interna="T-40-A", ref_proveedor="P4", descripcion="Tejano", talla="40", color="Azul", ean="E4", modelo="T"),
    Articulo(ref_interna="G-M-N", ref_proveedor="P5", descripcion="Guante", talla="M", color="Negro", ean="E5", modelo="G"),
)
UBICACIONES = (
    Ubicacion(codigo="C/Stock", almacen="Central"),
    Ubicacion(codigo="C/Stock/Estante", almacen="Central"),
    Ubicacion(codigo="T/Stock", almacen="Tienda"),
)
PEDIDO = PedidoCompra(numero="PC-1", proveedor="X", almacen="Central", lineas=(LineaPedido(ref_interna="T-38-N", cantidad=10),))


def _albaran(*lineas: LineaAlbaran, pedido: str | None = "PC-1") -> Albaran:
    return Albaran(numero="A-1", proveedor="X", pedido_base=pedido, lineas=lineas)


def _entrada(*lineas: tuple, estado: EstadoEntrada = EstadoEntrada.BORRADOR, pedido: str | None = "PC-1") -> Entrada:
    return Entrada(
        numero="E-1",
        estado=estado,
        pedido_base=pedido,
        lineas=tuple(LineaEntrada(ref_interna=r, cantidad=c, ubicacion=u) for r, c, u in lineas),
    )


def _verificar(albaran=None, entrada=None, pedido=PEDIDO, stock_antes=(), stock_real=None):
    return verificar_cadena(ARTICULOS, UBICACIONES, pedido, albaran, entrada, stock_antes, stock_real)


def _claves(resultado):
    return {(d.comparacion, d.tipo, d.linea, d.gravedad) for d in resultado.discrepancias}


def test_empareja_por_referencia_del_proveedor_o_por_ean():
    por_ref = _verificar(_albaran(LineaAlbaran(ref_proveedor="P1", cantidad=10)))
    por_ean = _verificar(_albaran(LineaAlbaran(ean="E1", cantidad=10)))
    assert por_ref.discrepancias == () and por_ean.discrepancias == ()


def test_suma_lineas_repetidas_del_albaran():
    resultado = _verificar(_albaran(LineaAlbaran(ref_proveedor="P1", cantidad=6), LineaAlbaran(ean="E1", cantidad=4)))
    assert resultado.discrepancias == ()


def test_color_distinto_plantea_material_y_documento():
    resultado = _verificar(_albaran(LineaAlbaran(ref_proveedor="P2", cantidad=10)))
    (discrepancia,) = resultado.discrepancias
    assert (discrepancia.tipo, discrepancia.linea, discrepancia.gravedad) == ("color_distinto", "T-38-N", Gravedad.GRAVE)
    assert set(discrepancia.origen_posible) == {OrigenPosible.MATERIAL, OrigenPosible.DOCUMENTO}
    assert (discrepancia.esperado, discrepancia.recibido) == ("T-38-N × 10", "T-38-A × 10")


def test_talla_y_color_distintos_es_variante_distinta():
    resultado = _verificar(_albaran(LineaAlbaran(ref_proveedor="P4", cantidad=10)))
    assert _claves(resultado) == {(Comparacion.PEDIDO_ALBARAN, "variante_distinta", "T-38-N", Gravedad.GRAVE)}


def test_otro_modelo_no_se_empareja_como_variante():
    resultado = _verificar(_albaran(LineaAlbaran(ref_proveedor="P5", cantidad=10)))
    assert _claves(resultado) == {
        (Comparacion.PEDIDO_ALBARAN, "linea_faltante", "T-38-N", Gravedad.AVISO),
        (Comparacion.PEDIDO_ALBARAN, "linea_sobrante", "G-M-N", Gravedad.GRAVE),
    }


def test_un_dato_dudoso_no_se_compara_ni_se_rellena():
    resultado = _verificar(_albaran(LineaAlbaran(ref_proveedor="P1", campos_dudosos=("cantidad",))))
    assert _claves(resultado) == {(Comparacion.PEDIDO_ALBARAN, "dato_dudoso", "T-38-N", Gravedad.AVISO)}


def test_una_linea_dudosa_no_da_falso_aviso_al_comparar_con_la_entrada():
    resultado = _verificar(
        _albaran(LineaAlbaran(ref_proveedor="P1", campos_dudosos=("cantidad",))),
        _entrada(("T-38-N", 10, "C/Stock")),
    )
    assert _claves(resultado) == {(Comparacion.PEDIDO_ALBARAN, "dato_dudoso", "T-38-N", Gravedad.AVISO)}


def test_un_campo_dudoso_del_documento_se_avisa():
    albaran = Albaran(pedido_base="PC-1", lineas=(LineaAlbaran(ref_proveedor="P1", cantidad=10),), campos_dudosos=("numero",))
    assert _claves(_verificar(albaran)) == {(Comparacion.PEDIDO_ALBARAN, "dato_dudoso", "", Gravedad.AVISO)}


def test_sin_albaran_ni_entrada_no_hay_discrepancias():
    assert _verificar().discrepancias == ()


def test_prevision_de_stock_antes_de_contabilizar():
    resultado = _verificar(
        entrada=_entrada(("T-38-N", 10, "C/Stock")),
        stock_antes=(StockUbicacion(ref_interna="T-38-N", ubicacion="C/Stock", cantidad=3),),
    )
    (prevision,) = resultado.prevision
    assert (prevision.ref_interna, prevision.almacen, prevision.antes, prevision.entrada, prevision.despues) == (
        "T-38-N",
        "Central",
        3,
        10,
        13,
    )
    assert resultado.discrepancias == ()


def test_una_cantidad_dudosa_no_tapa_un_color_distinto():
    resultado = _verificar(_albaran(LineaAlbaran(ref_proveedor="P2", campos_dudosos=("cantidad",))))
    assert _claves(resultado) == {
        (Comparacion.PEDIDO_ALBARAN, "dato_dudoso", "T-38-A", Gravedad.AVISO),
        (Comparacion.PEDIDO_ALBARAN, "color_distinto", "T-38-N", Gravedad.GRAVE),
    }


def test_una_linea_emparejada_por_la_ia_se_compara_y_se_avisa_para_revisarla():
    albaran = _albaran(LineaAlbaran(ref_proveedor="DESCONOCIDA", descripcion="Vaquero negro 38", cantidad=10))
    resultado = verificar_cadena(ARTICULOS, UBICACIONES, PEDIDO, albaran, None, (), None, {1: ("T-38-N", 0.9)})
    (discrepancia,) = resultado.discrepancias
    assert (discrepancia.tipo, discrepancia.linea, discrepancia.gravedad) == ("emparejado_por_ia", "albaran:1", Gravedad.AVISO)
    assert discrepancia.recibido == "T-38-N (confianza 90 %)"


def test_referencia_y_ean_contradictorios_no_se_emparejan():
    resultado = _verificar(_albaran(LineaAlbaran(ref_proveedor="P1", ean="E2", cantidad=10)))
    assert _claves(resultado) == {
        (Comparacion.PEDIDO_ALBARAN, "sin_emparejar", "albaran:1", Gravedad.AVISO),
        (Comparacion.PEDIDO_ALBARAN, "linea_faltante", "T-38-N", Gravedad.AVISO),
    }


def test_el_stock_del_almacen_incluye_sus_estantes():
    resultado = _verificar(
        entrada=_entrada(("T-38-N", 10, "C/Stock")),
        stock_antes=(
            StockUbicacion(ref_interna="T-38-N", ubicacion="C/Stock", cantidad=2),
            StockUbicacion(ref_interna="T-38-N", ubicacion="C/Stock/Estante", cantidad=-5),
        ),
    )
    assert resultado.prevision[0].antes == -3
    assert _claves(resultado) == {(Comparacion.ENTRADA_STOCK, "stock_previo_negativo", "T-38-N", Gravedad.GRAVE)}


def test_control_posterior_acepta_que_odoo_ubique_en_un_estante():
    resultado = _verificar(
        entrada=_entrada(("T-38-N", 10, "C/Stock"), estado=EstadoEntrada.CONTABILIZADA),
        stock_antes=(StockUbicacion(ref_interna="T-38-N", ubicacion="C/Stock", cantidad=3),),
        stock_real=(
            StockUbicacion(ref_interna="T-38-N", ubicacion="C/Stock", cantidad=3),
            StockUbicacion(ref_interna="T-38-N", ubicacion="C/Stock/Estante", cantidad=10),
        ),
    )
    assert resultado.discrepancias == ()


def test_entrada_con_pedido_base_que_no_llega_avisa():
    resultado = _verificar(entrada=_entrada(("T-38-N", 10, "T/Stock")), pedido=None)
    assert _claves(resultado) == {(Comparacion.PEDIDO_ENTRADA, "pedido_no_encontrado", "PC-1", Gravedad.AVISO)}


def test_albaran_de_otro_pedido_avisa():
    resultado = _verificar(_albaran(LineaAlbaran(ref_proveedor="P1", cantidad=10), pedido="PC-9"))
    assert _claves(resultado) == {(Comparacion.PEDIDO_ALBARAN, "pedido_no_coincide", "PC-9", Gravedad.AVISO)}


def test_entrada_en_otro_almacen_que_el_del_pedido():
    resultado = _verificar(entrada=_entrada(("T-38-N", 10, "T/Stock")))
    assert _claves(resultado) == {(Comparacion.ENTRADA_STOCK, "ubicacion_equivocada", "T-38-N", Gravedad.GRAVE)}


def test_control_posterior_detecta_stock_real_distinto():
    resultado = _verificar(
        entrada=_entrada(("T-38-N", 10, "C/Stock"), estado=EstadoEntrada.CONTABILIZADA),
        stock_antes=(StockUbicacion(ref_interna="T-38-N", ubicacion="C/Stock", cantidad=3),),
        stock_real=(StockUbicacion(ref_interna="T-38-N", ubicacion="C/Stock", cantidad=12),),
    )
    assert _claves(resultado) == {(Comparacion.ENTRADA_STOCK, "stock_real_distinto", "T-38-N", Gravedad.GRAVE)}


def test_control_posterior_correcto_no_avisa():
    resultado = _verificar(
        entrada=_entrada(("T-38-N", 10, "C/Stock"), estado=EstadoEntrada.CONTABILIZADA),
        stock_antes=(StockUbicacion(ref_interna="T-38-N", ubicacion="C/Stock", cantidad=3),),
        stock_real=(StockUbicacion(ref_interna="T-38-N", ubicacion="C/Stock", cantidad=13),),
    )
    assert resultado.discrepancias == ()


def test_entrada_con_una_linea_ajena_al_pedido():
    resultado = _verificar(entrada=_entrada(("T-38-N", 10, "C/Stock"), ("G-M-N", 2, "C/Stock")))
    assert _claves(resultado) == {(Comparacion.PEDIDO_ENTRADA, "linea_sobrante", "G-M-N", Gravedad.GRAVE)}


def test_entrada_parcial_es_solo_informativa():
    resultado = _verificar(entrada=_entrada(("T-38-N", 4, "C/Stock")))
    assert {d.gravedad for d in resultado.discrepancias} == {Gravedad.INFORMATIVA}


def test_entrada_de_otro_pedido_avisa_de_que_no_coincide():
    otro = PedidoCompra(numero="PC-9", proveedor="X", almacen="Central", lineas=(LineaPedido(ref_interna="T-38-N", cantidad=10),))
    resultado = _verificar(entrada=_entrada(("T-38-N", 10, "C/Stock")), pedido=otro)
    assert _claves(resultado) == {(Comparacion.PEDIDO_ENTRADA, "pedido_no_coincide", "PC-1", Gravedad.AVISO)}
