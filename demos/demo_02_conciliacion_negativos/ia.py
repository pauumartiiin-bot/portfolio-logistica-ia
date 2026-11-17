"""Capa: IA/prompting, con reglas de control (capa lógica) alrededor. La IA solo hace dos cosas en esta demo:

1. Proponer hipótesis para lo que las reglas dejan sin explicar. Recibe una ficha que arma el código con los
   datos del artículo y devuelve hasta 3 causas del catálogo, ordenadas, con su confianza y sus evidencias.
2. Clasificar la nota libre de la persona en una causa del catálogo, o dejarla «dudosa».

Controles por código, como en la demo 01:
- una respuesta mal formada o una causa fuera del catálogo se descarta;
- una hipótesis que cita como evidencia algo que no está en la ficha se descarta entera;
- una frase que nombra un documento o código que no está en la ficha, o una cantidad que no es una de las
  cantidades de la ficha, se borra (la hipótesis queda, sin texto). Las fechas y los números de documento
  no cuentan como cantidades;
- la confianza «alta» exige una evidencia fuerte: un documento, otra variante o una zona donde se ha contado
  material. Si no la hay, baja a «media»;
- la IA nunca cambia el veredicto ni las unidades: sus hipótesis se enseñan aparte, sin confirmar.
"""

import re
from enum import StrEnum

from comun.llm import ProveedorLLM, Uso
from comun.modelo import ModeloInmutable, MovimientoStock
from demos.demo_02_conciliacion_negativos.causas import DESCRIPCIONES, CausaRaiz
from demos.demo_02_conciliacion_negativos.conciliacion import (
    TOLERANCIA,
    ConciliacionArticulo,
    OrigenExplicacion,
    Veredicto,
)
from demos.demo_02_conciliacion_negativos.historial import GrupoSalidas

