"""Capa: IA/prompting. Solo donde no hay regla fija: leer el albarán desordenado y emparejar descripciones.

Todo lo que devuelve la IA pasa después por reglas (capa lógica) antes de usarse:
- cada referencia, EAN, número o cantidad tiene que aparecer literalmente en el albarán original;
- un EAN debe tener bien su dígito de control;
- un emparejamiento solo vale si la referencia existe en el catálogo y la confianza llega al umbral.
Lo que no supera una regla se anula y se marca como dudoso: nunca se rellena.
"""

import io
import re
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

import pdfplumber

from comun.llm import ProveedorLLM, Uso
from comun.modelo import Albaran, Articulo, Comparacion, Discrepancia, Gravedad, LineaAlbaran, OrigenPosible

VERSION_PROMPT_EXTRACCION = "extraccion-v2"
VERSION_PROMPT_EMPAREJAMIENTO = "emparejamiento-v1"
UMBRAL_CONFIANZA = 0.8
CAMPOS_LINEA = ("ref_proveedor", "ean", "descripcion", "talla", "color", "cantidad")
CAMPOS_DOCUMENTO = ("numero", "pedido_base")
LONGITUD_EAN = 13

PROMPT_EXTRACCION = """Eres un asistente de recepción de mercancía. Pasas el albarán de un proveedor a datos estructurados.
Reglas:
1. Copia cada dato exactamente como aparece en el albarán. No corrijas, no completes y no deduzcas nada.
2. numero: el número de albarán. pedido_base: el número de NUESTRO pedido que cita el proveedor (por ejemplo «PC-DEMO-001»).
3. Una línea por artículo. ref_proveedor: el código del artículo del proveedor; ean: el código de barras de 13 cifras.
4. cantidad: las unidades enviadas, como número.
5. Si un dato no aparece en el albarán, devuelve null y NO lo añadas a campos_dudosos: que falte no es una duda.
6. Si un dato aparece pero es ilegible o ambiguo (por ejemplo «1?», que puede ser 10 o 19), devuelve null y añade el nombre del campo a campos_dudosos. Nunca adivines.
7. talla y color: tal como aparecen, sin traducir."""

PROMPT_EMPAREJAMIENTO = """Eres un asistente de recepción de mercancía. Algunas líneas de un albarán no traen una referencia que conozcamos.
Para cada línea, elige del catálogo la variante (ref_interna) que corresponde al mismo producto, talla y color.
Reglas:
1. Solo puedes elegir una ref_interna del catálogo que se te da.
2. Si dudas entre varias o ninguna encaja, devuelve ref_interna null.
3. confianza entre 0 y 1: lo seguro que estás. No la infles: una persona revisará cada propuesta."""

