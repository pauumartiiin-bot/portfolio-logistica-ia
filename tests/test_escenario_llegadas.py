"""Capa: evaluación. El escenario ficticio de la demo 03 es coherente y contiene los casos previstos.

Los niveles de stock y las listas de esta prueba están escritos a mano, aparte del escenario: si alguien cambia
el escenario sin querer, la prueba lo detecta.
"""

from collections import defaultdict
from datetime import datetime, timedelta

from comun.modelo import EstadoMovimiento, TipoMovimiento
from datos_ficticios.llegadas import escenario
from demos.demo_03_aviso_llegadas.modelo import Respuesta, TipoAviso

INICIO_SEMANA = datetime(2026, 11, 16)
FIN_SEMANA = datetime(2026, 11, 20, 23, 59)
NIVELES_ANTES_DE_LA_SEMANA = {
    "CHI-M-NEG": 0,
    "CHI-L-NEG": 4,
    "PTR-S-NEG": 0,
    "PTR-M-NEG": -2,
    "PTR-L-NEG": 6,
    "PTR-XL-NEG": 9,
    "PTV-40-AZU": 10,
    "PTV-42-AZU": 12,
    "PTV-44-AZU": 9,
    "GTV-S-NEG": 5,
    "GTV-M-NEG": 3,
    "GTV-L-NEG": 8,
    "GTV-XL-NEG": 7,
    "CIR-S-NEG": 0,
    "CIR-M-NEG": 1,
    "CIR-L-NEG": 2,
    "CIR-XL-NEG": 4,
    "CJA-S-BLA": 0,
    "CJA-M-BLA": 0,
    "CJA-L-BLA": 3,
}
SIN_HISTORIA_ANTES_DE_LA_SEMANA = ("CHV", "CHU", "CHI-M-ROJ", "CHI-L-ROJ")
ENTRADAS_DE_LA_SEMANA_SIN_AVISO = {
    "PTR-L-NEG",  # caso 2: tenía 6, por encima del mínimo
    "GTV-S-NEG",  # caso 3: tenía 5, igual al mínimo
    "GTV-L-NEG",  # caso 4: tenía 8
    "CIR-L-NEG",  # caso 7: tenía 2, igual al mínimo de los cascos
    "PTV-42-AZU",  # entrada corriente: tenía 12
    "CJA-M-BLA",  # caso 11: devolución de cliente
}
PUEDEN_AVISAR = {TipoMovimiento.ENTRADA_COMPRA, TipoMovimiento.TRASPASO_ENTRADA}


def _hechos() -> list:
    return sorted((m for m in escenario.movimientos() if m.estado == EstadoMovimiento.HECHO), key=lambda m: m.fecha)


def _stock_justo_antes(ref: str, documento: str) -> float:
    """Suma de lo hecho antes del documento, sin contarlo."""
    fecha = next(m.fecha for m in escenario.movimientos() if m.documento == documento)
    return sum(m.cantidad for m in _hechos() if m.ref_interna == ref and m.fecha < fecha)


def _modelo(ref: str) -> str:
    return ref.split("-")[0]


def _primera_entrada(clave: str, *, por_modelo: bool) -> datetime | None:
    fechas = [
        m.fecha
        for m in _hechos()
        if m.tipo in PUEDEN_AVISAR and (_modelo(m.ref_interna) == clave if por_modelo else m.ref_interna == clave)
    ]
    return min(fechas, default=None)


# --- Catálogo


def test_el_catalogo_tiene_43_variantes_con_su_familia():
    articulos = escenario.articulos()

    assert len(articulos) == 43
    assert len({a.ref_interna for a in articulos}) == 43
    assert len({a.ean for a in articulos}) == 43
    assert {a.familia for a in articulos} == {"Cascos", "Chaquetas", "Pantalones", "Guantes"}


def test_los_cascos_tienen_minimo_2_y_el_resto_5():
    assert escenario.MINIMOS_POR_FAMILIA == {"Cascos": 2, "Chaquetas": 5, "Pantalones": 5, "Guantes": 5}


def test_todas_las_variantes_de_un_modelo_son_de_la_misma_familia():
    familias = defaultdict(set)
    for articulo in escenario.articulos():
        familias[articulo.modelo].add(articulo.familia)

    assert all(len(f) == 1 for f in familias.values())


# --- Historia hasta la semana de evaluación


def test_el_stock_antes_de_la_semana_es_el_previsto():
    stock = escenario.stock_en(INICIO_SEMANA - timedelta(seconds=1))

    assert {ref: stock[ref] for ref in NIVELES_ANTES_DE_LA_SEMANA} == NIVELES_ANTES_DE_LA_SEMANA