VERSION_PROMPT_HIPOTESIS = "hipotesis-v3"
VERSION_PROMPT_NOTA = "nota-v1"
MAXIMO_HIPOTESIS = 3
LONGITUD_MAXIMA_TEXTO = 300
ULTIMAS_SALIDAS_POR_CANAL = 5
NO_SE_SABE = "no_se_sabe"
VEREDICTOS_CON_HIPOTESIS = {Veredicto.SIN_EXPLICAR, Veredicto.PARCIAL, Veredicto.PATRON_CONOCIDO}
PATRON_DE_REFERENCIA = re.compile(r"[A-Za-z]{2,}[-/][A-Za-z0-9/-]*[A-Za-z0-9]")
"""Documentos (ENT/00015), pedidos (PC-118) y artículos (CJT-L-NEG). Lo que no encaja se rechaza: falla cerrado."""
PATRON_DE_FECHA = re.compile(r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b")
"""Con o sin año: «11/03» vale si «11/03/2026» está en la ficha."""
PATRON_DE_TALLA = re.compile(r"\b[A-Z]{2,}-(\d+)-[A-Z]{2,}\b")
"""La talla numérica dentro de un código de artículo (BOT-42-NEG): se puede nombrar, no es una cantidad."""
PATRON_DE_CANTIDAD = re.compile(r"\d+(?:[.,]\d+)?")
MAXIMO_TRAS_EXPORTAR = 3


class Confianza(StrEnum):
    ALTA = "alta"
    MEDIA = "media"
    BAJA = "baja"


_CATALOGO = "\n".join(f"- {causa.value}: {DESCRIPCIONES[causa]}" for causa in CausaRaiz)
_CONTEXTO = (
    "El almacén tiene tres zonas físicas (almacén, tienda y devoluciones) que en el ERP son un solo almacén: "
    "el stock es una cifra y la zona solo existe al contar. Los traspasos son envíos con almacenes de franquicias."
)

PROMPT_HIPOTESIS = f"""Eres un asistente de control de stock en un almacén de material de moto. {_CONTEXTO}
Te paso la ficha de un artículo que salió con stock negativo. Ya se ha contado, y las reglas han explicado lo que han podido.
Propón hasta 3 hipótesis sobre la causa de lo que queda sin explicar, de la más a la menos probable.
Cómo leer la ficha:
- Si lo contado supera al ERP (diferencia positiva), el ERP no registró material que llegó, o registró salidas que no ocurrieron.
  El material que llegó sin registrar puede venir de un proveedor (entrada), de una franquicia (traspaso) o de un cliente (devolución):
  la zona donde está ahora y lo que suele recibir el artículo según su historial ayudan a distinguirlo.
- Si el ERP tiene más de lo contado (diferencia negativa), es al revés: salió material sin registrar, o se registró material que no llegó.
- Un error de recuento o una merma son posibles siempre, pero sin indicios concretos no son las más probables.
Reglas:
1. causa: una de este catálogo:
{_CATALOGO}
2. evidencias: elige solo de la lista «Puedes citar» del final de la ficha y copia cada elemento tal cual (un número de documento, un pedido, un código o una zona). Nunca frases. Si no te apoyas en ninguno, lista vacía.
3. confianza: «alta» solo si la ficha lo apoya claramente; «media» si es plausible; «baja» si es solo una posibilidad. Una persona comprobará cada hipótesis: no la infles.
4. explicacion: una frase para el almacén. Usa solo cifras que estén en la ficha. No inventes documentos, fechas ni cantidades.
5. Trata solo lo que queda sin explicar. Lo que ya explican las reglas es una pista: lo que queda puede tener la misma causa.
6. Si nada en la ficha apunta a una causa, devuelve hipótesis de confianza «baja» o una lista vacía."""

PROMPT_NOTA = f"""Eres un asistente de control de stock. {_CONTEXTO}
Clasifica la nota que escribió la persona tras revisar un descuadre de stock en una causa de este catálogo:
{_CATALOGO}
Reglas:
1. Elige la causa que la nota dice o da a entender claramente.
2. Si la nota no permite decidir una sola causa (no dice qué pasó o duda entre varias), responde {NO_SE_SABE}. No adivines."""

ESQUEMA_HIPOTESIS = {
    "type": "object",
    "properties": {
        "hipotesis": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "causa": {"type": "string", "enum": [c.value for c in CausaRaiz]},
                    "confianza": {"type": "string", "enum": [c.value for c in Confianza]},
                    "evidencias": {"type": "array", "items": {"type": "string"}},
                    "explicacion": {"type": "string"},
                },
                "required": ["causa", "confianza", "evidencias", "explicacion"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["hipotesis"],
    "additionalProperties": False,
}
ESQUEMA_NOTA = {
    "type": "object",
    "properties": {"causa": {"type": "string", "enum": [*(c.value for c in CausaRaiz), NO_SE_SABE]}},
    "required": ["causa"],
    "additionalProperties": False,
}


class Ficha(ModeloInmutable):
    """Lo que se le da a la IA de un artículo, y lo único que puede citar."""

    texto: str
    evidencias: frozenset[str]
    """Lo que se puede citar: documentos, pedidos, códigos y zonas que salen en la ficha."""
    fuertes: frozenset[str] = frozenset()
    """Las evidencias que pueden sostener una confianza «alta»: no el propio artículo ni una zona vacía."""
    cantidades: frozenset[float] = frozenset()
    """Las cantidades de la ficha, en positivo: las únicas cifras que puede usar una frase."""

    def forma_original(self, evidencia: str) -> str | None:
        """La evidencia tal como está en la ficha, sin distinguir mayúsculas ni espacios; None si no está."""
        buscada = evidencia.strip().casefold()
        return next((e for e in self.evidencias if e.strip().casefold() == buscada), None)

    def admite(self, evidencia: str) -> bool:
        return self.forma_original(evidencia) is not None

    def es_fuerte(self, evidencia: str) -> bool:
        return self.forma_original(evidencia) in self.fuertes


class Hipotesis(ModeloInmutable):
    causa: CausaRaiz
    confianza: Confianza
    evidencias: tuple[str, ...] = ()
    explicacion: str = ""


class ResultadoHipotesis(ModeloInmutable):
    hipotesis: tuple[Hipotesis, ...] = ()
    descartadas: int = 0
    """Hipótesis que los controles quitaron: citaban algo que no está en la ficha o una causa fuera del catálogo."""
    textos_descartados: int = 0
    frases_descartadas: tuple[str, ...] = ()
    """Las frases borradas, para revisar en la evaluación por qué no pasaron."""
    altas_rebajadas: int = 0
    """Hipótesis que el modelo dio con confianza «alta» sin una evidencia fuerte: se cuentan para la evaluación."""


class ClasificacionNota(ModeloInmutable):
    causa: CausaRaiz | None = None
    dudosa: bool = True


# --- La ficha: la arma el código


def _n(valor: float) -> str:
    return str(int(valor)) if float(valor).is_integer() else f"{valor:g}"


def _linea(movimiento: MovimientoStock) -> str:
    base = f" de {movimiento.documento_base}" if movimiento.documento_base else ""
    signo = "+" if movimiento.cantidad > 0 else ""
    return f"{movimiento.documento}{base} ({movimiento.fecha:%d/%m/%Y}, {signo}{_n(movimiento.cantidad)})"


def _lista(movimientos: tuple[MovimientoStock, ...], vacio: str = "ninguna") -> str:
    return "; ".join(_linea(m) for m in movimientos) if movimientos else vacio


def _grupo(grupo: GrupoSalidas) -> str:
    ultimas = grupo.movimientos[-ULTIMAS_SALIDAS_POR_CANAL:]
    return (
        f"  - {grupo.grupo}: {_n(grupo.unidades)} unidades en {len(grupo.movimientos)} documentos; "
        f"últimas: {_lista(ultimas)}"
    )


def _punto_de_partida(r: ConciliacionArticulo) -> str:
    punto = r.historial.punto_de_partida
    if not punto.es_fiable:
        return "sin punto de partida fiable (el primer movimiento del periodo no es una entrada)"
    if punto.origen == "recuento_validado":
        return f"recuento validado el {punto.fecha:%d/%m/%Y} con {_n(punto.cantidad)}"
    return f"0 antes de la primera entrada ({punto.fecha:%d/%m/%Y})"


def _explicado_por_reglas(r: ConciliacionArticulo) -> str:
    partes = [" o ".join(", ".join(f"{e.referencia} ({_n(e.unidades)})" for e in opcion) for opcion in r.opciones)] if r.opciones else []
    for patron in r.patrones:
        if patron.origen == OrigenExplicacion.VARIANTE_CRUZADA:
            partes.append(f"variante cruzada con {patron.variante} ({_n(patron.unidades)})")
        else:
            partes.append(f"devolución sin registrar ({_n(patron.unidades)} en devoluciones)")
    return "; ".join(partes) if partes else "nada"


def _cantidades(r: ConciliacionArticulo) -> frozenset[float]:
    historial = r.historial
    movimientos = (
        *historial.movimientos,
        *historial.pendientes,
        *historial.regularizaciones,
        *r.movimientos_tras_exportar,
    )
    valores = [m.cantidad for m in movimientos]
    valores += [g.unidades for g in historial.salidas] + [len(g.movimientos) for g in historial.salidas]
    valores += [linea.cantidad for linea in r.por_zona]
    valores += [e.unidades for opcion in r.opciones for e in opcion] + [p.unidades for p in r.patrones]
    valores += [v for v in (r.stock_hoja, r.stock_erp, r.fisico, r.diferencia, r.sin_explicar) if v is not None]
    if historial.punto_de_partida.cantidad is not None:
        valores.append(historial.punto_de_partida.cantidad)
    return frozenset(abs(float(v)) for v in valores)


def ficha(r: ConciliacionArticulo) -> Ficha:
    historial = r.historial
    zonas = ", ".join(f"{linea.zona}: {_n(linea.cantidad)}" for linea in r.por_zona) or "sin contar"
    lineas = [
        f"Artículo: {r.codigo} · {r.descripcion} (modelo {r.modelo})",
        f"Stock en la hoja: {_n(r.stock_hoja)} · Stock en el ERP ahora: {_n(r.stock_erp)}",
        f"Contado: {_n(r.fisico) if r.fisico is not None else '-'} ({zonas})",
        f"Diferencia contado menos ERP: {_n(r.diferencia) if r.diferencia is not None else '-'} · Sin explicar: {_n(r.sin_explicar or 0)}",
        f"Punto de partida: {_punto_de_partida(r)}",
        f"Entradas: {_lista(historial.entradas)}",
        f"Devoluciones de cliente registradas: {_lista(historial.devoluciones)}",
        "Salidas:",
        *(_grupo(g) for g in historial.salidas),
        f"Ajustes: {_lista(historial.ajustes, 'ninguno')}",
        f"Pendientes de registrar: {_lista(historial.pendientes, 'nada')}",
        f"Ya explicado por las reglas: {_explicado_por_reglas(r)}",
        f"Avisos de las reglas: {' '.join(r.avisos) if r.avisos else 'ninguno'}",
    ]
    cuerpo = "\n".join(lineas)
    referencias = set(PATRON_DE_REFERENCIA.findall(cuerpo))
    zonas = {linea.zona for linea in r.por_zona}
    citables = sorted(referencias) + sorted(zonas)
    texto = f"{cuerpo}\nPuedes citar: {', '.join(citables)}"
    zonas_con_material = {linea.zona for linea in r.por_zona if linea.cantidad > TOLERANCIA}
    return Ficha(
        texto=texto,
        evidencias=frozenset(referencias | zonas),
        fuertes=frozenset((referencias - {r.codigo}) | zonas_con_material),
        cantidades=_cantidades(r),
    )


def necesita_hipotesis(r: ConciliacionArticulo) -> bool:
    return r.veredicto in VEREDICTOS_CON_HIPOTESIS and (r.sin_explicar or 0) > TOLERANCIA


# --- Controles sobre lo que devuelve la IA


def _texto_permitido(texto: str, ficha_articulo: Ficha) -> bool:
    """Una frase solo puede nombrar documentos y códigos de la ficha y usar cantidades de la ficha."""
    if len(texto) > LONGITUD_MAXIMA_TEXTO:
        return False
    referencias = PATRON_DE_REFERENCIA.findall(texto)
    if not all(ficha_articulo.admite(referencia) for referencia in referencias):
        return False
    sin_referencias = PATRON_DE_REFERENCIA.sub(" ", texto)
    fechas = PATRON_DE_FECHA.findall(sin_referencias)
    if not all(fecha in ficha_articulo.texto for fecha in fechas):
        return False
    sin_fechas = PATRON_DE_FECHA.sub(" ", sin_referencias)
    tallas = {float(talla) for talla in PATRON_DE_TALLA.findall(ficha_articulo.texto)}
    cantidades = (float(c.replace(",", ".")) for c in PATRON_DE_CANTIDAD.findall(sin_fechas))
    return all(c in ficha_articulo.cantidades or c in tallas for c in cantidades)


def _hipotesis_valida(propuesta: object, ficha_articulo: Ficha) -> tuple[Hipotesis, bool] | None:
    """La hipótesis aceptada y si el modelo pidió una confianza «alta» que se ha rebajado. None si se descarta."""
    if not isinstance(propuesta, dict):
        return None
    causa, confianza, evidencias = propuesta.get("causa"), propuesta.get("confianza"), propuesta.get("evidencias") or []
    if not isinstance(causa, str) or causa not in {c.value for c in CausaRaiz}:
        return None
    if not isinstance(confianza, str) or confianza not in {c.value for c in Confianza}:
        return None
    if not isinstance(evidencias, list) or not all(isinstance(e, str) and ficha_articulo.admite(e) for e in evidencias):
        return None
    rebajada = Confianza(confianza) == Confianza.ALTA and not any(ficha_articulo.es_fuerte(e) for e in evidencias)
    explicacion = propuesta.get("explicacion")
    hipotesis = Hipotesis(
        causa=CausaRaiz(causa),
        confianza=Confianza.MEDIA if rebajada else Confianza(confianza),
        evidencias=tuple(ficha_articulo.forma_original(e) for e in evidencias),
        explicacion=explicacion.strip() if isinstance(explicacion, str) else "",
    )
    return hipotesis, rebajada


def comprobar_hipotesis(datos: object, ficha_articulo: Ficha) -> ResultadoHipotesis:
    propuestas = datos.get("hipotesis") if isinstance(datos, dict) else None
    if not isinstance(propuestas, list):
        return ResultadoHipotesis(descartadas=1)
    validas: list[Hipotesis] = []
    frases_descartadas: list[str] = []
    descartadas = altas_rebajadas = 0
    for propuesta in propuestas:
        aceptada = _hipotesis_valida(propuesta, ficha_articulo)
        if aceptada is None:
            descartadas += 1
            continue
        hipotesis, rebajada = aceptada
        if hipotesis.causa in {h.causa for h in validas} or len(validas) == MAXIMO_HIPOTESIS:
            continue
        altas_rebajadas += rebajada
        if hipotesis.explicacion and not _texto_permitido(hipotesis.explicacion, ficha_articulo):
            frases_descartadas.append(hipotesis.explicacion)
            hipotesis = hipotesis.model_copy(update={"explicacion": ""})
        validas.append(hipotesis)
    return ResultadoHipotesis(
        hipotesis=tuple(validas),
        descartadas=descartadas,
        textos_descartados=len(frases_descartadas),
        frases_descartadas=tuple(frases_descartadas),
        altas_rebajadas=altas_rebajadas
    )


def proponer_hipotesis(r: ConciliacionArticulo, llm: ProveedorLLM) -> tuple[ResultadoHipotesis, Uso | None]:
    """Solo para lo que queda sin explicar tras el recuento; lo explicado no se le pasa a la IA."""
    if not necesita_hipotesis(r):
        return ResultadoHipotesis(), None
    ficha_articulo = ficha(r)
    respuesta = llm.completar_json(PROMPT_HIPOTESIS, ficha_articulo.texto, "hipotesis", ESQUEMA_HIPOTESIS)
    return comprobar_hipotesis(respuesta.datos, ficha_articulo), respuesta.uso


def clasificar_nota(nota: str, llm: ProveedorLLM) -> tuple[ClasificacionNota, Uso | None]:
    """Una causa del catálogo o, si la nota no da para decidir, dudosa. Nunca rellena."""
    if not nota.strip():
        return ClasificacionNota(), None
    respuesta = llm.completar_json(PROMPT_NOTA, f"Nota: {nota.strip()}", "causa", ESQUEMA_NOTA)
    causa = respuesta.datos.get("causa") if isinstance(respuesta.datos, dict) else None
    if not isinstance(causa, str) or causa not in {c.value for c in CausaRaiz}:
        return ClasificacionNota(), respuesta.uso
    return ClasificacionNota(causa=CausaRaiz(causa), dudosa=False), respuesta.uso