_TEXTO_NULABLE = {"type": ["string", "null"]}
ESQUEMA_ALBARAN = {
    "type": "object",
    "properties": {
        "numero": _TEXTO_NULABLE,
        "pedido_base": _TEXTO_NULABLE,
        "campos_dudosos": {"type": "array", "items": {"type": "string", "enum": list(CAMPOS_DOCUMENTO)}},
        "lineas": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    **{campo: _TEXTO_NULABLE for campo in CAMPOS_LINEA if campo != "cantidad"},
                    "cantidad": {"type": ["number", "null"]},
                    "campos_dudosos": {"type": "array", "items": {"type": "string", "enum": list(CAMPOS_LINEA)}},
                },
                "required": [*CAMPOS_LINEA, "campos_dudosos"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["numero", "pedido_base", "campos_dudosos", "lineas"],
    "additionalProperties": False,
}
ESQUEMA_EMPAREJAMIENTO = {
    "type": "object",
    "properties": {
        "propuestas": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "posicion": {"type": "integer"},
                    "ref_interna": _TEXTO_NULABLE,
                    "confianza": {"type": "number"},
                },
                "required": ["posicion", "ref_interna", "confianza"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["propuestas"],
    "additionalProperties": False,
}


PROMPT_REDACCION = """Eres un asistente de recepción de mercancía. Para cada discrepancia detectada al recibir material:
1. explicacion: una o dos frases claras para el personal de almacén, en español: qué no cuadra, diciendo qué fuente dice qué.
2. pregunta_proveedor: una pregunta breve y cortés para el proveedor solo si la discrepancia indica que se le puede preguntar; si no, cadena vacía.
Reglas:
- Cada dato viene con su fuente (pedido, albarán, entrada registrada, almacén o stock). Respeta esa atribución: no digas que una fuente dice lo que dice otra.
- Usa solo los datos que se te dan: no añadas cantidades, fechas, causas ni consecuencias.
- No digas por qué ha pasado ni quién se ha equivocado: los posibles orígenes los añade el sistema y los decide una persona.
- Nombra los artículos por su descripción, talla y color.
- Sin saludos ni firmas."""
FUENTES = {
    Comparacion.PEDIDO_ALBARAN: ("el pedido", "el albarán"),
    Comparacion.ALBARAN_ENTRADA: ("el albarán", "la entrada registrada"),
    Comparacion.PEDIDO_ENTRADA: ("el pedido", "la entrada registrada"),
    Comparacion.ENTRADA_STOCK: ("lo esperado", "el stock"),
}
# En entrada ↔ stock, «esperado» y «recibido» significan cosas distintas según el tipo
FUENTES_DE_STOCK = {
    "ubicacion_equivocada": ("el almacén del pedido", "la ubicación de la entrada registrada"),
    "stock_previo_negativo": ("lo esperado", "el stock antes de la entrada"),
    "stock_real_distinto": ("el stock esperado tras la entrada", "el stock real del sistema"),
}
# Solo se pregunta al proveedor cuando sus documentos no cuadran con lo pedido. Si el albarán coincide con el pedido
# y solo difiere nuestra entrada, el primer paso es interno: mirar el material que ya está en el almacén.
COMPARACIONES_CON_PREGUNTA = {Comparacion.PEDIDO_ALBARAN}
PRIMER_PASO = {
    Comparacion.ALBARAN_ENTRADA: "Primer paso: revisa el material físico y la entrada; si el material no coincide con el albarán, consulta al proveedor.",
    Comparacion.PEDIDO_ENTRADA: "Primer paso: revisa el material físico y la entrada antes de contabilizar.",
    "ubicacion_equivocada": "Primer paso: comprueba en qué almacén se ha registrado la entrada.",
    "stock_previo_negativo": "Primer paso: revisa los movimientos anteriores de esta variante antes de dar la entrada.",
    "stock_real_distinto": "Primer paso: revisa si hubo otro movimiento a la vez o si la entrada fue a otra ubicación.",
}
ORIGENES = {
    OrigenPosible.MATERIAL: "el proveedor envió otro material",
    OrigenPosible.DOCUMENTO: "el pedido o el albarán están mal hechos",
    OrigenPosible.REGISTRO: "error al contar o al registrar la entrada",
    OrigenPosible.STOCK_PREVIO: "el stock ya estaba descuadrado",
}
ESQUEMA_REDACCION = {
    "type": "object",
    "properties": {
        "textos": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "numero": {"type": "integer"},
                    "explicacion": {"type": "string"},
                    "pregunta_proveedor": {"type": "string"},
                },
                "required": ["numero", "explicacion", "pregunta_proveedor"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["textos"],
    "additionalProperties": False,
}
VERSION_PROMPT_REDACCION = "redaccion-v5"
LONGITUD_MAXIMA_TEXTO = 400


@dataclass(frozen=True)
class Emparejamiento:
    ref_interna: str
    confianza: float


MAXIMO_CARACTERES_ALBARAN = 20_000


def texto_de_archivo(nombre: str, contenido: bytes) -> str:
    """Texto de un albarán subido. Error claro si no se puede leer, si está vacío o si es demasiado largo
    (todo lo que se lee se manda a la IA, que se paga por tamaño)."""
    nombre = nombre.lower()
    if nombre.endswith(".txt"):
        try:
            texto = contenido.decode("utf-8")
        except UnicodeDecodeError:
            texto = contenido.decode("latin-1")
    elif nombre.endswith(".pdf"):
        try:
            texto = texto_de_pdf(io.BytesIO(contenido))
        except Exception as error:  # pdfplumber lanza errores de varias librerías ante un PDF dañado
            raise ValueError("No se puede leer el PDF: puede estar dañado o protegido.") from error
    else:
        raise ValueError("Solo se admiten albaranes en .txt o .pdf.")
    if not texto.strip():
        raise ValueError("El archivo no tiene texto que leer. Si es un PDF escaneado, todavía no se admite.")
    if len(texto) > MAXIMO_CARACTERES_ALBARAN:
        raise ValueError(f"El albarán tiene más de {MAXIMO_CARACTERES_ALBARAN} caracteres; no parece un albarán.")
    return texto


def texto_de_pdf(origen: Path | BinaryIO) -> str:
    """Texto de un PDF con capa de texto, desde un archivo o desde memoria (un PDF subido)."""
    with pdfplumber.open(origen) as pdf:
        return "\n".join(pagina.extract_text() or "" for pagina in pdf.pages)


# --- Reglas sobre lo que devuelve la IA (capa lógica) ---


def aparece(valor: str, texto: str) -> bool:
    """El valor está en el texto como palabra completa, no dentro de otro código."""
    return re.search(rf"(?<![\w-]){re.escape(valor)}(?![\w-])", texto) is not None


def cantidad_aparece(cantidad: float, texto: str) -> bool:
    """La cifra está suelta en el texto: «1» no vale si lo que pone es «1?» o «0001»."""
    return re.search(rf"(?<![\w.,-]){re.escape(f'{cantidad:g}')}(?![\w.,?-])", texto) is not None


def ean_valido(ean: str) -> bool:
    if len(ean) != LONGITUD_EAN or not ean.isdigit():
        return False
    suma = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(ean[:-1]))
    return (10 - suma % 10) % 10 == int(ean[-1])


def _comprobar_linea(linea: dict, texto: str) -> LineaAlbaran:
    dudosos = list(dict.fromkeys(c for c in linea["campos_dudosos"] if c in CAMPOS_LINEA))
    valores = {campo: linea[campo] for campo in CAMPOS_LINEA}
    for campo in ("ref_proveedor", "ean"):
        valor = valores[campo]
        if valor is not None and (not aparece(valor, texto) or (campo == "ean" and not ean_valido(valor))):
            valores[campo] = None
            dudosos.append(campo)
    cantidad = valores["cantidad"]
    if "cantidad" in dudosos or (cantidad is not None and not cantidad_aparece(cantidad, texto)):
        valores["cantidad"] = None
        dudosos.append("cantidad")
    return LineaAlbaran(**valores, campos_dudosos=tuple(dict.fromkeys(dudosos)))


def comprobar_extraccion(datos: dict, texto: str) -> Albaran:
    dudosos = list(c for c in datos["campos_dudosos"] if c in CAMPOS_DOCUMENTO)
    documento = {}
    for campo in CAMPOS_DOCUMENTO:
        valor = datos[campo]
        if valor is not None and not aparece(valor, texto):
            valor = None
            dudosos.append(campo)
        documento[campo] = None if campo in dudosos else valor
    return Albaran(
        **documento,
        lineas=tuple(_comprobar_linea(l, texto) for l in datos["lineas"]),
        campos_dudosos=tuple(dict.fromkeys(dudosos)),
    )


# --- Llamadas a la IA ---


def extraer_albaran(texto: str, llm: ProveedorLLM) -> tuple[Albaran, Uso]:
    respuesta = llm.completar_json(PROMPT_EXTRACCION, f"Albarán:\n{texto}", "albaran", ESQUEMA_ALBARAN)
    return comprobar_extraccion(respuesta.datos, texto), respuesta.uso


def describir_linea(linea: LineaAlbaran) -> str:
    partes = (linea.descripcion, linea.talla and f"talla {linea.talla}", linea.color and f"color {linea.color}", linea.ref_proveedor and f"código {linea.ref_proveedor}")
    return ", ".join(p for p in partes if p)


def emparejar_lineas(
    pendientes: list[tuple[int, str]], candidatos: tuple[Articulo, ...], llm: ProveedorLLM
) -> tuple[dict[int, Emparejamiento], Uso | None]:
    """Propone una variante del catálogo para cada línea pendiente. Solo devuelve las que superan las reglas."""
    if not pendientes:
        return {}, None
    catalogo = "\n".join(f"{a.ref_interna}: {a.descripcion}, talla {a.talla}, color {a.color}" for a in candidatos)
    lineas = "\n".join(f"{posicion}: {texto}" for posicion, texto in pendientes)
    respuesta = llm.completar_json(
        PROMPT_EMPAREJAMIENTO,
        f"Catálogo:\n{catalogo}\n\nLíneas sin emparejar (posición: texto):\n{lineas}",
        "emparejamiento",
        ESQUEMA_EMPAREJAMIENTO,
    )
    refs_validas = {a.ref_interna for a in candidatos}
    posiciones = {p for p, _ in pendientes}
    emparejados = {
        p["posicion"]: Emparejamiento(ref_interna=p["ref_interna"], confianza=p["confianza"])
        for p in respuesta.datos["propuestas"]
        if p["posicion"] in posiciones and p["ref_interna"] in refs_validas and p["confianza"] >= UMBRAL_CONFIANZA
    }
    return emparejados, respuesta.uso


def _con_descripciones(texto: str, articulos: dict[str, Articulo]) -> str:
    """Cambia cada referencia interna por su descripción, talla y color, para que la IA no lea códigos."""
    for ref, a in articulos.items():
        texto = texto.replace(ref, f"{a.descripcion}, talla {a.talla}, {a.color.lower()} ({ref})")
    return texto


def describir_discrepancia(d: Discrepancia, articulos: dict[str, Articulo]) -> str:
    primero, segundo = FUENTES_DE_STOCK.get(str(d.tipo), FUENTES[d.comparacion])
    puede_preguntar = d.comparacion in COMPARACIONES_CON_PREGUNTA
    partes = [
        f"tipo: {d.tipo}",
        f"línea: {d.linea or 'todo el documento'}",
        d.esperado and f"según {primero}: {d.esperado}",
        d.recibido and f"según {segundo}: {d.recibido}",
        f"gravedad: {d.gravedad.value}",
        f"se puede preguntar al proveedor: {'sí' if puede_preguntar else 'no'}",
    ]
    # Lo que falta no se nombra: la IA tendería a explicar una ausencia que no significa nada
    return _con_descripciones(" | ".join(p for p in partes if p), articulos)


def texto_de_emparejamiento(d: Discrepancia, articulos: dict[str, Articulo]) -> str:
    """Plantilla fija, sin IA: la IA no debe explicar su propio emparejamiento."""
    linea = d.linea.removeprefix("albaran:")
    return f"La IA ha emparejado la línea {linea} del albarán con {_con_descripciones(d.recibido or '', articulos)}. Confírmalo antes de dar entrada."


def frase_de_origenes(d: Discrepancia) -> str:
    """La escribe el código, no la IA: nombra todos los orígenes posibles sin elegir ninguno y, si lo hay,
    el primer paso a dar antes de preguntar fuera."""
    if not d.origen_posible:
        return ""
    paso = PRIMER_PASO.get(str(d.tipo)) or PRIMER_PASO.get(d.comparacion)
    origenes = f" Posibles orígenes: {'; '.join(ORIGENES[o] for o in d.origen_posible)}. Lo decide quien revise."
    return f"{origenes} {paso}" if paso else origenes


def cifras_permitidas(texto: str, datos: str) -> bool:
    """Regla: el texto redactado no puede traer cifras que no estén en los datos de la discrepancia."""
    return set(re.findall(r"\d+", texto)) <= set(re.findall(r"\d+", datos))


def redactar(
    discrepancias: tuple[Discrepancia, ...], llm: ProveedorLLM, articulos: tuple[Articulo, ...] = ()
) -> tuple[tuple[Discrepancia, ...], Uso | None]:
    """Añade explicación y pregunta al proveedor a lo que no es informativo. Los datos de la discrepancia no cambian.

    Un texto con cifras que no están en los datos se descarta: la discrepancia queda sin redactar, no inventada.
    """
    por_ref = {a.ref_interna: a for a in articulos}
    redactadas = [
        d.model_copy(update={"explicacion": texto_de_emparejamiento(d, por_ref)}) if d.tipo == "emparejado_por_ia" else d
        for d in discrepancias
    ]
    a_redactar = [
        i for i, d in enumerate(discrepancias) if d.gravedad != Gravedad.INFORMATIVA and d.tipo != "emparejado_por_ia"
    ]
    if not a_redactar:
        return tuple(redactadas), None
    descripciones = {numero: describir_discrepancia(discrepancias[i], por_ref) for numero, i in enumerate(a_redactar, start=1)}
    lista = "\n".join(f"{numero}. {texto}" for numero, texto in descripciones.items())
    respuesta = llm.completar_json(PROMPT_REDACCION, f"Discrepancias:\n{lista}", "redaccion", ESQUEMA_REDACCION)
    textos = {t["numero"]: t for t in respuesta.datos["textos"] if t["numero"] in descripciones}
    for numero, indice in enumerate(a_redactar, start=1):
        texto = textos.get(numero)
        if texto is None or not cifras_permitidas(texto["explicacion"] + texto["pregunta_proveedor"], descripciones[numero]):
            continue
        original = discrepancias[indice]
        pregunta = texto["pregunta_proveedor"] if original.comparacion in COMPARACIONES_CON_PREGUNTA else ""
        redactadas[indice] = original.model_copy(
            update={
                "explicacion": texto["explicacion"][:LONGITUD_MAXIMA_TEXTO] + frase_de_origenes(original),
                "pregunta_proveedor": pregunta[:LONGITUD_MAXIMA_TEXTO],
            }
        )
    return tuple(redactadas), respuesta.uso
