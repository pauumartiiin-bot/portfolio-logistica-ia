"""Capa: evaluación. Regla del calendario de listas (D-038) y de las listas de bajada por día y familia.

Fechas de referencia: el lunes 16 de noviembre de 2026; el sábado 21 está cerrado. En diciembre, el sábado 5 se
abre (primer sábado del mes) y el martes 8 es festivo.
"""

from datetime import date, datetime

import pytest

from comun.modelo import Articulo
from datos_ficticios.llegadas import escenario
from demos.demo_03_aviso_llegadas import bajada
from demos.demo_03_aviso_llegadas.bajada import Bajada, MomentoBajada
from demos.demo_03_aviso_llegadas.modelo import Calendario, LineaPeticion, Respuesta, RespuestaTienda

CALENDARIO = Calendario(sabados_abiertos=frozenset({date(2026, 12, 5)}), festivos=frozenset({date(2026, 12, 8)}))
MANANA, TARDE = MomentoBajada.MANANA, MomentoBajada.TARDE


@pytest.mark.parametrize(
    ("momento", "lista"),
    [
        (datetime(2026, 11, 16, 11, 0), date(2026, 11, 16)),  # lunes por la mañana
        (datetime(2026, 11, 16, 20, 0), date(2026, 11, 16)),  # justo al cierre: entra
        (datetime(2026, 11, 16, 20, 0, 1), date(2026, 11, 17)),  # un segundo después: al día siguiente
        (datetime(2026, 11, 16, 7, 0), date(2026, 11, 16)),  # antes de abrir: la lista de ese día
        (datetime(2026, 11, 20, 19, 0), date(2026, 11, 20)),  # viernes con el sábado cerrado: cierra a las 20
        (datetime(2026, 11, 20, 21, 0), date(2026, 11, 23)),  # viernes después del cierre: lunes
        (datetime(2026, 11, 21, 10, 0), date(2026, 11, 23)),  # sábado cerrado: lunes
        (datetime(2026, 11, 22, 12, 0), date(2026, 11, 23)),  # domingo: lunes
        (datetime(2026, 12, 4, 18, 0), date(2026, 12, 4)),  # víspera de un sábado abierto: cierra a las 18
        (datetime(2026, 12, 4, 18, 30), date(2026, 12, 5)),  # después de las 18: la del sábado
        (datetime(2026, 12, 5, 19, 0), date(2026, 12, 5)),  # sábado abierto
        (datetime(2026, 12, 5, 21, 0), date(2026, 12, 7)),  # sábado después del cierre: lunes
        (datetime(2026, 12, 7, 21, 0), date(2026, 12, 9)),  # lunes tarde: el martes es festivo, va al miércoles
        (datetime(2026, 12, 8, 10, 0), date(2026, 12, 9)),  # festivo: siguiente día de apertura
    ],
)
def test_cada_peticion_entra_en_la_lista_que_le_toca(momento, lista):
    assert bajada.lista_de(momento, CALENDARIO) == lista


@pytest.mark.parametrize(
    ("dia", "esperada"),
    [
        (date(2026, 11, 16), Bajada(dia=date(2026, 11, 17), momento=MANANA)),
        (date(2026, 11, 20), Bajada(dia=date(2026, 11, 23), momento=MANANA)),  # la del viernes, el lunes
        (date(2026, 12, 4), Bajada(dia=date(2026, 12, 4), momento=TARDE)),  # víspera de sábado abierto: esa tarde
        (date(2026, 12, 5), Bajada(dia=date(2026, 12, 7), momento=MANANA)),  # la del sábado, el lunes
        (date(2026, 12, 7), Bajada(dia=date(2026, 12, 9), momento=MANANA)),  # se salta el festivo
    ],
)
def test_cada_lista_se_baja_cuando_toca(dia, esperada):
    assert bajada.bajada_de(dia, CALENDARIO) == esperada


@pytest.mark.parametrize("dia", [date(2026, 11, 21), date(2026, 11, 22), date(2026, 12, 8)])
def test_un_dia_cerrado_no_tiene_lista(dia):
    assert not bajada.es_dia_de_apertura(dia, CALENDARIO)
    with pytest.raises(ValueError, match="no abre"):
        bajada.bajada_de(dia, CALENDARIO)


def test_un_calendario_sin_dias_de_apertura_se_rechaza_en_vez_de_buscar_para_siempre():
    todo_festivo = Calendario(festivos=frozenset(date.fromordinal(date(2026, 1, 1).toordinal() + n) for n in range(800)))

    with pytest.raises(ValueError, match="apertura"):
        bajada.lista_de(datetime(2026, 1, 1, 10), todo_festivo)


def test_las_tallas_van_en_su_orden_natural_y_no_alfabetico():
    tallas = ["XL", "M", "XS", "L", "XXL", "S", "Única", "44", "40", "42"]

    assert sorted(tallas, key=bajada.orden_de_talla) == ["XS", "S", "M", "L", "XL", "XXL", "40", "42", "44", "Única"]


# --- Listas de bajada


def _articulo(ref: str, descripcion: str, talla: str, color: str, familia: str | None = "Cascos") -> Articulo:
    return Articulo(ref_interna=ref, descripcion=descripcion, talla=talla, color=color, modelo=ref.split("-")[0], familia=familia)


ARTICULOS = (
    _articulo("CIR-S-NEG", "Casco Rally", "S", "Negro"),
    _articulo("CIR-M-NEG", "Casco Rally", "M", "Negro"),
    _articulo("CJA-L-BLA", "Casco Jet", "L", "Blanco"),
    _articulo("CHV-M-NEG", "Chaqueta Ventisca", "M", "Negro", "Chaquetas"),
    _articulo("RAR-U-NEG", "Artículo raro", "U", "Negro", None),
)


