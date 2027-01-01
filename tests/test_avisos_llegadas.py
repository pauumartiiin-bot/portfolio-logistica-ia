"""Capa: evaluación. Regla de los avisos: uno por modelo, actualización, reapertura, respuestas y contador."""

from datetime import datetime

import pytest

from comun.modelo import Articulo, DatosErp
from datos_ficticios.llegadas import escenario
from demos.demo_03_aviso_llegadas import avisos, disparador
from demos.demo_03_aviso_llegadas.disparador import Llegada
from demos.demo_03_aviso_llegadas.modelo import LineaPeticion, Respuesta, RespuestaTienda, TipoAviso

ARTICULOS = tuple(
    Articulo(ref_interna=f"CAS-{t}-NEG", descripcion="Casco Demo", talla=t, color="Negro", modelo="CAS", familia="Cascos")
    for t in ("S", "M", "L")
) + (Articulo(ref_interna="GUA-M-NEG", descripcion="Guantes Demo", talla="M", color="Negro", modelo="GUA", familia="Guantes"),)
REPOSICION = TipoAviso.REPOSICION
LUNES_8 = datetime(2026, 11, 16, 8, 0)
LUNES_10 = datetime(2026, 11, 16, 10, 0)
LUNES_12 = datetime(2026, 11, 16, 12, 0)
MARTES_8 = datetime(2026, 11, 17, 8, 0)
FIN = datetime(2026, 11, 30)
PUESTA_EN_MARCHA = datetime(2026, 11, 16)


def _llegada(ref: str, fecha: datetime, documento: str, unidades: float = 3, stock_antes: float = 0, tipo=REPOSICION) -> Llegada:
    return Llegada(
        fecha=fecha,
        documento=documento,
        ref_interna=ref,
        modelo=ref.split("-")[0],
        unidades=unidades,
        stock_antes=stock_antes,
        tipo=tipo,
    )


def _ya_lo_tengo(fecha: datetime, *refs: str) -> tuple[str, RespuestaTienda]:
    return refs[0].split("-")[0], RespuestaTienda(respuesta=Respuesta.YA_LO_TENGO, fecha=fecha, variantes=refs)


def _avisos(llegadas, respuestas=(), momento: datetime = FIN):
    return avisos.avisos_en(momento, llegadas, respuestas, ARTICULOS, desde=PUESTA_EN_MARCHA)


def test_una_llegada_que_avisa_crea_un_aviso_del_modelo():
    (aviso,) = _avisos([_llegada("CAS-M-NEG", LUNES_8, "ENT/1", unidades=4, stock_antes=1)])

    assert (aviso.modelo, aviso.descripcion, aviso.familia, aviso.creado) == ("CAS", "Casco Demo", "Cascos", LUNES_8)
    (variante,) = aviso.variantes
    assert (variante.ref_interna, variante.talla, variante.tipo, variante.stock_antes, variante.unidades_recibidas) == (
        "CAS-M-NEG",
        "M",
        REPOSICION,
        1,
        4,
    )
    assert variante.documentos == ("ENT/1",)
    assert variante.llegada == LUNES_8


def test_una_llegada_que_no_avisa_no_crea_nada():
    assert _avisos([_llegada("CAS-M-NEG", LUNES_8, "ENT/1", stock_antes=8, tipo=None)]) == ()


def test_dos_entradas_del_mismo_modelo_actualizan_el_aviso_y_no_lo_duplican():
    (aviso,) = _avisos([_llegada("CAS-M-NEG", LUNES_8, "ENT/1"), _llegada("CAS-S-NEG", LUNES_12, "ENT/2")])

    assert [v.ref_interna for v in aviso.variantes] == ["CAS-M-NEG", "CAS-S-NEG"]
    assert (aviso.creado, aviso.actualizado) == (LUNES_8, LUNES_12)


def test_una_entrada_de_una_variante_pendiente_suma_sus_unidades_aunque_no_avise():
    """D-038: a la tienda le sirve saber cuántas hay de verdad antes de pedir."""
    (aviso,) = _avisos(
        [_llegada("CAS-M-NEG", LUNES_8, "ENT/1", unidades=3), _llegada("CAS-M-NEG", LUNES_12, "ENT/2", unidades=2, stock_antes=4, tipo=None)]
    )

    (variante,) = aviso.variantes
    assert variante.unidades_recibidas == 5
    assert variante.documentos == ("ENT/1", "ENT/2")
    assert (variante.llegada, variante.stock_antes, aviso.actualizado) == (LUNES_8, 0, LUNES_12)


