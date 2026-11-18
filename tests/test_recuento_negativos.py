"""Capa: evaluación. Hoja de recuento ciega y registro de los recuentos validados."""

from datetime import datetime

import pytest

from comun.adaptadores import csv_adapter
from comun.modelo import EstadoMovimiento
from datos_ficticios.negativos import escenario, exportar_csv
from demos.demo_02_conciliacion_negativos import registro
from demos.demo_02_conciliacion_negativos.conciliacion import Accion, Veredicto, conciliar_hoja
from demos.demo_02_conciliacion_negativos.historial import OrigenPartida, RecuentoDeReferencia
from demos.demo_02_conciliacion_negativos.recuento import (
    LineaHojaRecuento,
    MotivoRecuento,
    ZONAS_POR_DEFECTO,
    hoja_de_recuento,
    lineas_sin_casar,
)
from tests.test_conciliacion_negativos import (
    ALMACEN,
    FECHA_RECUENTO,
    compra_y_ventas,
    datos,
    hoja,
    mov,
    recuento,
    COMPRA,
    TRASPASO_ENTRADA,
    VENTA,
)

MOMENTO = datetime(2026, 11, 4, 12)


def test_la_hoja_de_recuento_pide_la_hoja_y_las_otras_variantes_del_modelo_con_stock():
    erp = datos(
        *compra_y_ventas("CAS-M-NEG", 5, 8, "1"),
        mov("CAS-L-NEG", 100, COMPRA, 7, "ENT/2"),
        *compra_y_ventas("CAS-S-NEG", 5, 5, "3"),
        mov("JET-L-NEG", 100, COMPRA, 4, "ENT/4"),
    )

    lineas = hoja_de_recuento(hoja(erp, "CAS-M-NEG", desconocidos={"CAS-XXL-NEG": -1}), erp)

    assert [(l.codigo, l.motivo) for l in lineas] == [
        ("CAS-M-NEG", MotivoRecuento.EN_LA_HOJA),
        ("CAS-L-NEG", MotivoRecuento.MISMO_MODELO),
    ]
    assert all(l.zonas == ZONAS_POR_DEFECTO for l in lineas)


def test_la_hoja_de_recuento_es_ciega_y_no_ensena_el_stock_del_erp():
    assert not any("stock" in campo for campo in LineaHojaRecuento.model_fields)


def test_en_el_escenario_se_cuenta_exactamente_lo_que_pide_la_hoja_de_recuento(tmp_path):
    exportar_csv.exportar(tmp_path)
    erp = csv_adapter.leer_negativos(tmp_path)
    contados = {r.hoja: {l.codigo for l in r.lineas} for r in escenario.recuentos()}

    for hoja_escenario in escenario.hojas():
        pedidos = {l.codigo for l in hoja_de_recuento(hoja_escenario, erp)}
        assert pedidos == contados[hoja_escenario.nombre], hoja_escenario.nombre


# --- registro de recuentos validados


def _conciliado(contado: float):
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 8, "1"))
    hoja_cascos = hoja(erp, "CAS-M-NEG")
    contado_cascos = recuento(CAS_M_NEG={"almacén": contado})
    (resultado,) = conciliar_hoja(hoja_cascos, erp, contado_cascos)
    return erp, hoja_cascos, contado_cascos, resultado


def test_un_recuento_validado_guarda_lo_contado_la_accion_y_la_causa(tmp_path):
    _, hoja_cascos, contado_cascos, resultado = _conciliado(1)
    ruta = tmp_path / "recuentos.jsonl"

    validado = registro.validar(resultado, hoja_cascos, contado_cascos, Accion.INVESTIGAR, MOMENTO, causa="Robo", nota="Revisado con la oficina")
    registro.guardar(validado, ruta)

    (leido,) = registro.leer(ruta)
    assert leido == validado
    assert (leido.codigo, leido.cantidad, leido.fecha_recuento) == ("CAS-M-NEG", 1, FECHA_RECUENTO)
    assert leido.veredicto == Veredicto.SIN_EXPLICAR
    assert (leido.accion, leido.causa) == (Accion.INVESTIGAR, "Robo")


