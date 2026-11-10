"""Capa: diseño. Escribe, a partir de cada `caso.json`, el albarán como lo mandaría el proveedor: texto y PDF.

Cada proveedor ficticio tiene su estilo; los casos reservados usan un cuarto estilo que no se ve al ajustar
los prompts. Lo que la IA debe extraer está en el `caso.json`: eso es la respuesta correcta.
Una cantidad dudosa se escribe como «1?»: puede ser 10 o 19, y la IA debe devolverla como nula y dudosa.

Uso, desde la raíz del repositorio:
    .venv\\Scripts\\python -m demos.demo_01_verificacion_entradas.generar_albaranes
"""

from collections.abc import Callable
from pathlib import Path

from fpdf import FPDF

from comun.modelo import Albaran, LineaAlbaran
from datos_ficticios import catalogo
from demos.demo_01_verificacion_entradas.evaluacion import CARPETA_CASOS, CARPETA_RESERVADOS, Caso, cargar_casos

NOMBRES = {p.codigo: p.nombre for p in catalogo.proveedores()}
CANTIDAD_ILEGIBLE = "1?"
TAMANO_LETRA = 9
ALTO_LINEA = 4.5


def _cantidad(linea: LineaAlbaran) -> str:
    if linea.cantidad is None or "cantidad" in linea.campos_dudosos:
        return CANTIDAD_ILEGIBLE
    return f"{linea.cantidad:g}"


def estilo_alfa(albaran: Albaran) -> list[str]:
    """Correo informal, una línea de texto por artículo."""
    pedido = f" de vuestro pedido {albaran.pedido_base}" if albaran.pedido_base else ""
    texto = [
        f"Asunto: Envío{pedido} - Albarán {albaran.numero}",
        "",
        "Buenos días,",
        f"os confirmamos la salida de la mercancía{pedido}.",
        f"Albarán n.º {albaran.numero} · {NOMBRES[albaran.proveedor]}",
        "",
    ]
    for l in albaran.lineas:
        codigos = ", ".join(c for c in (l.ref_proveedor and f"ref. {l.ref_proveedor}", l.ean and f"EAN {l.ean}") if c)
        texto.append(f"- {_cantidad(l)} uds. {l.descripcion}, talla {l.talla}, color {l.color.upper()} ({codigos})")
    return [*texto, "", "Un saludo,", "Dpto. de expediciones"]


def estilo_beta(albaran: Albaran) -> list[str]:
    """Albarán tabular de columnas fijas."""
    texto = [
        f"{NOMBRES[albaran.proveedor].upper()} - ALBARÁN DE ENTREGA",
        f"Nº albarán: {albaran.numero}    Su pedido: {albaran.pedido_base or '-'}",
        "",
        f"{'REF.':<12}{'EAN':<15}{'DESCRIPCIÓN':<26}{'TALLA':<7}{'COLOR':<9}CANT.",
    ]
    for l in albaran.lineas:
        texto.append(
            f"{l.ref_proveedor or '':<12}{l.ean or '':<15}{l.descripcion:<26}{l.talla:<7}{l.color:<9}{_cantidad(l)}"
        )
    return [*texto, "", "Recibí conforme: ____________"]


def estilo_gamma(albaran: Albaran) -> list[str]:
    """Un dato por línea, con el artículo en bloques."""
    texto = [NOMBRES[albaran.proveedor], f"Albarán: {albaran.numero}"]
    if albaran.pedido_base:
        texto.append(f"Referencia de su pedido: {albaran.pedido_base}")
    for numero, l in enumerate(albaran.lineas, start=1):
        texto += ["", f"Línea {numero}"]
        if l.ref_proveedor:
            texto.append(f"  Código: {l.ref_proveedor}")
        if l.ean:
            texto.append(f"  Código de barras: {l.ean}")
        texto += [f"  Artículo: {l.descripcion}", f"  Talla/Color: {l.talla} / {l.color.lower()}", f"  Unidades: {_cantidad(l)}"]
    return texto


def estilo_reservado(albaran: Albaran) -> list[str]:
    """Texto corrido: solo para los casos reservados."""
    pedido = f" para el pedido {albaran.pedido_base}" if albaran.pedido_base else ""
    texto = [f"Hola, os mandamos lo siguiente{pedido} (nuestro albarán {albaran.numero}):", ""]
    for l in albaran.lineas:
        codigos = " ".join(c for c in (l.ref_proveedor and f"cód. {l.ref_proveedor},", l.ean and f"barras {l.ean}") if c)
        texto.append(f"{l.descripcion} {l.color.lower()}, {l.talla} -> {_cantidad(l)} piezas, {codigos}".rstrip(", "))
    return [*texto, "", f"Saludos de {NOMBRES[albaran.proveedor]}"]


ESTILOS: dict[str, Callable[[Albaran], list[str]]] = {"ALFA": estilo_alfa, "BETA": estilo_beta, "GAMMA": estilo_gamma}


def lineas_de_texto(caso: Caso, reservado: bool) -> list[str]:
    estilo = estilo_reservado if reservado else ESTILOS[caso.albaran.proveedor]
    return estilo(caso.albaran)


def escribir_pdf(lineas: list[str], ruta: Path) -> None:
    """PDF con capa de texto (como uno generado por el ERP del proveedor), en letra de ancho fijo."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Courier", size=TAMANO_LETRA)
    for linea in lineas:
        pdf.cell(0, ALTO_LINEA, linea, new_x="LMARGIN", new_y="NEXT")
    pdf.output(str(ruta))


def generar(carpeta: Path, reservado: bool) -> int:
    casos = [c for c in cargar_casos(carpeta) if c.albaran]
    for caso in casos:
        destino = carpeta / f"caso_{caso.caso:02d}"
        lineas = lineas_de_texto(caso, reservado)
        (destino / "albaran.txt").write_text("\n".join(lineas) + "\n", encoding="utf-8")
        escribir_pdf(lineas, destino / "albaran.pdf")
    return len(casos)


if __name__ == "__main__":
    print(f"Albaranes escritos: {generar(CARPETA_CASOS, False)} casos y {generar(CARPETA_RESERVADOS, True)} reservados")
