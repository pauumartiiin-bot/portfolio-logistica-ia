"""Capa: evaluación. Conciliación de una hoja de negativos antes y después del recuento, con datos escritos a mano."""

from collections import defaultdict
from datetime import datetime, timedelta

import pytest

from comun.modelo import (
    TIPOS_QUE_RESTAN,
    Articulo,
    Canal,
    DatosErp,
    EstadoMovimiento,
    Gravedad,
    HojaNegativos,
    LineaHojaNegativos,
    LineaRecuento,
    MovimientoStock,
    Recuento,
    StockUbicacion,
    TipoMovimiento,
    Ubicacion,
)
from demos.demo_02_conciliacion_negativos.conciliacion import (
    Accion,
    OrigenExplicacion,
    Prevision,
    Veredicto,
    combinar,
    conciliar_hoja,
)

INICIO = datetime(2026, 3, 1, 10)
EXPORTACION = datetime(2026, 11, 2, 9)
FECHA_RECUENTO = datetime(2026, 11, 4, 10)
ALMACEN = "Central"
UBICACION = "WH/Stock"
COMPRA = TipoMovimiento.ENTRADA_COMPRA
VENTA = TipoMovimiento.SALIDA_VENTA
TRASPASO_ENTRADA = TipoMovimiento.TRASPASO_ENTRADA
TRASPASO_SALIDA = TipoMovimiento.TRASPASO_SALIDA


def articulo(ref: str) -> Articulo:
    modelo, talla, color = ref.split("-")
    return Articulo(ref_interna=ref, descripcion=f"Casco {modelo}", talla=talla, color=color, modelo=modelo)


def mov(ref, dia, tipo, unidades, documento, *, pendiente=False, base=None, canal=None):
    signo = -1 if tipo in TIPOS_QUE_RESTAN else 1
    if tipo == VENTA and canal is None:
        canal = Canal.WEB
    return MovimientoStock(
        fecha=INICIO + timedelta(days=dia),
        ref_interna=ref,
        almacen=ALMACEN,
        tipo=tipo,
        cantidad=signo * unidades,
        documento=documento,
        estado=EstadoMovimiento.PENDIENTE if pendiente else EstadoMovimiento.HECHO,
        canal=canal,
        documento_base=base,
    )


def compra_y_ventas(ref: str, entra: float, salen: float, prefijo: str) -> tuple[MovimientoStock, ...]:
    """Una compra y una venta que dejan el artículo en `entra - salen`."""
    return (mov(ref, 0, COMPRA, entra, f"ENT/{prefijo}"), mov(ref, 200, VENTA, salen, f"WEB/{prefijo}"))


def datos(*movimientos: MovimientoStock, referencias: tuple[str, ...] = ()) -> DatosErp:
    """El stock del ERP es la suma de lo hecho, como en un ERP de verdad."""
    stock: dict[str, float] = defaultdict(float)
    for m in movimientos:
        if m.estado == EstadoMovimiento.HECHO:
            stock[m.ref_interna] += m.cantidad
    todas = dict.fromkeys((*referencias, *(m.ref_interna for m in movimientos)))
    return DatosErp(
        proveedores=(),
        articulos=tuple(articulo(r) for r in todas),
        ubicaciones=(Ubicacion(codigo=UBICACION, almacen=ALMACEN),),
        pedidos=(),
        entradas=(),
        stock=tuple(StockUbicacion(ref_interna=r, ubicacion=UBICACION, cantidad=c) for r, c in stock.items()),
        movimientos=movimientos,
    )


def hoja(erp: DatosErp, *codigos: str, desconocidos: dict[str, float] | None = None) -> HojaNegativos:
    """La hoja trae el stock del ERP en la fecha de exportación."""
    en_la_exportacion: dict[str, float] = defaultdict(float)
    for m in erp.movimientos:
        if m.estado == EstadoMovimiento.HECHO and m.fecha <= EXPORTACION:
            en_la_exportacion[m.ref_interna] += m.cantidad
    lineas = [LineaHojaNegativos(codigo=c, descripcion=c, stock_actual=en_la_exportacion[c]) for c in codigos]
    lineas += [LineaHojaNegativos(codigo=c, descripcion=c, stock_actual=s) for c, s in (desconocidos or {}).items()]
    return HojaNegativos(nombre="Cascos", almacen=ALMACEN, fecha_exportacion=EXPORTACION, lineas=tuple(lineas))