def test_guardar_anade_al_final_sin_reescribir(tmp_path):
    _, hoja_cascos, contado_cascos, resultado = _conciliado(1)
    ruta = tmp_path / "recuentos.jsonl"
    primero = registro.validar(resultado, hoja_cascos, contado_cascos, Accion.INVESTIGAR, MOMENTO)
    segundo = registro.validar(resultado, hoja_cascos, contado_cascos, Accion.INVESTIGAR, datetime(2026, 11, 5))

    registro.guardar(primero, ruta)
    registro.guardar(segundo, ruta)

    assert registro.leer(ruta) == (primero, segundo)


def test_no_se_valida_un_recuento_dudoso():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 8, "1"))
    hoja_cascos = hoja(erp, "CAS-M-NEG")
    contado = recuento(CAS_M_NEG={"almacén": 200})
    (resultado,) = conciliar_hoja(hoja_cascos, erp, contado)

    with pytest.raises(ValueError, match="repite"):
        registro.validar(resultado, hoja_cascos, contado, Accion.REPETIR_RECUENTO, MOMENTO)


def test_no_se_valida_sin_haber_contado():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 8, "1"))
    hoja_cascos = hoja(erp, "CAS-M-NEG")
    (previo,) = conciliar_hoja(hoja_cascos, erp)

    with pytest.raises(ValueError, match="contado"):
        registro.validar(previo, hoja_cascos, recuento(), Accion.INVESTIGAR, MOMENTO)


def test_una_linea_estropeada_del_registro_no_impide_leer_las_demas(tmp_path):
    _, hoja_cascos, contado_cascos, resultado = _conciliado(1)
    ruta = tmp_path / "recuentos.jsonl"
    registro.guardar(registro.validar(resultado, hoja_cascos, contado_cascos, Accion.INVESTIGAR, MOMENTO), ruta)
    with ruta.open("a", encoding="utf-8") as archivo:
        archivo.write('{"codigo": "cortado\n')

    validos, ilegibles = registro.leer_con_avisos(ruta)

    assert len(validos) == 1
    assert ilegibles == 1


def test_sin_registro_no_hay_recuentos(tmp_path):
    assert registro.leer_con_avisos(tmp_path / "no_existe.jsonl") == ((), 0)


def test_la_referencia_de_cada_articulo_es_su_ultimo_recuento_en_ese_almacen():
    def validado(codigo, dia, cantidad, almacen=ALMACEN):
        return registro.RecuentoValidado(
            momento=MOMENTO,
            hoja="Cascos",
            almacen=almacen,
            codigo=codigo,
            fecha_recuento=datetime(2026, 11, dia, 10),
            cantidad=cantidad,
            veredicto=Veredicto.SIN_EXPLICAR,
            accion=Accion.INVESTIGAR,
        )

    referencias = registro.referencias(
        (validado("CAS-M-NEG", 4, 1), validado("CAS-M-NEG", 9, 3), validado("CAS-L-NEG", 5, 2), validado("CAS-S-NEG", 6, 8, "Otro")),
        ALMACEN,
    )

    assert referencias == {
        "CAS-M-NEG": RecuentoDeReferencia(fecha=datetime(2026, 11, 9, 10), cantidad=3),
        "CAS-L-NEG": RecuentoDeReferencia(fecha=datetime(2026, 11, 5, 10), cantidad=2),
    }


def test_un_recuento_validado_es_el_punto_de_partida_de_la_siguiente_revision():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 8, "1"))
    referencia = {"CAS-M-NEG": RecuentoDeReferencia(fecha=datetime(2026, 9, 20), cantidad=0)}

    (resultado,) = conciliar_hoja(hoja(erp, "CAS-M-NEG"), erp, referencias=referencia)

    assert resultado.historial.punto_de_partida.origen == OrigenPartida.RECUENTO_VALIDADO
    assert resultado.historial.acumulado == 0
    assert any("no coincide" in aviso for aviso in resultado.avisos)


