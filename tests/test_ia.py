"""Capa: evaluación. Extracción con IA probada con un LLM simulado: aquí se prueban las reglas que la rodean."""

from comun.llm import RespuestaLLM, Uso
from comun.modelo import Articulo
from demos.demo_01_verificacion_entradas import ia

TEXTO = """Albarán ALB-ALFA-0001 · pedido PC-DEMO-001
- 10 uds. Tejano, talla 40, NEGRO (ref. ALFA-0003, EAN 2000000000039)
- 1? uds. Tejano, talla 42, NEGRO (ref. ALFA-0005, EAN 2000000000053)
"""


class LLMFalso:
    def __init__(self, *respuestas: dict) -> None:
        self.respuestas = list(respuestas)
        self.peticiones: list[tuple[str, str]] = []

    def completar_json(self, sistema, usuario, nombre_esquema, esquema):
        self.peticiones.append((sistema, usuario))
        return RespuestaLLM(datos=self.respuestas.pop(0), uso=Uso(100, 50, 0.5, 0.001), modelo="falso")


def _linea(**cambios):
    base = {
        "ref_proveedor": "ALFA-0003",
        "ean": "2000000000039",
        "descripcion": "Tejano",
        "talla": "40",
        "color": "NEGRO",
        "cantidad": 10,
        "campos_dudosos": [],
    }
    return {**base, **cambios}


def _extraccion(*lineas, numero="ALB-ALFA-0001", pedido="PC-DEMO-001"):
    return {"numero": numero, "pedido_base": pedido, "lineas": list(lineas), "campos_dudosos": []}


def test_extrae_y_conserva_lo_que_aparece_en_el_texto():
    albaran, uso = ia.extraer_albaran(TEXTO, LLMFalso(_extraccion(_linea())))
    (linea,) = albaran.lineas
    assert (albaran.numero, albaran.pedido_base) == ("ALB-ALFA-0001", "PC-DEMO-001")
    assert (linea.ref_proveedor, linea.ean, linea.cantidad, linea.campos_dudosos) == ("ALFA-0003", "2000000000039", 10, ())
    assert uso.coste_usd == 0.001


def test_una_referencia_que_no_esta_en_el_texto_se_anula_y_se_marca_dudosa():
    albaran, _ = ia.extraer_albaran(TEXTO, LLMFalso(_extraccion(_linea(ref_proveedor="ALFA-9999"))))
    (linea,) = albaran.lineas
    assert linea.ref_proveedor is None
    assert "ref_proveedor" in linea.campos_dudosos


def test_una_cantidad_inventada_se_anula_y_se_marca_dudosa():
    albaran, _ = ia.extraer_albaran(TEXTO, LLMFalso(_extraccion(_linea(ref_proveedor="ALFA-0005", ean="2000000000053", talla="42", cantidad=10))))
    # «10» aparece en el texto, pero no en esa línea: lo que sí vale es que «1?» no se convierta en 1
    albaran_uno, _ = ia.extraer_albaran(TEXTO, LLMFalso(_extraccion(_linea(cantidad=1))))
    assert albaran.lineas[0].cantidad == 10
    assert albaran_uno.lineas[0].cantidad is None
    assert "cantidad" in albaran_uno.lineas[0].campos_dudosos


def test_un_ean_con_digito_de_control_erroneo_se_anula():
    texto = TEXTO + "EAN 2000000000030\n"
    albaran, _ = ia.extraer_albaran(texto, LLMFalso(_extraccion(_linea(ean="2000000000030"))))
    assert albaran.lineas[0].ean is None
    assert "ean" in albaran.lineas[0].campos_dudosos


def test_un_numero_de_pedido_que_no_esta_en_el_texto_se_anula():
    albaran, _ = ia.extraer_albaran(TEXTO, LLMFalso(_extraccion(_linea(), pedido="PC-DEMO-777")))
    assert albaran.pedido_base is None
    assert "pedido_base" in albaran.campos_dudosos


def test_lo_que_la_ia_marca_dudoso_se_respeta():
    albaran, _ = ia.extraer_albaran(TEXTO, LLMFalso(_extraccion(_linea(cantidad=None, campos_dudosos=["cantidad"]))))
    assert albaran.lineas[0].cantidad is None
    assert albaran.lineas[0].campos_dudosos == ("cantidad",)


