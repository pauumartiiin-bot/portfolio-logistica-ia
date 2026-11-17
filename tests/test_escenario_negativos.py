"""Capa: evaluación. El escenario ficticio de la demo 02 es coherente y contiene los casos previstos."""

from collections import defaultdict
from datetime import datetime

import pytest

from comun.modelo import Canal, EstadoMovimiento, TipoMovimiento
from datos_ficticios.negativos import escenario

NEGATIVOS_ESPERADOS = {
    "CIN-M-NEG": -7,  # caso 1: pedido pendiente de 7
    "CIN-L-NEG": -7,  # caso 2: pedido pendiente de 4
    "CJT-M-NEG": -7,  # caso 6: talla cruzada con la L
    "CJT-S-NEG": -2,  # caso 12: mismo modelo
    "CJT-S-BLA": -3,  # caso 12: mismo modelo
    "CIN-XXL-NEG": -1,  # caso 10: no existe en el ERP
    "CHT-M-NEG": -5,  # caso 3: traspaso en tránsito
    "CHP-L-NEG": -2,  # caso 4: devolución sin registrar
    "CHT-L-NEG": -4,  # caso 5: material de franquicia sin traspaso
    "CHT-S-NEG": -3,  # caso 7: se resolvió después de la exportación
    "CHP-M-GRI": -1,  # caso 9: sin punto de partida
    "PTT-M-NEG": -3,  # caso 8: sin explicar
    "PTT-L-NEG": -2,  # caso 11: recuento absurdo
    "PTV-42-AZU": -6,
    "PTV-40-AZU": -2,
    "PTT-S-NEG": -4,  # dos explicaciones posibles
}
CODIGO_INEXISTENTE = "CIN-XXL-NEG"
FIN_DE_LA_HISTORIA_NORMAL = datetime(2026, 10, 10, 23, 59)


def _hechos(ref: str):
    return sorted(
        (m for m in escenario.movimientos() if m.ref_interna == ref and m.estado == EstadoMovimiento.HECHO),
        key=lambda m: m.fecha,
    )


def _saldo_minimo(ref: str, hasta: datetime | None = None) -> float:
    saldo, minimo = 0.0, 0.0
    for movimiento in _hechos(ref):
        if hasta and movimiento.fecha > hasta:
            break
        saldo += movimiento.cantidad
        minimo = min(minimo, saldo)
    return minimo


def _pendientes(ref: str):
    return [m for m in escenario.movimientos() if m.ref_interna == ref and m.estado == EstadoMovimiento.PENDIENTE]


def test_dos_construcciones_seguidas_dan_los_mismos_documentos():
    """Entre procesos distintos lo comprueba el test de los CSV del repositorio."""
    primero = escenario.documentos()
    escenario.documentos.cache_clear()

    assert escenario.documentos() == primero


@pytest.mark.parametrize(("mes", "dia"), [(10, 20), (3, 12)])
def test_un_dia_mal_tecleado_en_el_guion_se_rechaza(mes, dia):
    with pytest.raises(ValueError):
        escenario._miercoles(mes, dia)
    with pytest.raises(ValueError):
        escenario._sabado(mes, dia)


def test_el_cierre_solo_reparte_unidades_enteras():
    assert sum(escenario._ventas_de_cierre(11).values()) == 11
    assert escenario._ventas_de_cierre(0) == {}
    with pytest.raises(ValueError):
        escenario._ventas_de_cierre(2.5)


def test_hay_27_variantes_de_tres_familias():
    articulos = escenario.articulos()

    assert len(articulos) == 27
    assert len({a.ref_interna for a in articulos}) == 27
    assert set(escenario.FAMILIAS.values()) == {"Cascos", "Chaquetas", "Pantalones"}
    assert all(len(a.ean) == 13 for a in articulos)


def test_el_historial_del_periodo_cubre_al_menos_seis_meses():
    fechas = [m.fecha for m in escenario.movimientos_del_periodo() if m.estado == EstadoMovimiento.HECHO]

    assert min(fechas) >= escenario.PERIODO_DESDE
    assert (max(fechas) - min(fechas)).days >= 180


def test_cada_linea_de_las_hojas_trae_el_negativo_previsto():
    lineas = {l.codigo: l.stock_actual for hoja in escenario.hojas() for l in hoja.lineas}

    assert lineas == NEGATIVOS_ESPERADOS


