"""Capa: evaluación. La IA de la demo 02, probada con un LLM simulado: aquí se prueban las reglas que la rodean."""

import pytest

from comun.llm import RespuestaLLM, Uso
from demos.demo_02_conciliacion_negativos import evaluacion, evaluacion_ia, ia
from demos.demo_02_conciliacion_negativos.causas import CausaRaiz
from demos.demo_02_conciliacion_negativos.ia import Confianza


class LLMFalso:
    def __init__(self, *respuestas: dict) -> None:
        self.respuestas = list(respuestas)
        self.peticiones: list[tuple[str, str]] = []

    def completar_json(self, sistema, usuario, nombre_esquema, esquema):
        self.peticiones.append((sistema, usuario))
        return RespuestaLLM(datos=self.respuestas.pop(0), uso=Uso(100, 50, 0.5, 0.001), modelo="falso")


@pytest.fixture(scope="module")
def finales():
    _, _, resultados = evaluacion.conciliar_escenario()
    return {r.codigo: r for r in resultados}


def hipotesis(causa="traspaso_sin_registrar", confianza="media", evidencias=(), explicacion=""):
    return {"causa": causa, "confianza": confianza, "evidencias": list(evidencias), "explicacion": explicacion}


# --- ficha


def test_la_ficha_lleva_lo_contado_el_historial_y_lo_que_ya_explican_las_reglas(finales):
    ficha = ia.ficha(finales["CHP-L-NEG"])

    for dato in ("CHP-L-NEG", "devoluciones: 1", "Sin explicar: 2", "Entradas", "Salidas", "devolución sin registrar"):
        assert dato in ficha.texto
    assert "devoluciones" in ficha.evidencias
    assert any(evidencia.startswith("ENT/") for evidencia in ficha.evidencias)


def test_la_ficha_admite_como_evidencia_los_codigos_que_citan_las_reglas(finales):
    assert "CJT-L-NEG" in ia.ficha(finales["CJT-M-NEG"]).evidencias


def test_solo_piden_hipotesis_las_lineas_con_unidades_sin_explicar(finales):
    con_hipotesis = {codigo for codigo, r in finales.items() if ia.necesita_hipotesis(r)}

    assert con_hipotesis == {"CIN-L-NEG", "CHP-L-NEG", "CHT-L-NEG", "CHP-M-GRI", "PTT-M-NEG"}


# --- hipótesis


def test_las_hipotesis_validas_se_devuelven_en_orden_con_su_coste(finales):
    llm = LLMFalso(
        {
            "hipotesis": [
                hipotesis("traspaso_sin_registrar", "media", ["tienda"], "Hay 2 en la tienda sin entrada registrada."),
                hipotesis("entrada_sin_registrar", "baja"),
            ]
        }
    )

    resultado, uso = ia.proponer_hipotesis(finales["CHT-L-NEG"], llm)

    assert [(h.causa, h.confianza) for h in resultado.hipotesis] == [
        (CausaRaiz.TRASPASO_SIN_REGISTRAR, Confianza.MEDIA),
        (CausaRaiz.ENTRADA_SIN_REGISTRAR, Confianza.BAJA),
    ]
    assert resultado.hipotesis[0].evidencias == ("tienda",)
    assert uso.coste_usd == 0.001
    assert "CHT-L-NEG" in llm.peticiones[0][1]


def test_una_hipotesis_que_cita_un_documento_que_no_esta_en_la_ficha_se_descarta(finales):
    llm = LLMFalso({"hipotesis": [hipotesis(evidencias=["TRE/99999"]), hipotesis("merma", "baja")]})

    resultado, _ = ia.proponer_hipotesis(finales["CHT-L-NEG"], llm)

    assert [h.causa for h in resultado.hipotesis] == [CausaRaiz.MERMA]
    assert resultado.descartadas == 1


def test_una_causa_fuera_del_catalogo_se_descarta(finales):
    llm = LLMFalso({"hipotesis": [hipotesis("fantasmas", "alta")]})

    resultado, _ = ia.proponer_hipotesis(finales["CHT-L-NEG"], llm)

    assert resultado.hipotesis == ()
    assert resultado.descartadas == 1