def recuento(**contado: dict[str, float]) -> Recuento:
    """recuento(CAS_M_NEG={"almacén": 2}) -> CAS-M-NEG contado 2 en el almacén."""
    return Recuento(
        hoja="Cascos",
        fecha=FECHA_RECUENTO,
        lineas=tuple(
            LineaRecuento(codigo=codigo.replace("_", "-"), zona=zona, cantidad=cantidad)
            for codigo, zonas in contado.items()
            for zona, cantidad in zonas.items()
        ),
    )


def por_codigo(resultados):
    return {r.codigo: r for r in resultados}


def referencias(opciones):
    return [[e.referencia for e in opcion] for opcion in opciones]


# --- combinar documentos


def test_combinar_devuelve_todas_las_combinaciones_que_alcanzan_la_mejor_suma():
    a, b, c = (mov("CAS-M-NEG", 300, COMPRA, u, f"ENT/{u}", pendiente=True) for u in (3, 4, 7))

    suma, opciones = combinar((a, b, c), 7)

    assert suma == 7
    assert [[m.documento for m in o] for o in opciones] == [["ENT/3", "ENT/4"], ["ENT/7"]]


def test_combinar_no_se_pasa_del_objetivo():
    pendiente = mov("CAS-M-NEG", 300, COMPRA, 4, "ENT/4", pendiente=True)

    assert combinar((pendiente,), 2) == (0, ())


# --- momento 1: antes del recuento


def test_antes_de_contar_un_pedido_pendiente_que_cuadra_explica_el_negativo():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 12, "1"), mov("CAS-M-NEG", 250, COMPRA, 7, "ENT/9", pendiente=True, base="PC-118"))

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp)

    assert resultado.stock_hoja == -7
    assert resultado.prevision == Prevision.EXPLICADO
    assert referencias(resultado.opciones_previas) == [["PC-118"]]
    assert resultado.veredicto is None


def test_antes_de_contar_si_lo_pendiente_no_llega_es_parcial():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 12, "1"), mov("CAS-M-NEG", 250, COMPRA, 4, "ENT/9", pendiente=True, base="PC-119"))

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp)

    assert resultado.prevision == Prevision.PARCIAL
    assert referencias(resultado.opciones_previas) == [["PC-119"]]


def test_antes_de_contar_si_lo_pendiente_supera_el_negativo_dice_cuanto_deberia_quedar():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 7, "1"), mov("CAS-M-NEG", 250, COMPRA, 4, "ENT/9", pendiente=True, base="PC-122"))

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp)

    assert resultado.prevision == Prevision.POR_CONTAR
    assert resultado.fisico_esperado == 2
    assert resultado.opciones_previas == ()


def test_antes_de_contar_sin_nada_pendiente_no_hay_documentos():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 8, "1"))

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp)

    assert resultado.prevision == Prevision.SIN_DOCUMENTOS


def test_un_traspaso_de_salida_pendiente_no_explica_un_negativo():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 8, "1"), mov("CAS-M-NEG", 250, TRASPASO_SALIDA, 3, "TRS/9", pendiente=True))

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp)

    assert resultado.prevision == Prevision.SIN_DOCUMENTOS


def test_dos_documentos_que_explican_lo_mismo_se_ensenan_los_dos():
    erp = datos(
        *compra_y_ventas("CAS-M-NEG", 5, 9, "1"),
        mov("CAS-M-NEG", 250, COMPRA, 4, "ENT/9", pendiente=True, base="PC-125"),
        mov("CAS-M-NEG", 251, TRASPASO_ENTRADA, 4, "TRE/9", pendiente=True),
    )

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp)

    assert resultado.prevision == Prevision.EXPLICADO
    assert referencias(resultado.opciones_previas) == [["PC-125"], ["TRE/9"]]