def test_el_stock_de_la_hoja_es_la_suma_de_lo_hecho_hasta_la_exportacion():
    for hoja in escenario.hojas():
        assert hoja.fecha_exportacion == escenario.FECHA_EXPORTACION
        for linea in hoja.lineas:
            if linea.codigo != CODIGO_INEXISTENTE:
                sumado = sum(m.cantidad for m in _hechos(linea.codigo) if m.fecha <= hoja.fecha_exportacion)
                assert linea.stock_actual == sumado


def test_hay_tres_hojas_de_entre_5_y_10_articulos_por_familia():
    hojas = escenario.hojas()

    assert [h.nombre for h in hojas] == ["Cascos", "Chaquetas", "Pantalones"]
    assert all(5 <= len(h.lineas) <= 10 for h in hojas)
    por_ref = {a.ref_interna: a for a in escenario.articulos()}
    for hoja in hojas:
        for linea in hoja.lineas:
            if linea.codigo != CODIGO_INEXISTENTE:
                assert escenario.FAMILIAS[por_ref[linea.codigo].modelo] == hoja.nombre


def test_el_codigo_inexistente_no_esta_en_el_catalogo():
    assert CODIGO_INEXISTENTE not in {a.ref_interna for a in escenario.articulos()}


def test_los_articulos_sin_caso_nunca_quedan_en_negativo():
    con_caso = set(NEGATIVOS_ESPERADOS)

    for articulo in escenario.articulos():
        if articulo.ref_interna not in con_caso:
            assert _saldo_minimo(articulo.ref_interna) == 0, articulo.ref_interna


@pytest.mark.parametrize("ref", sorted(set(NEGATIVOS_ESPERADOS) - {CODIGO_INEXISTENTE, "CHP-M-GRI"}))
def test_los_articulos_con_caso_estan_a_cero_antes_de_su_historia(ref):
    assert _saldo_minimo(ref, FIN_DE_LA_HISTORIA_NORMAL) == 0
    assert escenario.stock_en(FIN_DE_LA_HISTORIA_NORMAL)[ref] == 0


@pytest.mark.parametrize(
    ("ref", "pedido", "cantidad"),
    [("CIN-M-NEG", "PC-118", 7), ("CIN-L-NEG", "PC-119", 4), ("CJT-S-NEG", "PC-120", 2), ("CJT-S-BLA", "PC-120", 3)],
)
def test_los_pedidos_pendientes_de_los_casos_1_2_y_12(ref, pedido, cantidad):
    (pendiente,) = _pendientes(ref)

    assert pendiente.tipo == TipoMovimiento.ENTRADA_COMPRA
    assert pendiente.documento_base == pedido
    assert pendiente.cantidad == cantidad


def test_caso_3_hay_un_traspaso_de_entrada_en_transito():
    (pendiente,) = _pendientes("CHT-M-NEG")

    assert pendiente.tipo == TipoMovimiento.TRASPASO_ENTRADA
    assert pendiente.cantidad == 5


@pytest.mark.parametrize("ref", ["CHP-L-NEG", "CHT-L-NEG", "PTT-M-NEG"])
def test_casos_4_5_y_8_no_tienen_nada_pendiente_en_el_erp(ref):
    assert _pendientes(ref) == []


def test_caso_6_la_talla_cruzada_deja_7_de_mas_en_la_talla_l():
    assert escenario.stock_en(escenario.FECHA_EXPORTACION)["CJT-L-NEG"] == 7
    assert _pendientes("CJT-M-NEG") == []


def test_caso_7_la_entrada_posterior_a_la_exportacion_deja_el_stock_en_positivo():
    actual = {s.ref_interna: s.cantidad for s in escenario.stock_actual()}

    assert actual["CHT-S-NEG"] == 2
    assert _pendientes("CHT-S-NEG") == []


def test_caso_9_el_primer_movimiento_del_periodo_es_una_salida():
    todos = _hechos("CHP-M-GRI")
    del_periodo = [m for m in todos if m.fecha >= escenario.PERIODO_DESDE]

    assert todos[0].fecha < escenario.PERIODO_DESDE
    assert del_periodo[0].tipo == TipoMovimiento.SALIDA_VENTA
    assert all(m.ref_interna != "CHP-M-GRI" or m.fecha >= escenario.PERIODO_DESDE for m in escenario.movimientos_del_periodo())


def test_hay_dos_explicaciones_posibles_para_el_pantalon_s():
    tipos = {m.tipo for m in _pendientes("PTT-S-NEG")}

    assert tipos == {TipoMovimiento.ENTRADA_COMPRA, TipoMovimiento.TRASPASO_ENTRADA}
    assert all(m.cantidad == 4 for m in _pendientes("PTT-S-NEG"))