ARTICULOS = (
    Articulo(ref_interna="IMP-L-NEG", ref_proveedor="ALFA-0008", descripcion="Impermeable Demo Lluvia", talla="L", color="Negro", proveedor="ALFA", modelo="IMP"),
    Articulo(ref_interna="IMP-M-NEG", ref_proveedor="ALFA-0007", descripcion="Impermeable Demo Lluvia", talla="M", color="Negro", proveedor="ALFA", modelo="IMP"),
)


def test_el_emparejamiento_solo_acepta_referencias_del_catalogo_y_con_confianza_suficiente():
    propuestas = [
        {"posicion": 1, "ref_interna": "IMP-L-NEG", "confianza": 0.9},
        {"posicion": 2, "ref_interna": "INVENTADA", "confianza": 0.99},
        {"posicion": 3, "ref_interna": "IMP-M-NEG", "confianza": 0.5},
    ]
    emparejados, _ = ia.emparejar_lineas(
        [(1, "Chubasquero negro L"), (2, "otro"), (3, "dudoso")], ARTICULOS, LLMFalso({"propuestas": propuestas})
    )
    assert emparejados == {1: ia.Emparejamiento(ref_interna="IMP-L-NEG", confianza=0.9)}


def _discrepancias():
    from comun.modelo import Comparacion, Discrepancia, Gravedad, OrigenPosible

    return (
        Discrepancia(
            comparacion=Comparacion.PEDIDO_ALBARAN,
            tipo="color_distinto",
            linea="TEJ-38-NEG",
            esperado="TEJ-38-NEG × 12",
            recibido="TEJ-38-AZU × 12",
            gravedad=Gravedad.GRAVE,
            origen_posible=(OrigenPosible.MATERIAL, OrigenPosible.DOCUMENTO),
        ),
        Discrepancia(
            comparacion=Comparacion.PEDIDO_ENTRADA,
            tipo="cantidad_menor",
            linea="CAS-M-NEG",
            gravedad=Gravedad.INFORMATIVA,
            origen_posible=(OrigenPosible.MATERIAL,),
        ),
    )


def test_redacta_solo_lo_que_no_es_informativo_y_sin_tocar_los_datos():
    llm = LLMFalso({"textos": [{"numero": 1, "explicacion": "Llega azul y se pidió negro.", "pregunta_proveedor": "¿Nos confirmáis el color?"}]})
    redactadas, uso = ia.redactar(_discrepancias(), llm)
    color, parcial = redactadas
    assert color.explicacion == (
        "Llega azul y se pidió negro. Posibles orígenes: el proveedor envió otro material; "
        "el pedido o el albarán están mal hechos. Lo decide quien revise."
    )
    assert color.pregunta_proveedor == "¿Nos confirmáis el color?"
    assert color.model_dump(exclude={"explicacion", "pregunta_proveedor"}) == _discrepancias()[0].model_dump(
        exclude={"explicacion", "pregunta_proveedor"}
    )
    assert parcial == _discrepancias()[1]
    assert "CAS-M-NEG" not in llm.peticiones[0][1]
    assert uso is not None


def test_dice_de_que_documento_sale_cada_dato_y_traduce_las_referencias():
    tejanos = (
        Articulo(ref_interna="TEJ-38-NEG", descripcion="Tejano moto Demo Ruta", talla="38", color="Negro", modelo="TEJ"),
        Articulo(ref_interna="TEJ-38-AZU", descripcion="Tejano moto Demo Ruta", talla="38", color="Azul", modelo="TEJ"),
    )
    llm = LLMFalso({"textos": []})
    ia.redactar(_discrepancias(), llm, tejanos)
    peticion = llm.peticiones[0][1]
    assert "según el pedido: Tejano moto Demo Ruta, talla 38, negro (TEJ-38-NEG) × 12" in peticion
    assert "según el albarán: Tejano moto Demo Ruta, talla 38, azul (TEJ-38-AZU) × 12" in peticion
    assert "se puede preguntar al proveedor: sí" in peticion


