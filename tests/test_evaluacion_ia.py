"""Capa: evaluación. La evaluación con IA, probada con un LLM simulado que devuelve la respuesta correcta.

Si la IA acertara en todo, los resultados tendrían que ser perfectos: así se comprueba la evaluación misma.
"""

import pytest

from comun.llm import RespuestaLLM, Uso
from demos.demo_01_verificacion_entradas import evaluacion, evaluacion_ia

DATOS = evaluacion.cargar_datos()
CASOS = [c for c in evaluacion.cargar_casos() if c.albaran]


class LLMQueAcierta:
    """Devuelve el albarán del caso y, al emparejar, la variante que corresponde al caso 8."""

    def __init__(self, caso):
        self.caso = caso

    def completar_json(self, sistema, usuario, nombre_esquema, esquema):
        if nombre_esquema == "albaran":
            datos = self.caso.albaran.model_dump(exclude={"proveedor"})
            datos["lineas"] = [{**l, "campos_dudosos": list(l["campos_dudosos"])} for l in datos["lineas"]]
            datos["campos_dudosos"] = list(datos["campos_dudosos"])
        elif nombre_esquema == "emparejamiento":
            datos = {"propuestas": [{"posicion": 1, "ref_interna": "IMP-L-NEG", "confianza": 0.95}]}
        else:
            datos = {"textos": [{"numero": n, "explicacion": "No cuadra.", "pregunta_proveedor": ""} for n in range(1, 5)]}
        return RespuestaLLM(datos=datos, uso=Uso(1000, 400, 0.8, 0.0004), modelo="simulado")


@pytest.mark.parametrize("formato", evaluacion_ia.FORMATOS)
@pytest.mark.parametrize("caso", CASOS, ids=lambda c: f"caso_{c.caso:02d}")
def test_una_ia_perfecta_da_resultados_perfectos(caso, formato):
    resultado = evaluacion_ia.evaluar_caso(caso, formato, DATOS, LLMQueAcierta(caso), evaluacion.CARPETA_CASOS)
    assert resultado.campos_fallados == ()
    assert resultado.inventados == 0
    assert resultado.cadena.perdidas == () and resultado.cadena.falsos_avisos == ()
    assert resultado.textos_sin_redactar == 0
    assert resultado.coste_usd > 0


def test_compara_campo_a_campo_y_cuenta_lo_inventado():
    caso = next(c for c in CASOS if c.caso == 10)
    extraido = caso.albaran.model_copy(
        update={"lineas": (caso.albaran.lineas[0].model_copy(update={"cantidad": 10.0, "campos_dudosos": ()}), caso.albaran.lineas[1])}
    )
    aciertos, total, fallados, inventados = evaluacion_ia.comparar_campos(caso.albaran, extraido)
    assert fallados == ("linea 1: cantidad",)
    assert inventados == 1
    assert aciertos == total - 1