def _pide(momento: datetime, *lineas: tuple[str, int]) -> RespuestaTienda:
    return RespuestaTienda(
        respuesta=Respuesta.LO_PIDO,
        fecha=momento,
        variantes=tuple(r for r, _ in lineas),
        lineas=tuple(LineaPeticion(ref_interna=r, cantidad=c) for r, c in lineas),
    )


def test_una_lista_por_dia_y_familia_ordenada_por_modelo_color_y_talla():
    respuestas = (
        _pide(datetime(2026, 11, 16, 10), ("CIR-M-NEG", 1), ("CIR-S-NEG", 2)),
        _pide(datetime(2026, 11, 16, 11), ("CJA-L-BLA", 1)),
        _pide(datetime(2026, 11, 16, 12), ("CHV-M-NEG", 3)),
    )

    listas = bajada.listas_de_bajada(respuestas, ARTICULOS, CALENDARIO)

    assert [(l.dia, l.familia) for l in listas] == [(date(2026, 11, 16), "Cascos"), (date(2026, 11, 16), "Chaquetas")]
    assert [(l.ref_interna, l.cantidad) for l in listas[0].lineas] == [("CJA-L-BLA", 1), ("CIR-S-NEG", 2), ("CIR-M-NEG", 1)]


def test_dos_peticiones_de_la_misma_variante_en_la_misma_lista_se_suman():
    respuestas = (_pide(datetime(2026, 11, 16, 10), ("CIR-M-NEG", 1)), _pide(datetime(2026, 11, 16, 19), ("CIR-M-NEG", 2)))

    (lista,) = bajada.listas_de_bajada(respuestas, ARTICULOS, CALENDARIO)

    assert [(l.ref_interna, l.cantidad) for l in lista.lineas] == [("CIR-M-NEG", 3)]


def test_la_misma_variante_pedida_antes_y_despues_del_cierre_va_a_dos_listas():
    respuestas = (_pide(datetime(2026, 11, 16, 10), ("CIR-M-NEG", 1)), _pide(datetime(2026, 11, 16, 21), ("CIR-M-NEG", 2)))

    listas = bajada.listas_de_bajada(respuestas, ARTICULOS, CALENDARIO)

    assert [(l.dia, l.lineas[0].cantidad) for l in listas] == [(date(2026, 11, 16), 1), (date(2026, 11, 17), 2)]


def test_ya_lo_tengo_y_no_lo_quiero_no_van_a_ninguna_lista():
    respuestas = (
        RespuestaTienda(respuesta=Respuesta.YA_LO_TENGO, fecha=datetime(2026, 11, 16, 10), variantes=("CIR-M-NEG",)),
        RespuestaTienda(respuesta=Respuesta.NO_LO_QUIERO, fecha=datetime(2026, 11, 16, 10), variantes=("CIR-S-NEG",)),
    )

    assert bajada.listas_de_bajada(respuestas, ARTICULOS, CALENDARIO) == ()


def test_sin_peticiones_no_hay_listas():
    assert bajada.listas_de_bajada((), ARTICULOS, CALENDARIO) == ()


def test_un_articulo_sin_familia_va_a_una_lista_aparte():
    (lista,) = bajada.listas_de_bajada((_pide(datetime(2026, 11, 16, 10), ("RAR-U-NEG", 1)),), ARTICULOS, CALENDARIO)

    assert lista.familia == bajada.SIN_FAMILIA


def test_una_peticion_de_un_articulo_que_no_existe_se_rechaza():
    with pytest.raises(ValueError, match="NO-EXISTE"):
        bajada.listas_de_bajada((_pide(datetime(2026, 11, 16, 10), ("NO-EXISTE", 1)),), ARTICULOS, CALENDARIO)


def test_con_el_escenario_salen_las_listas_esperadas():
    respuestas = tuple(r for _, r in escenario.respuestas())

    assert bajada.listas_de_bajada(respuestas, escenario.articulos(), escenario.calendario()) == escenario.bajadas_esperadas()


def test_un_segundo_y_medio_despues_del_cierre_ya_es_la_lista_siguiente():
    assert bajada.lista_de(datetime(2026, 11, 16, 20, 0, 0, 500_000), CALENDARIO) == date(2026, 11, 17)


def test_si_el_viernes_es_festivo_y_el_sabado_abre_la_lista_del_jueves_baja_el_sabado():
    calendario = Calendario(sabados_abiertos=frozenset({date(2026, 12, 5)}), festivos=frozenset({date(2026, 12, 4)}))

    assert bajada.lista_de(datetime(2026, 12, 3, 21, 0), calendario) == date(2026, 12, 5)
    assert bajada.bajada_de(date(2026, 12, 3), calendario) == Bajada(dia=date(2026, 12, 5), momento=MANANA)


def test_las_tallas_raras_no_rompen_el_orden():
    assert sorted(["²", "4XL", "42.5", "M"], key=bajada.orden_de_talla)[0] == "M"


def test_dos_modelos_con_la_misma_descripcion_no_se_mezclan_en_la_lista():
    articulos = (
        _articulo("AAA-M-NEG", "Casco", "M", "Negro"),
        _articulo("BBB-S-NEG", "Casco", "S", "Negro"),
        _articulo("AAA-L-NEG", "Casco", "L", "Negro"),
    )
    respuestas = (_pide(datetime(2026, 11, 16, 10), ("AAA-M-NEG", 1), ("BBB-S-NEG", 1), ("AAA-L-NEG", 1)),)

    (lista,) = bajada.listas_de_bajada(respuestas, articulos, CALENDARIO)

    assert [l.ref_interna for l in lista.lineas] == ["AAA-M-NEG", "AAA-L-NEG", "BBB-S-NEG"]