def test_una_entrada_que_no_avisa_de_una_variante_ya_respondida_no_cambia_nada():
    llegadas = [_llegada("CAS-M-NEG", LUNES_8, "ENT/1"), _llegada("CAS-M-NEG", LUNES_12, "ENT/2", stock_antes=4, tipo=None)]

    (aviso,) = _avisos(llegadas, [_ya_lo_tengo(LUNES_10, "CAS-M-NEG")])

    assert aviso.variantes[0].unidades_recibidas == 3
    assert not aviso.esta_pendiente


def test_un_aviso_respondido_se_reabre_solo_con_la_variante_nueva():
    llegadas = [_llegada("CAS-M-NEG", LUNES_8, "ENT/1"), _llegada("CAS-S-NEG", LUNES_12, "ENT/2")]

    (aviso,) = _avisos(llegadas, [_ya_lo_tengo(LUNES_10, "CAS-M-NEG")])

    assert [v.ref_interna for v in aviso.pendientes] == ["CAS-S-NEG"]
    assert avisos.pendientes_de_revisar((aviso,)) == 1


def test_una_variante_ya_respondida_que_vuelve_a_avisar_abre_un_aviso_nuevo_del_modelo():
    """Decisión de Pau del 22 nov (opción a): la respuesta anterior era sobre la llegada anterior."""
    llegadas = [_llegada("CAS-M-NEG", LUNES_8, "ENT/1"), _llegada("CAS-M-NEG", MARTES_8, "ENT/2", stock_antes=1)]

    anterior, nuevo = _avisos(llegadas, [_ya_lo_tengo(LUNES_10, "CAS-M-NEG")])

    assert not anterior.esta_pendiente
    assert (nuevo.creado, nuevo.variantes[0].documentos, nuevo.esta_pendiente) == (MARTES_8, ("ENT/2",), True)


def test_el_contador_cuenta_modelos_y_no_avisos():
    """Si el aviso anterior aún tiene algo pendiente y se abre otro del mismo modelo, el modelo cuenta una vez."""
    llegadas = [
        _llegada("CAS-M-NEG", LUNES_8, "ENT/1"),
        _llegada("CAS-L-NEG", LUNES_8, "ENT/1"),
        _llegada("CAS-M-NEG", MARTES_8, "ENT/2", stock_antes=1),
        _llegada("GUA-M-NEG", MARTES_8, "ENT/2"),
    ]

    resultado = _avisos(llegadas, [_ya_lo_tengo(LUNES_10, "CAS-M-NEG")])

    assert len(resultado) == 3
    assert avisos.pendientes_de_revisar(resultado) == 2


def test_las_respuestas_bajan_el_contador():
    llegadas = [_llegada("CAS-M-NEG", LUNES_8, "ENT/1"), _llegada("GUA-M-NEG", LUNES_8, "ENT/1")]
    respuestas = [_ya_lo_tengo(LUNES_10, "CAS-M-NEG")]

    assert avisos.pendientes_de_revisar(_avisos(llegadas, respuestas, LUNES_8)) == 2
    assert avisos.pendientes_de_revisar(_avisos(llegadas, respuestas, LUNES_12)) == 1


def test_lo_que_llego_antes_de_la_puesta_en_marcha_no_avisa():
    assert _avisos([_llegada("CAS-M-NEG", datetime(2026, 11, 13, 9), "ENT/0")]) == ()


def test_lo_que_pasa_despues_del_momento_no_cuenta():
    llegadas = [_llegada("CAS-M-NEG", LUNES_8, "ENT/1"), _llegada("CAS-S-NEG", LUNES_12, "ENT/2")]

    (aviso,) = _avisos(llegadas, momento=LUNES_10)

    assert [v.ref_interna for v in aviso.variantes] == ["CAS-M-NEG"]


def test_una_respuesta_justo_en_el_momento_del_calculo_ya_cuenta():
    (aviso,) = _avisos([_llegada("CAS-M-NEG", LUNES_8, "ENT/1")], [_ya_lo_tengo(LUNES_10, "CAS-M-NEG")], LUNES_10)

    assert not aviso.esta_pendiente