def test_las_ventas_llevan_canal_y_hay_de_los_dos():
    ventas = [m for m in escenario.movimientos() if m.tipo == TipoMovimiento.SALIDA_VENTA]

    assert all(m.canal is not None for m in ventas)
    assert {m.canal for m in ventas} == {Canal.WEB, Canal.TIENDA}


def test_hay_traspasos_y_devoluciones_registrados():
    tipos = {m.tipo for m in escenario.movimientos() if m.estado == EstadoMovimiento.HECHO}

    assert {TipoMovimiento.TRASPASO_SALIDA, TipoMovimiento.TRASPASO_ENTRADA, TipoMovimiento.DEVOLUCION_CLIENTE} <= tipos


def test_cada_documento_tiene_un_numero_unico_y_un_solo_tipo():
    documentos = escenario.documentos()
    numeros = [d.numero for d in documentos]
    por_numero = defaultdict(set)
    for movimiento in escenario.movimientos():
        por_numero[movimiento.documento].add((movimiento.fecha, movimiento.tipo, movimiento.estado))

    assert len(numeros) == len(set(numeros))
    assert all(len(variantes) == 1 for variantes in por_numero.values())
    assert set(por_numero) == set(numeros)


def test_los_movimientos_solo_nombran_articulos_del_catalogo():
    referencias = {a.ref_interna for a in escenario.articulos()}

    assert {m.ref_interna for m in escenario.movimientos()} <= referencias


def test_el_stock_actual_cubre_todos_los_articulos():
    actual = escenario.stock_actual()

    assert {s.ref_interna for s in actual} == {a.ref_interna for a in escenario.articulos()}
    assert {s.ubicacion for s in actual} == {escenario.UBICACION_STOCK}


def test_los_recuentos_van_por_zona_y_no_cuentan_el_codigo_inexistente():
    recuentos = escenario.recuentos()
    lineas = [l for r in recuentos for l in r.lineas]

    assert [r.hoja for r in recuentos] == ["Cascos", "Chaquetas", "Pantalones"]
    assert {l.zona for l in lineas} == set(escenario.ZONAS)
    assert CODIGO_INEXISTENTE not in {l.codigo for l in lineas}
    assert all(r.fecha > escenario.FECHA_EXPORTACION for r in recuentos)


@pytest.mark.parametrize(
    ("codigo", "zona", "cantidad"),
    [
        ("CHP-L-NEG", "devoluciones", 1),  # caso 4
        ("CHT-L-NEG", "tienda", 2),  # caso 5
        ("CHT-S-NEG", "almacén", 2),  # caso 7
        ("PTT-L-NEG", "almacén", 200),  # caso 11: número absurdo
        ("CJT-L-NEG", "almacén", 0),  # caso 6: la talla que sobra en el ERP no está
    ],
)
def test_lo_contado_en_los_casos_con_material_fisico(codigo, zona, cantidad):
    contado = {(l.codigo, l.zona): l.cantidad for r in escenario.recuentos() for l in r.lineas}

    assert contado[(codigo, zona)] == cantidad


def test_estan_los_doce_casos_minimos_y_el_de_las_dos_explicaciones():
    casos = escenario.casos()
    lineas_por_hoja = {h.nombre: {l.codigo for l in h.lineas} for h in escenario.hojas()}
    catalogo = {a.ref_interna for a in escenario.articulos()} | {CODIGO_INEXISTENTE}

    assert sorted(c.numero for c in casos) == list(range(1, 14))
    for caso in casos:
        assert set(caso.codigos) <= lineas_por_hoja[caso.hoja], caso.numero
        assert set(caso.codigos) <= catalogo, caso.numero


def test_lo_contado_ademas_de_la_hoja_cuadra_con_el_erp_salvo_la_talla_cruzada():
    """Esos artículos se cuentan para descartar cruces: solo CJT-L-NEG tiene unidades de más en el ERP."""
    actual = {s.ref_interna: s.cantidad for s in escenario.stock_actual()}
    contado = defaultdict(float)
    for linea in (l for r in escenario.recuentos() for l in r.lineas):
        contado[linea.codigo] += linea.cantidad

    ademas = {c for codigos in escenario.CONTADOS_ADEMAS.values() for c in codigos}
    assert {c for c in ademas if contado[c] != actual[c]} == {"CJT-L-NEG"}