def test_lo_nuevo_no_tiene_ningun_movimiento_antes_de_la_semana():
    antes = [m for m in escenario.movimientos() if m.fecha < INICIO_SEMANA]

    for prefijo in SIN_HISTORIA_ANTES_DE_LA_SEMANA:
        assert not [m for m in antes if m.ref_interna.startswith(prefijo)], prefijo


def test_solo_el_pantalon_m_llega_a_estar_en_negativo():
    saldo: dict[str, float] = defaultdict(float)
    en_negativo = set()
    for movimiento in _hechos():
        saldo[movimiento.ref_interna] += movimiento.cantidad
        if saldo[movimiento.ref_interna] < 0:
            en_negativo.add(movimiento.ref_interna)

    assert en_negativo == {"PTR-M-NEG"}


def test_todo_esta_hecho_y_no_hay_pendientes():
    assert all(m.estado == EstadoMovimiento.HECHO for m in escenario.movimientos())


def test_las_fechas_de_la_semana_son_de_lunes_a_viernes_del_16_al_20():
    de_la_semana = [d for d in escenario.documentos() if d.fecha >= INICIO_SEMANA]

    assert de_la_semana
    assert all(d.fecha <= FIN_SEMANA for d in de_la_semana)


def test_los_numeros_de_documento_no_se_repiten():
    numeros = [d.numero for d in escenario.documentos()]

    assert len(numeros) == len(set(numeros))


def test_hay_ventas_despues_de_alguna_entrada_de_la_semana():
    """Así el stock de antes no se puede sacar del stock actual sin mirar los movimientos."""
    ventas = [m for m in _hechos() if m.fecha >= INICIO_SEMANA and m.tipo == TipoMovimiento.SALIDA_VENTA]

    assert {m.ref_interna for m in ventas} >= {"CHV-M-NEG", "PTR-L-NEG", "GTV-M-NEG"}


def test_restar_la_entrada_al_stock_actual_daria_un_aviso_falso():
    """El pantalón L tenía 6 (no avisa), pero tras la venta del miércoles «actual menos entrada» da 4 (avisaría).

    Una regla que no mire los movimientos de después fallaría aquí.
    """
    actual = escenario.stock_en(FIN_SEMANA)["PTR-L-NEG"]
    entrada = 4

    assert NIVELES_ANTES_DE_LA_SEMANA["PTR-L-NEG"] >= escenario.MINIMOS_POR_FAMILIA["Pantalones"]
    assert actual - entrada < escenario.MINIMOS_POR_FAMILIA["Pantalones"]


def test_hay_una_peticion_justo_a_la_hora_de_cierre_y_otra_despues():
    cierre = escenario.calendario().hora_cierre
    horas = [r.fecha.time() for _, r in escenario.respuestas() if r.respuesta == Respuesta.LO_PIDO]

    assert cierre in horas
    assert any(h > cierre for h in horas)


def test_el_caso_11_es_una_devolucion_y_el_13_un_traspaso_de_entrada():
    tipos = {(m.ref_interna, m.tipo) for m in _hechos() if m.fecha >= INICIO_SEMANA}

    assert ("CJA-M-BLA", TipoMovimiento.DEVOLUCION_CLIENTE) in tipos
    assert ("CJA-S-BLA", TipoMovimiento.TRASPASO_ENTRADA) in tipos


# --- Lo esperado: avisos, respuestas, listas de bajada y contador


def test_cada_variante_avisada_tiene_el_stock_de_antes_y_las_unidades_de_sus_entradas():
    for aviso in escenario.avisos_esperados():
        for variante in aviso.variantes:
            primera = variante.documentos[0]
            recibidas = sum(
                m.cantidad
                for m in escenario.movimientos()
                if m.ref_interna == variante.ref_interna and m.documento in variante.documentos
            )
            assert _stock_justo_antes(variante.ref_interna, primera) == variante.stock_antes, variante.ref_interna
            assert recibidas == variante.unidades_recibidas, variante.ref_interna


def test_cada_variante_avisada_sale_de_una_compra_o_de_un_traspaso():
    tipos = {m.documento: m.tipo for m in escenario.movimientos()}

    for aviso in escenario.avisos_esperados():
        for variante in aviso.variantes:
            assert all(tipos[d] in PUEDEN_AVISAR for d in variante.documentos), variante.ref_interna