def test_si_el_erp_ya_no_esta_en_negativo_esta_resuelto_y_dice_con_que_documento():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 8, "1"), mov("CAS-M-NEG", 247, COMPRA, 5, "ENT/9", base="PC-121"))

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp)

    assert resultado.stock_hoja == -3
    assert resultado.stock_erp == 2
    assert resultado.prevision == Prevision.YA_RESUELTO
    assert [m.documento for m in resultado.movimientos_tras_exportar] == ["ENT/9"]
    assert any("ENT/9" in aviso for aviso in resultado.avisos)


def test_un_codigo_que_no_esta_en_el_erp_no_se_concilia():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 8, "1"))

    (resultado,) = conciliar_hoja(hoja(erp, desconocidos={"CAS-XXL-NEG": -1}), erp)

    assert resultado.prevision == Prevision.CODIGO_DESCONOCIDO
    assert resultado.articulo is None
    assert resultado.historial is None


def test_sin_punto_de_partida_se_avisa_antes_de_contar():
    erp = datos(mov("CAS-M-NEG", 10, VENTA, 1, "WEB/1"))

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp)

    assert resultado.sin_punto_de_partida is True
    assert any("punto de partida" in aviso for aviso in resultado.avisos)


# --- momento 2: después del recuento


def test_explicado_por_pedido_pendiente_propone_dar_entrada():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 12, "1"), mov("CAS-M-NEG", 250, COMPRA, 7, "ENT/9", pendiente=True, base="PC-118"))

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp, recuento(CAS_M_NEG={"almacén": 0}))

    assert resultado.diferencia == 7
    assert resultado.veredicto == Veredicto.EXPLICADO
    assert referencias(resultado.opciones) == [["PC-118"]]
    assert resultado.sin_explicar == 0
    assert resultado.acciones == (Accion.DAR_ENTRADA,)
    assert resultado.gravedad == Gravedad.AVISO


def test_explicado_por_traspaso_en_transito_propone_recibirlo():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 10, "1"), mov("CAS-M-NEG", 250, TRASPASO_ENTRADA, 5, "TRE/9", pendiente=True))

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp, recuento(CAS_M_NEG={"almacén": 0}))

    assert resultado.veredicto == Veredicto.EXPLICADO
    assert resultado.acciones == (Accion.RECIBIR_TRASPASO,)


def test_parcialmente_explicado_dice_cuanto_queda_y_es_grave():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 12, "1"), mov("CAS-M-NEG", 250, COMPRA, 4, "ENT/9", pendiente=True, base="PC-119"))

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp, recuento(CAS_M_NEG={"almacén": 0}))

    assert resultado.veredicto == Veredicto.PARCIAL
    assert resultado.sin_explicar == 3
    assert resultado.acciones == (Accion.DAR_ENTRADA, Accion.INVESTIGAR)
    assert resultado.gravedad == Gravedad.GRAVE


def test_lo_contado_es_la_suma_de_las_zonas():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 8, "1"))

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp, recuento(CAS_M_NEG={"almacén": 1, "tienda": 2, "devoluciones": 0}))

    assert resultado.fisico == 3
    assert resultado.diferencia == 6
    assert len(resultado.por_zona) == 3


def test_talla_cruzada_con_otra_variante_del_mismo_modelo():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 12, "1"), mov("CAS-L-NEG", 100, COMPRA, 7, "ENT/2"))

    (resultado,) = conciliar_hoja(
        hoja(erp, "CAS-M-NEG"), erp, recuento(CAS_M_NEG={"almacén": 0}, CAS_L_NEG={"almacén": 0})
    )

    assert resultado.veredicto == Veredicto.PATRON_CONOCIDO
    assert [(p.origen, p.unidades, p.variante) for p in resultado.patrones] == [
        (OrigenExplicacion.VARIANTE_CRUZADA, 7, "CAS-L-NEG")
    ]
    assert resultado.sin_explicar == 0
    assert resultado.acciones == (Accion.REVISAR_VARIANTE,)