def test_lo_contado_que_no_es_de_la_hoja_ni_del_erp_se_ensena_aparte():
    erp = datos(*compra_y_ventas("CAS-M-NEG", 5, 8, "1"), mov("CAS-L-NEG", 100, COMPRA, 7, "ENT/2"))
    contado = recuento(CAS_M_NEG={"almacén": 0}, CAS_L_NEG={"almacén": 7}, CAS_MM_NEG={"almacén": 9})

    assert [linea.codigo for linea in lineas_sin_casar(hoja(erp, "CAS-M-NEG"), erp, contado)] == ["CAS-MM-NEG"]


def test_no_se_valida_con_el_recuento_de_otra_hoja_ni_un_codigo_que_no_es_de_la_hoja():
    _, hoja_cascos, contado_cascos, resultado = _conciliado(1)
    de_otra_hoja = contado_cascos.model_copy(update={"hoja": "Chaquetas"})

    with pytest.raises(ValueError, match="Chaquetas"):
        registro.validar(resultado, hoja_cascos, de_otra_hoja, Accion.INVESTIGAR, MOMENTO)
    with pytest.raises(ValueError, match="no está en la hoja"):
        registro.validar(resultado.model_copy(update={"codigo": "CAS-L-NEG"}), hoja_cascos, contado_cascos, Accion.INVESTIGAR, MOMENTO)


def test_no_se_valida_con_un_recuento_distinto_del_conciliado():
    _, hoja_cascos, _, resultado = _conciliado(1)

    with pytest.raises(ValueError, match="no es lo que se ha conciliado"):
        registro.validar(resultado, hoja_cascos, recuento(CAS_M_NEG={"almacén": 2}), Accion.INVESTIGAR, MOMENTO)


def _con_dos_explicaciones():
    erp = datos(
        *compra_y_ventas("CAS-M-NEG", 5, 9, "1"),
        mov("CAS-M-NEG", 250, COMPRA, 4, "ENT/9", pendiente=True, base="PC-125"),
        mov("CAS-M-NEG", 251, TRASPASO_ENTRADA, 4, "TRE/9", pendiente=True),
    )
    hoja_cascos = hoja(erp, "CAS-M-NEG")
    contado = recuento(CAS_M_NEG={"almacén": 0})
    (resultado,) = conciliar_hoja(hoja_cascos, erp, contado)
    return hoja_cascos, contado, resultado


def test_con_varias_explicaciones_hay_que_decir_cual_se_ha_confirmado():
    hoja_cascos, contado, resultado = _con_dos_explicaciones()

    with pytest.raises(ValueError, match="indica cuál"):
        registro.validar(resultado, hoja_cascos, contado, Accion.RECIBIR_TRASPASO, MOMENTO)
    validado = registro.validar(resultado, hoja_cascos, contado, Accion.RECIBIR_TRASPASO, MOMENTO, opcion=1)

    assert validado.documentos_regularizados == ("TRE/9",)
    assert validado.por_regularizar == 0


def test_lo_que_no_explica_ningun_documento_queda_por_regularizar_con_su_signo():
    _, hoja_cascos, contado_cascos, resultado = _conciliado(1)

    validado = registro.validar(resultado, hoja_cascos, contado_cascos, Accion.INVESTIGAR, MOMENTO)

    assert resultado.diferencia == 4
    assert validado.documentos_regularizados == ()
    assert validado.por_regularizar == 4