def test_el_tipo_de_cada_variante_avisada_cuadra_con_su_historia():
    minimos = escenario.MINIMOS_POR_FAMILIA
    for aviso in escenario.avisos_esperados():
        for variante in aviso.variantes:
            fecha = next(m.fecha for m in escenario.movimientos() if m.documento == variante.documentos[0])
            del_modelo = _primera_entrada(aviso.modelo, por_modelo=True)
            de_la_variante = _primera_entrada(variante.ref_interna, por_modelo=False)
            if variante.tipo == TipoAviso.NUEVO:
                assert del_modelo == fecha, variante.ref_interna
            elif variante.tipo == TipoAviso.VARIANTE_NUEVA:
                assert del_modelo < fecha and de_la_variante == fecha, variante.ref_interna
            else:
                assert de_la_variante < fecha, variante.ref_interna
                assert variante.stock_antes < minimos[aviso.familia], variante.ref_interna


def test_las_entradas_de_la_semana_que_no_avisan_son_las_previstas():
    avisadas = {v.ref_interna for a in escenario.avisos_esperados() for v in a.variantes}
    entradas = {
        m.ref_interna
        for m in _hechos()
        if m.fecha >= INICIO_SEMANA and m.tipo in PUEDEN_AVISAR | {TipoMovimiento.DEVOLUCION_CLIENTE}
    }

    assert entradas - avisadas == ENTRADAS_DE_LA_SEMANA_SIN_AVISO


def test_hay_un_solo_aviso_por_modelo_y_el_de_18_variantes_es_la_chaqueta_urbana():
    avisos = escenario.avisos_esperados()
    por_modelo = {a.modelo: a for a in avisos}

    assert len(por_modelo) == len(avisos) == 7
    assert len(por_modelo["CHU"].variantes) == 18


def test_las_dos_entradas_del_casco_del_jueves_actualizan_el_mismo_aviso():
    casco = next(a for a in escenario.avisos_esperados() if a.modelo == "CIR")

    assert casco.creado == datetime(2026, 11, 19, 8, 30)
    assert casco.actualizado == datetime(2026, 11, 19, 13, 0)


def test_las_respuestas_son_las_de_los_avisos():
    en_avisos = sorted(
        (r.fecha, a.modelo, r.respuesta) for a in escenario.avisos_esperados() for r in a.respuestas
    )
    sueltas = sorted((r.fecha, modelo, r.respuesta) for modelo, r in escenario.respuestas())

    assert en_avisos == sueltas


def test_al_final_de_la_semana_todo_esta_respondido():
    assert not any(a.esta_pendiente for a in escenario.avisos_esperados())


def test_lo_pedido_y_lo_que_baja_suman_lo_mismo_por_variante():
    pedido: dict[str, int] = defaultdict(int)
    for _, respuesta in escenario.respuestas():
        if respuesta.respuesta == Respuesta.LO_PIDO:
            for linea in respuesta.lineas:
                pedido[linea.ref_interna] += linea.cantidad
    baja: dict[str, int] = defaultdict(int)
    for lista in escenario.bajadas_esperadas():
        for linea in lista.lineas:
            baja[linea.ref_interna] += linea.cantidad

    assert baja == pedido


def test_cada_lista_de_bajada_es_de_una_sola_familia():
    familia = {a.ref_interna: a.familia for a in escenario.articulos()}

    for lista in escenario.bajadas_esperadas():
        assert {familia[l.ref_interna] for l in lista.lineas} == {lista.familia}


def test_la_llegada_de_cada_variante_es_la_de_su_primera_entrada():
    fecha_de = {m.documento: m.fecha for m in escenario.movimientos()}

    for aviso in escenario.avisos_esperados():
        for variante in aviso.variantes:
            assert variante.llegada == fecha_de[variante.documentos[0]], variante.ref_interna


def test_el_contador_esperado_cuadra_con_los_avisos_y_sus_respuestas():
    fecha_de = {m.documento: m.fecha for m in escenario.movimientos()}
    for momento, esperado in escenario.contador_esperado().items():
        pendientes = 0
        for aviso in escenario.avisos_esperados():
            llegadas = {v.ref_interna for v in aviso.variantes if fecha_de[v.documentos[0]] <= momento}
            respondidas = {ref for r in aviso.respuestas if r.fecha <= momento for ref in r.variantes}
            pendientes += bool(llegadas - respondidas)
        assert pendientes == esperado, momento


def test_el_viernes_el_contador_esta_a_cero():
    assert escenario.contador_esperado()[datetime(2026, 11, 20, 12, 0)] == 0


def test_estan_los_14_casos():
    assert [c.numero for c in escenario.casos()] == list(range(1, 15))