def test_una_variante_de_otro_modelo_no_cuenta_como_cruce():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 12, "1"), mov("JET-L-NEG", 100, COMPRA, 7, "ENT/2"))

    (resultado,) = conciliar_hoja(
        hoja(erp, "CAS-M-NEG"), erp, recuento(CAS_M_NEG={"almacén": 0}, JET_L_NEG={"almacén": 0})
    )

    assert resultado.veredicto == Veredicto.SIN_EXPLICAR


def test_una_variante_que_no_se_ha_contado_no_cuenta_como_cruce():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 12, "1"), mov("CAS-L-NEG", 100, COMPRA, 7, "ENT/2"))

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp, recuento(CAS_M_NEG={"almacén": 0}))

    assert resultado.veredicto == Veredicto.SIN_EXPLICAR


def test_si_dos_articulos_podrian_quedarse_con_las_mismas_unidades_de_mas_no_se_elige():
    erp = datos(
        *compra_y_ventas("CAS-M-NEG", 5, 12, "1"),
        *compra_y_ventas("CAS-S-NEG", 5, 12, "2"),
        mov("CAS-L-NEG", 100, COMPRA, 7, "ENT/3"),
    )

    resultados = por_codigo(
        conciliar_hoja(
            hoja(erp, "CAS-M-NEG", "CAS-S-NEG"),
            erp,
            recuento(CAS_M_NEG={"almacén": 0}, CAS_S_NEG={"almacén": 0}, CAS_L_NEG={"almacén": 0}),
        )
    )

    for codigo, otro in (("CAS-M-NEG", "CAS-S-NEG"), ("CAS-S-NEG", "CAS-M-NEG")):
        resultado = resultados[codigo]
        assert resultado.veredicto == Veredicto.SIN_EXPLICAR
        assert resultado.patrones == ()
        assert resultado.acciones == (Accion.REVISAR_VARIANTE, Accion.INVESTIGAR)
        assert any("CAS-L-NEG" in aviso and otro in aviso for aviso in resultado.avisos)


def test_una_pareja_exacta_se_adjudica_aunque_haya_otro_articulo_con_menos_falta():
    erp = datos(
        *compra_y_ventas("CAS-M-NEG", 5, 12, "1"),
        *compra_y_ventas("CAS-S-NEG", 5, 8, "2"),
        mov("CAS-L-NEG", 100, COMPRA, 7, "ENT/3"),
    )

    resultados = por_codigo(
        conciliar_hoja(
            hoja(erp, "CAS-M-NEG", "CAS-S-NEG"),
            erp,
            recuento(CAS_M_NEG={"almacén": 0}, CAS_S_NEG={"almacén": 0}, CAS_L_NEG={"almacén": 0}),
        )
    )

    assert [(p.variante, p.unidades) for p in resultados["CAS-M-NEG"].patrones] == [("CAS-L-NEG", 7)]
    assert resultados["CAS-S-NEG"].veredicto == Veredicto.SIN_EXPLICAR
    assert resultados["CAS-S-NEG"].sin_explicar == 3


def test_una_variante_con_unidades_de_sobra_para_todos_explica_a_todos():
    erp = datos(
        *compra_y_ventas("CAS-M-NEG", 5, 8, "1"),
        *compra_y_ventas("CAS-S-NEG", 5, 9, "2"),
        mov("CAS-L-NEG", 100, COMPRA, 10, "ENT/3"),
    )

    resultados = por_codigo(
        conciliar_hoja(
            hoja(erp, "CAS-M-NEG", "CAS-S-NEG"),
            erp,
            recuento(CAS_M_NEG={"almacén": 0}, CAS_S_NEG={"almacén": 0}, CAS_L_NEG={"almacén": 3}),
        )
    )

    assert [(p.variante, p.unidades) for p in resultados["CAS-M-NEG"].patrones] == [("CAS-L-NEG", 3)]
    assert [(p.variante, p.unidades) for p in resultados["CAS-S-NEG"].patrones] == [("CAS-L-NEG", 4)]