def test_una_frase_con_cifras_que_no_estan_en_la_ficha_se_borra_pero_la_hipotesis_queda(finales):
    llm = LLMFalso({"hipotesis": [hipotesis(explicacion="Llegaron 977 unidades de la franquicia.")]})

    resultado, _ = ia.proponer_hipotesis(finales["CHT-L-NEG"], llm)

    assert resultado.hipotesis[0].explicacion == ""
    assert resultado.textos_descartados == 1


def test_sin_evidencias_la_confianza_no_puede_ser_alta(finales):
    llm = LLMFalso({"hipotesis": [hipotesis("merma", "alta")]})

    resultado, _ = ia.proponer_hipotesis(finales["PTT-M-NEG"], llm)

    assert resultado.hipotesis[0].confianza == Confianza.MEDIA


def test_no_se_repite_una_causa_ni_se_pasa_de_tres_hipotesis(finales):
    llm = LLMFalso(
        {
            "hipotesis": [
                hipotesis("merma", "baja"),
                hipotesis("merma", "baja"),
                hipotesis("error_de_recuento", "baja"),
                hipotesis("otra", "baja"),
                hipotesis("venta_sin_salida", "baja"),
            ]
        }
    )

    resultado, _ = ia.proponer_hipotesis(finales["PTT-M-NEG"], llm)

    assert [h.causa for h in resultado.hipotesis] == [CausaRaiz.MERMA, CausaRaiz.ERROR_DE_RECUENTO, CausaRaiz.OTRA]


def test_lo_que_ya_esta_explicado_no_se_le_pasa_a_la_ia(finales):
    llm = LLMFalso()

    resultado, uso = ia.proponer_hipotesis(finales["CIN-M-NEG"], llm)

    assert resultado.hipotesis == ()
    assert uso is None
    assert llm.peticiones == []


# --- nota libre


@pytest.mark.parametrize(
    ("respuesta", "causa", "dudosa"),
    [("devolucion_sin_registrar", CausaRaiz.DEVOLUCION_SIN_REGISTRAR, False), ("no_se_sabe", None, True)],
)
def test_la_nota_se_clasifica_en_una_causa_o_queda_dudosa(respuesta, causa, dudosa):
    llm = LLMFalso({"causa": respuesta})

    clasificacion, uso = ia.clasificar_nota("Un cliente devolvió dos y se revendieron", llm)

    assert (clasificacion.causa, clasificacion.dudosa) == (causa, dudosa)
    assert uso.coste_usd == 0.001


def test_una_causa_fuera_del_catalogo_en_la_nota_queda_dudosa():
    clasificacion, _ = ia.clasificar_nota("Algo raro", LLMFalso({"causa": "fantasmas"}))

    assert (clasificacion.causa, clasificacion.dudosa) == (None, True)


def test_una_nota_vacia_no_se_le_pasa_a_la_ia():
    llm = LLMFalso()

    clasificacion, uso = ia.clasificar_nota("   ", llm)

    assert (clasificacion.causa, clasificacion.dudosa, uso) == (None, True, None)
    assert llm.peticiones == []


# --- controles endurecidos tras la revisión de código


def test_una_frase_que_nombra_un_documento_que_no_esta_en_la_ficha_se_borra(finales):
    for frase in ("El documento WEB/4 no salió.", "Lo trajo PC-ABC en ENT/ZZ."):
        resultado, _ = ia.proponer_hipotesis(finales["CHT-L-NEG"], LLMFalso({"hipotesis": [hipotesis(explicacion=frase)]}))

        assert resultado.hipotesis[0].explicacion == "", frase


def test_una_cifra_sacada_de_una_fecha_o_de_un_documento_no_vale_como_cantidad(finales):
    ficha = ia.ficha(finales["CHT-L-NEG"])
    assert "04/03/2026" in ficha.texto

    for frase in ("Faltan 2026 unidades.", "Llegaron 103 unidades."):
        resultado, _ = ia.proponer_hipotesis(finales["CHT-L-NEG"], LLMFalso({"hipotesis": [hipotesis(explicacion=frase)]}))

        assert resultado.hipotesis[0].explicacion == "", frase