def test_la_correccion_del_erp_tras_validar_no_se_cuenta_dos_veces_en_la_siguiente_revision():
    """Se cuentan 0 con el ERP en −7 y PC-118 explica las 7; luego se da entrada a PC-118 y se vende 1."""
    pendiente = mov("CAS-M-NEG", 230, COMPRA, 7, "ENT/9", pendiente=True, base="PC-118")
    antes = datos(*compra_y_ventas("CAS-M-NEG", 5, 12, "1"), pendiente)
    hoja_cascos = hoja(antes, "CAS-M-NEG")
    contado = recuento(CAS_M_NEG={"almacén": 0})
    (resultado,) = conciliar_hoja(hoja_cascos, antes, contado)
    referencias = registro.referencias(
        (registro.validar(resultado, hoja_cascos, contado, Accion.DAR_ENTRADA, MOMENTO),), ALMACEN
    )

    entrada_tardia = pendiente.model_copy(update={"estado": EstadoMovimiento.HECHO, "fecha": datetime(2026, 11, 5, 9)})
    venta = mov("CAS-M-NEG", 250, VENTA, 1, "WEB/9").model_copy(update={"fecha": datetime(2026, 11, 6, 9)})
    despues = datos(*compra_y_ventas("CAS-M-NEG", 5, 12, "1"), entrada_tardia, venta)
    (siguiente,) = conciliar_hoja(hoja(despues, "CAS-M-NEG"), despues, referencias=referencias)

    assert [m.documento for m in siguiente.historial.regularizaciones] == ["ENT/9"]
    assert siguiente.historial.acumulado == -1
    assert siguiente.stock_erp == -1
    assert not any("no coincide" in aviso for aviso in siguiente.avisos)


def test_guardar_tras_una_linea_cortada_no_pierde_el_registro_nuevo(tmp_path):
    _, hoja_cascos, contado_cascos, resultado = _conciliado(1)
    ruta = tmp_path / "recuentos.jsonl"
    ruta.write_text('{"codigo": "cortado"', encoding="utf-8")

    registro.guardar(registro.validar(resultado, hoja_cascos, contado_cascos, Accion.INVESTIGAR, MOMENTO), ruta)

    validos, ilegibles = registro.leer_con_avisos(ruta)
    assert (len(validos), ilegibles) == (1, 1)


def test_un_byte_estropeado_solo_deja_ilegible_su_linea(tmp_path):
    _, hoja_cascos, contado_cascos, resultado = _conciliado(1)
    ruta = tmp_path / "recuentos.jsonl"
    registro.guardar(registro.validar(resultado, hoja_cascos, contado_cascos, Accion.INVESTIGAR, MOMENTO), ruta)
    with ruta.open("ab") as archivo:
        archivo.write(b'{"codigo": "\xff\xfe"}\n')

    validos, ilegibles = registro.leer_con_avisos(ruta)
    assert (len(validos), ilegibles) == (1, 1)


def test_la_causa_raiz_confirmada_se_guarda_con_el_recuento(tmp_path):
    from demos.demo_02_conciliacion_negativos.causas import CausaRaiz

    _, hoja_cascos, contado_cascos, resultado = _conciliado(1)
    ruta = tmp_path / "recuentos.jsonl"

    registro.guardar(
        registro.validar(resultado, hoja_cascos, contado_cascos, Accion.INVESTIGAR, MOMENTO, causa="Robo en tienda", causa_raiz=CausaRaiz.MERMA),
        ruta,
    )

    (leido,) = registro.leer(ruta)
    assert (leido.causa, leido.causa_raiz) == ("Robo en tienda", CausaRaiz.MERMA)


def test_un_recuento_de_la_misma_revision_no_es_punto_de_partida_de_esa_revision():
    """Solo cuenta lo validado antes de exportar la hoja: lo de esta revisión vale para la siguiente."""
    def validado(dia):
        return registro.RecuentoValidado(
            momento=MOMENTO, hoja="Cascos", almacen=ALMACEN, codigo="CAS-M-NEG",
            fecha_recuento=datetime(2026, 11, dia, 10), cantidad=dia, veredicto=Veredicto.SIN_EXPLICAR, accion=Accion.INVESTIGAR,
        )

    referencias = registro.referencias((validado(1), validado(4)), ALMACEN, antes_de=datetime(2026, 11, 2, 9))

    assert referencias["CAS-M-NEG"].cantidad == 1
    # Un recuento a la misma hora que la exportación no es anterior: tampoco cuenta
    assert registro.referencias((validado(1),), ALMACEN, antes_de=datetime(2026, 11, 1, 10)) == {}