def test_una_respuesta_a_una_variante_que_no_esta_pendiente_se_rechaza():
    llegadas = [_llegada("CAS-M-NEG", LUNES_8, "ENT/1")]

    with pytest.raises(ValueError, match="CAS-S-NEG"):
        _avisos(llegadas, [_ya_lo_tengo(LUNES_10, "CAS-S-NEG")])
    with pytest.raises(ValueError, match="CAS-M-NEG"):
        _avisos(llegadas, [_ya_lo_tengo(LUNES_10, "CAS-M-NEG"), _ya_lo_tengo(LUNES_12, "CAS-M-NEG")])


def test_una_respuesta_a_un_modelo_sin_aviso_se_rechaza():
    with pytest.raises(ValueError, match="GUA"):
        _avisos([_llegada("CAS-M-NEG", LUNES_8, "ENT/1")], [_ya_lo_tengo(LUNES_10, "GUA-M-NEG")])


def test_una_peticion_se_guarda_con_sus_cantidades():
    pide = RespuestaTienda(
        respuesta=Respuesta.LO_PIDO,
        fecha=LUNES_10,
        variantes=("CAS-M-NEG",),
        lineas=(LineaPeticion(ref_interna="CAS-M-NEG", cantidad=2),),
    )

    (aviso,) = _avisos([_llegada("CAS-M-NEG", LUNES_8, "ENT/1")], [("CAS", pide)])

    assert aviso.respuestas == (pide,)


# --- Con el escenario completo


def _datos_del_escenario() -> DatosErp:
    return DatosErp(
        proveedores=(),
        articulos=escenario.articulos(),
        ubicaciones=(),
        pedidos=(),
        entradas=(),
        stock=escenario.stock_actual(),
        movimientos=escenario.movimientos(),
    )


def test_con_el_escenario_salen_los_avisos_esperados():
    datos = _datos_del_escenario()
    llegadas = disparador.llegadas(datos, escenario.MINIMOS_POR_FAMILIA)

    resultado = avisos.avisos_en(
        datetime(2026, 11, 20, 23, 59), llegadas, escenario.respuestas(), datos.articulos, desde=escenario.PUESTA_EN_MARCHA
    )

    assert sorted(resultado, key=lambda a: a.creado) == sorted(escenario.avisos_esperados(), key=lambda a: a.creado)


def test_con_el_escenario_el_contador_es_el_esperado_en_cada_momento():
    datos = _datos_del_escenario()
    llegadas = disparador.llegadas(datos, escenario.MINIMOS_POR_FAMILIA)

    for momento, esperado in escenario.contador_esperado().items():
        resultado = avisos.avisos_en(momento, llegadas, escenario.respuestas(), datos.articulos, desde=escenario.PUESTA_EN_MARCHA)
        assert avisos.pendientes_de_revisar(resultado) == esperado, momento


def test_la_llegada_justo_en_la_puesta_en_marcha_avisa():
    assert len(_avisos([_llegada("CAS-M-NEG", PUESTA_EN_MARCHA, "ENT/1")])) == 1


def test_una_respuesta_en_el_mismo_segundo_que_la_llegada_se_aplica_despues_de_ella():
    (aviso,) = _avisos([_llegada("CAS-M-NEG", LUNES_8, "ENT/1")], [_ya_lo_tengo(LUNES_8, "CAS-M-NEG")])

    assert not aviso.esta_pendiente


def test_con_dos_avisos_del_mismo_modelo_cada_respuesta_va_al_que_la_tiene_pendiente():
    llegadas = [
        _llegada("CAS-M-NEG", LUNES_8, "ENT/1"),
        _llegada("CAS-L-NEG", LUNES_8, "ENT/1"),
        _llegada("CAS-M-NEG", MARTES_8, "ENT/2", stock_antes=1),
        _llegada("CAS-S-NEG", datetime(2026, 11, 17, 9), "ENT/3"),
    ]
    respuestas = [_ya_lo_tengo(LUNES_10, "CAS-M-NEG"), _ya_lo_tengo(datetime(2026, 11, 17, 10), "CAS-L-NEG")]

    anterior, nuevo = _avisos(llegadas, respuestas)

    assert not anterior.esta_pendiente
    assert [v.ref_interna for v in nuevo.variantes] == ["CAS-M-NEG", "CAS-S-NEG"]
    assert nuevo.esta_pendiente