def test_las_unidades_de_mas_que_explica_una_salida_pendiente_no_se_ofrecen_a_otra_variante():
    erp = datos(
        *compra_y_ventas("CAS-M-NEG", 5, 8, "1"),
        mov("CAS-L-NEG", 100, COMPRA, 10, "ENT/3"),
        mov("CAS-L-NEG", 250, TRASPASO_SALIDA, 3, "TRS/9", pendiente=True),
    )

    (resultado,) = conciliar_hoja(
        hoja(erp, "CAS-M-NEG"), erp, recuento(CAS_M_NEG={"almacén": 0}, CAS_L_NEG={"almacén": 7})
    )

    assert resultado.veredicto == Veredicto.SIN_EXPLICAR
    assert resultado.patrones == ()


def test_si_la_variante_con_unidades_de_mas_esta_en_la_hoja_el_cruce_la_explica_tambien():
    erp = datos(
        *compra_y_ventas("CAS-M-NEG", 5, 12, "1"),
        mov("CAS-L-NEG", 100, COMPRA, 7, "ENT/2"),
    )

    resultados = por_codigo(
        conciliar_hoja(
            hoja(erp, "CAS-M-NEG", "CAS-L-NEG"), erp, recuento(CAS_M_NEG={"almacén": 0}, CAS_L_NEG={"almacén": 0})
        )
    )

    assert resultados["CAS-L-NEG"].diferencia == -7
    assert resultados["CAS-L-NEG"].veredicto == Veredicto.PATRON_CONOCIDO
    assert [(p.variante, p.unidades) for p in resultados["CAS-L-NEG"].patrones] == [("CAS-M-NEG", 7)]
    assert resultados["CAS-M-NEG"].veredicto == Veredicto.PATRON_CONOCIDO


def test_si_al_erp_le_sobran_unidades_lo_explica_una_salida_pendiente():
    erp = datos(mov("CAS-M-NEG", 0, COMPRA, 10, "ENT/1"), mov("CAS-M-NEG", 250, TRASPASO_SALIDA, 3, "TRS/9", pendiente=True))

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp, recuento(CAS_M_NEG={"almacén": 7}))

    assert resultado.diferencia == -3
    assert resultado.veredicto == Veredicto.EXPLICADO
    assert referencias(resultado.opciones) == [["TRS/9"]]
    assert resultado.acciones == (Accion.REGISTRAR_SALIDA,)


def test_se_avisa_de_un_pendiente_mayor_aunque_otro_explique_una_parte():
    erp = datos(
        *compra_y_ventas("CAS-M-NEG", 5, 12, "1"),
        mov("CAS-M-NEG", 250, COMPRA, 10, "ENT/9", pendiente=True, base="PC-130"),
        mov("CAS-M-NEG", 251, COMPRA, 4, "ENT/10", pendiente=True, base="PC-131"),
    )

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp, recuento(CAS_M_NEG={"almacén": 0}))

    assert resultado.veredicto == Veredicto.PARCIAL
    assert referencias(resultado.opciones) == [["PC-131"]]
    assert any("PC-130" in aviso for aviso in resultado.avisos)


def test_con_muchos_pendientes_se_combinan_los_mas_recientes_y_se_avisa():
    """Los antiguos son de 2 unidades: entre ellos nunca suman 7, así que solo el reciente lo explica."""
    antiguos = tuple(mov("CAS-M-NEG", 210 + i, COMPRA, 2, f"ENT/{100 + i}", pendiente=True) for i in range(12))
    reciente = mov("CAS-M-NEG", 240, COMPRA, 7, "ENT/200", pendiente=True, base="PC-200")
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 12, "1"), *antiguos, reciente)

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp, recuento(CAS_M_NEG={"almacén": 0}))

    assert referencias(resultado.opciones) == [["PC-200"]]
    assert any("13 documentos pendientes" in aviso for aviso in resultado.avisos)