def test_el_emparejamiento_por_ia_se_explica_sin_ia_y_sin_pregunta():
    from comun.modelo import Comparacion, Discrepancia, Gravedad, OrigenPosible

    emparejada = Discrepancia(
        comparacion=Comparacion.PEDIDO_ALBARAN,
        tipo="emparejado_por_ia",
        linea="albaran:1",
        recibido="IMP-L-NEG (confianza 95 %)",
        gravedad=Gravedad.AVISO,
        origen_posible=(OrigenPosible.DOCUMENTO,),
    )
    llm = LLMFalso()
    (redactada,), uso = ia.redactar((emparejada,), llm, ARTICULOS)
    assert llm.peticiones == [] and uso is None
    assert redactada.explicacion == (
        "La IA ha emparejado la línea 1 del albarán con Impermeable Demo Lluvia, talla L, negro (IMP-L-NEG) "
        "(confianza 95 %). Confírmalo antes de dar entrada."
    )
    assert redactada.pregunta_proveedor == ""


def test_un_dato_que_falta_no_se_le_pasa_a_la_ia():
    llm = LLMFalso({"textos": []}, {"textos": []})
    ia.redactar(_discrepancias()[:1], llm)
    sin_esperado = _discrepancias()[0].model_copy(update={"esperado": None})
    ia.redactar((sin_esperado,), llm)
    assert "según el pedido" in llm.peticiones[0][1]
    assert "según el pedido" not in llm.peticiones[1][1]


def test_un_texto_con_cifras_que_no_estan_en_los_datos_se_descarta():
    llm = LLMFalso({"textos": [{"numero": 1, "explicacion": "Faltan 7 unidades.", "pregunta_proveedor": ""}]})
    redactadas, _ = ia.redactar(_discrepancias(), llm)
    assert redactadas == _discrepancias()


def test_un_texto_para_una_discrepancia_que_no_existe_se_ignora():
    llm = LLMFalso({"textos": [{"numero": 7, "explicacion": "x", "pregunta_proveedor": "y"}]})
    redactadas, _ = ia.redactar(_discrepancias(), llm)
    assert redactadas == _discrepancias()


def test_sin_nada_que_redactar_no_se_llama_a_la_ia():
    llm = LLMFalso()
    assert ia.redactar(_discrepancias()[1:], llm) == (_discrepancias()[1:], None)
    assert llm.peticiones == []


def test_sin_lineas_que_emparejar_no_se_llama_a_la_ia():
    llm = LLMFalso()
    assert ia.emparejar_lineas([], ARTICULOS, llm) == ({}, None)
    assert llm.peticiones == []


def test_si_solo_difiere_nuestra_entrada_no_se_pregunta_al_proveedor_y_se_propone_revisar_el_material():
    from comun.modelo import Comparacion, Discrepancia, Gravedad, OrigenPosible

    tecleo = Discrepancia(
        comparacion=Comparacion.ALBARAN_ENTRADA,
        tipo="cantidad_mayor",
        linea="BOT-42-NEG",
        esperado="BOT-42-NEG × 10",
        recibido="BOT-42-NEG × 100",
        gravedad=Gravedad.GRAVE,
        origen_posible=(OrigenPosible.REGISTRO, OrigenPosible.MATERIAL),
    )
    llm = LLMFalso({"textos": [{"numero": 1, "explicacion": "El albarán dice 10 y la entrada 100.", "pregunta_proveedor": "¿Cuántas mandaron?"}]})
    (redactada,), _ = ia.redactar((tecleo,), llm)
    assert redactada.pregunta_proveedor == ""
    assert "se puede preguntar al proveedor: no" in llm.peticiones[0][1]
    assert redactada.explicacion.endswith("si el material no coincide con el albarán, consulta al proveedor.")


def test_texto_de_un_archivo_subido():
    import pytest

    assert ia.texto_de_archivo("ALBARAN.TXT", "Albarán con tildes".encode("utf-8")) == "Albarán con tildes"
    assert ia.texto_de_archivo("albaran.txt", "Albarán".encode("latin-1")) == "Albarán"
    for nombre, contenido, motivo in (
        ("albaran.txt", b"   ", "no tiene texto"),
        ("albaran.txt", b"x" * (ia.MAXIMO_CARACTERES_ALBARAN + 1), "más de"),
        ("albaran.pdf", b"esto no es un pdf", "No se puede leer el PDF"),
        ("albaran.docx", b"algo", "Solo se admiten"),
    ):
        with pytest.raises(ValueError, match=motivo):
            ia.texto_de_archivo(nombre, contenido)