def test_una_frase_con_cantidades_fechas_y_documentos_de_la_ficha_se_conserva(finales):
    frase = "Hay 2 en la tienda y faltan 6; la última entrada fue ENT/00010 el 17/06/2026."

    resultado, _ = ia.proponer_hipotesis(finales["CHT-L-NEG"], LLMFalso({"hipotesis": [hipotesis(evidencias=["tienda"], explicacion=frase)]}))

    assert resultado.hipotesis[0].explicacion == frase


def test_la_confianza_alta_con_evidencias_debiles_se_rebaja_y_se_cuenta(finales):
    llm = LLMFalso({"hipotesis": [hipotesis("merma", "alta", ["CHT-L-NEG", "almacén"])]})

    resultado, _ = ia.proponer_hipotesis(finales["CHT-L-NEG"], llm)

    assert resultado.hipotesis[0].confianza == Confianza.MEDIA
    assert resultado.altas_rebajadas == 1


def test_la_confianza_alta_con_un_documento_o_una_zona_con_material_se_mantiene(finales):
    for evidencias in (["TPV/00033"], ["tienda"]):
        llm = LLMFalso({"hipotesis": [hipotesis("traspaso_sin_registrar", "alta", evidencias)]})

        resultado, _ = ia.proponer_hipotesis(finales["CHT-L-NEG"], llm)

        assert resultado.hipotesis[0].confianza == Confianza.ALTA, evidencias


def test_la_evidencia_se_guarda_como_esta_en_la_ficha(finales):
    resultado, _ = ia.proponer_hipotesis(finales["CHT-L-NEG"], LLMFalso({"hipotesis": [hipotesis(evidencias=["tpv/00033", " Tienda "])]}))

    assert resultado.hipotesis[0].evidencias == ("TPV/00033", "tienda")


@pytest.mark.parametrize(
    "datos",
    [
        {"hipotesis": ["x"]},
        {"hipotesis": [{"causa": "merma", "confianza": "baja", "evidencias": 5, "explicacion": ""}]},
        {"hipotesis": [{"causa": ["x"]}]},
        {"otra": 1},
        ["x"],
    ],
)
def test_una_respuesta_mal_formada_se_descarta_sin_romper(finales, datos):
    resultado, _ = ia.proponer_hipotesis(finales["CHT-L-NEG"], LLMFalso(datos))

    assert resultado.hipotesis == ()
    assert resultado.descartadas >= 1


def test_la_ficha_termina_con_la_lista_de_lo_que_se_puede_citar(finales):
    ficha = ia.ficha(finales["CHT-L-NEG"])
    ultima = ficha.texto.splitlines()[-1]

    assert ultima.startswith("Puedes citar: ")
    assert set(ultima.removeprefix("Puedes citar: ").split(", ")) == set(ficha.evidencias)


def test_una_talla_numerica_o_una_fecha_sin_ano_de_la_ficha_no_borran_la_frase():
    caso = {c["id"]: c for c in evaluacion_ia.leer_json("hipotesis_ajuste")}["A2"]
    conciliacion = evaluacion_ia.construir_mini_escenario(caso)
    frase = "Las tallas 41 y 43 del mismo modelo descuadran desde el 10/05; faltan 3."

    resultado, _ = ia.proponer_hipotesis(conciliacion, LLMFalso({"hipotesis": [hipotesis("variante_cruzada", "media", ["BOT-41-NEG"], frase)]}))

    assert resultado.hipotesis[0].explicacion == frase
    assert resultado.frases_descartadas == ()


def test_las_frases_borradas_se_guardan_para_revisarlas(finales):
    resultado, _ = ia.proponer_hipotesis(finales["CHT-L-NEG"], LLMFalso({"hipotesis": [hipotesis(explicacion="Llegaron 977.")]}))

    assert resultado.frases_descartadas == ("Llegaron 977.",)


def test_una_fecha_sin_ano_que_no_esta_en_la_ficha_borra_la_frase():
    caso = {c["id"]: c for c in evaluacion_ia.leer_json("hipotesis_ajuste")}["A2"]
    conciliacion = evaluacion_ia.construir_mini_escenario(caso)

    resultado, _ = ia.proponer_hipotesis(conciliacion, LLMFalso({"hipotesis": [hipotesis("variante_cruzada", "media", [], "Descuadra desde el 31/05.")]}))

    assert resultado.hipotesis[0].explicacion == ""