def test_la_zona_de_devoluciones_se_reconoce_aunque_cambien_mayusculas_o_espacios():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 7, "1"))

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp, recuento(CAS_M_NEG={" Devoluciones ": 1}))

    assert [p.origen for p in resultado.patrones] == [OrigenExplicacion.DEVOLUCION_SIN_REGISTRAR]


def test_lo_contado_de_un_codigo_desconocido_se_conserva():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 8, "1"))

    (resultado,) = conciliar_hoja(hoja(erp, desconocidos={"CAS-XXL-NEG": -1}), erp, recuento(CAS_XXL_NEG={"almacén": 4}))

    assert resultado.veredicto == Veredicto.CODIGO_DESCONOCIDO
    assert resultado.fisico == 4


def test_material_en_devoluciones_sin_devolucion_registrada():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 7, "1"))

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp, recuento(CAS_M_NEG={"almacén": 0, "devoluciones": 1}))

    assert resultado.diferencia == 3
    assert resultado.veredicto == Veredicto.PATRON_CONOCIDO
    assert [(p.origen, p.unidades) for p in resultado.patrones] == [(OrigenExplicacion.DEVOLUCION_SIN_REGISTRAR, 1)]
    assert resultado.sin_explicar == 2
    assert resultado.acciones == (Accion.REGISTRAR_DEVOLUCION, Accion.INVESTIGAR)
    assert resultado.gravedad == Gravedad.GRAVE


def test_material_en_la_tienda_no_se_toma_por_una_devolucion():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 9, "1"))

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp, recuento(CAS_M_NEG={"tienda": 2}))

    assert resultado.veredicto == Veredicto.SIN_EXPLICAR
    assert resultado.sin_explicar == 6
    assert resultado.acciones == (Accion.INVESTIGAR,)


def test_sin_explicar_nunca_inventa_una_causa():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 8, "1"))

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp, recuento(CAS_M_NEG={"almacén": 0}))

    assert resultado.veredicto == Veredicto.SIN_EXPLICAR
    assert resultado.opciones == ()
    assert resultado.patrones == ()
    assert resultado.sin_explicar == 3
    assert resultado.gravedad == Gravedad.GRAVE


def test_un_pendiente_mayor_que_la_diferencia_no_se_usa_pero_se_avisa():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 7, "1"), mov("CAS-M-NEG", 250, COMPRA, 4, "ENT/9", pendiente=True, base="PC-122"))

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp, recuento(CAS_M_NEG={"almacén": 0}))

    assert resultado.veredicto == Veredicto.SIN_EXPLICAR
    assert any("PC-122" in aviso for aviso in resultado.avisos)


def test_un_recuento_mayor_que_todo_lo_que_ha_entrado_es_dudoso_y_no_se_concilia():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 7, "1"), mov("CAS-M-NEG", 250, COMPRA, 4, "ENT/9", pendiente=True))

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp, recuento(CAS_M_NEG={"almacén": 200}))

    assert resultado.veredicto == Veredicto.RECUENTO_DUDOSO
    assert resultado.sin_explicar is None
    assert resultado.opciones == ()
    assert resultado.acciones == (Accion.REPETIR_RECUENTO,)
    assert resultado.gravedad == Gravedad.GRAVE
    assert any("200" in aviso and "9" in aviso for aviso in resultado.avisos)


def test_sin_punto_de_partida_no_se_puede_decir_que_un_recuento_sea_dudoso():
    erp = datos(mov("CAS-M-NEG", 10, VENTA, 1, "WEB/1"))

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp, recuento(CAS_M_NEG={"almacén": 3}))

    assert resultado.veredicto == Veredicto.SIN_EXPLICAR
    assert resultado.sin_explicar == 4


def test_si_lo_contado_coincide_con_el_erp_esta_resuelto():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 8, "1"), mov("CAS-M-NEG", 247, COMPRA, 5, "ENT/9", base="PC-121"))

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp, recuento(CAS_M_NEG={"almacén": 2}))

    assert resultado.veredicto == Veredicto.YA_RESUELTO
    assert resultado.sin_explicar == 0
    assert resultado.acciones == (Accion.NINGUNA,)
    assert resultado.gravedad == Gravedad.INFORMATIVA


def test_un_articulo_de_la_hoja_que_no_se_ha_contado_se_avisa():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 8, "1"), *compra_y_ventas("CAS-L-NEG", 5, 8, "2"))

    resultados = por_codigo(conciliar_hoja(hoja(erp, "CAS-M-NEG", "CAS-L-NEG"), erp, recuento(CAS_M_NEG={"almacén": 0})))

    assert resultados["CAS-L-NEG"].veredicto == Veredicto.SIN_CONTAR
    assert resultados["CAS-L-NEG"].acciones == (Accion.CONTAR,)


def test_un_codigo_desconocido_tras_el_recuento_pide_revisar_el_codigo():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 8, "1"))

    (resultado,) = conciliar_hoja(hoja(erp, desconocidos={"CAS-XXL-NEG": -1}), erp, recuento(CAS_M_NEG={"almacén": 0}))

    assert resultado.veredicto == Veredicto.CODIGO_DESCONOCIDO
    assert resultado.acciones == (Accion.REVISAR_CODIGO,)


def test_dos_explicaciones_tras_el_recuento_proponen_las_dos_acciones():
    erp = datos(
        *compra_y_ventas("CAS-M-NEG", 5, 9, "1"),
        mov("CAS-M-NEG", 250, COMPRA, 4, "ENT/9", pendiente=True, base="PC-125"),
        mov("CAS-M-NEG", 251, TRASPASO_ENTRADA, 4, "TRE/9", pendiente=True),
    )

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp, recuento(CAS_M_NEG={"almacén": 0}))

    assert resultado.veredicto == Veredicto.EXPLICADO
    assert referencias(resultado.opciones) == [["PC-125"], ["TRE/9"]]
    assert resultado.acciones == (Accion.DAR_ENTRADA, Accion.RECIBIR_TRASPASO)


def test_el_recuento_tiene_que_ser_de_la_misma_hoja():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 8, "1"))
    otra = Recuento(hoja="Chaquetas", fecha=FECHA_RECUENTO, lineas=())

    with pytest.raises(ValueError, match="Chaquetas"):
        conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp, otra)


def test_el_resultado_va_de_lo_mas_grave_a_lo_resuelto_y_agrupado_por_modelo():
    erp = datos(
        *compra_y_ventas("CAS-M-NEG", 5, 12, "1"),
        mov("CAS-M-NEG", 250, COMPRA, 7, "ENT/9", pendiente=True, base="PC-118"),
        *compra_y_ventas("JET-M-NEG", 5, 8, "2"),
        *compra_y_ventas("CAS-L-NEG", 5, 8, "3"),
        mov("CAS-L-NEG", 247, COMPRA, 5, "ENT/8", base="PC-121"),
        *compra_y_ventas("CAS-S-NEG", 5, 8, "4"),
    )

    resultados = conciliar_hoja(
        hoja(erp, "CAS-L-NEG", "CAS-M-NEG", "JET-M-NEG", "CAS-S-NEG"),
        erp,
        recuento(CAS_M_NEG={"almacén": 0}, JET_M_NEG={"almacén": 0}, CAS_L_NEG={"almacén": 2}, CAS_S_NEG={"almacén": 0}),
    )

    assert [(r.codigo, r.veredicto) for r in resultados] == [
        ("CAS-S-NEG", Veredicto.SIN_EXPLICAR),
        ("JET-M-NEG", Veredicto.SIN_EXPLICAR),
        ("CAS-M-NEG", Veredicto.EXPLICADO),
        ("CAS-L-NEG", Veredicto.YA_RESUELTO),
    ]
