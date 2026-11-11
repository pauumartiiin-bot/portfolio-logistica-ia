"""Capa: diseño. Pantalla de la verificación en cadena (Streamlit): pedido, albarán, entrada y stock por variante.

La pantalla solo enseña lo que calculan las reglas y propone la IA; quien decide es la persona, y su decisión
se guarda en un registro local. Nunca escribe en Odoo.

Uso, desde la raíz del repositorio:
    .venv\\Scripts\\streamlit run demos\\demo_01_verificacion_entradas\\app.py
Para abrir un caso de ejemplo concreto: http://localhost:8501/?caso=2
"""

import hashlib
import sys
from datetime import datetime
from pathlib import Path

import httpx
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).parents[2]))  # Streamlit ejecuta el archivo suelto, no como módulo

from comun.adaptadores.odoo_adapter import ErrorOdoo  # noqa: E402
from comun.llm import ErrorLLM, ProveedorAnthropic  # noqa: E402
from comun.modelo import AccionDecision, Albaran, Decision, Discrepancia, EstadoEntrada, Gravedad  # noqa: E402
from demos.demo_01_verificacion_entradas import evaluacion, ia, registro, tabla  # noqa: E402
from demos.demo_01_verificacion_entradas.logica import posiciones_sin_identificar  # noqa: E402

SIN_ENTRADA = "(todavía sin entrada)"
SIN_PEDIDO = "(sin pedido)"
FUENTES = ("CSV con datos ficticios", "Odoo (solo lectura)")
MODOS = ("Albaranes de ejemplo, sin IA ni coste", "Leer un albarán con IA (Claude Haiku 5.5)")
ORDEN = {Gravedad.GRAVE: 0, Gravedad.AVISO: 1, Gravedad.INFORMATIVA: 2}
TIPOS = {
    "cantidad_menor": "Cantidad de menos",
    "cantidad_mayor": "Cantidad de más",
    "color_distinto": "Color distinto",
    "talla_distinta": "Talla distinta",
    "variante_distinta": "Talla y color distintos",
    "linea_faltante": "Falta una línea",
    "linea_sobrante": "Línea que no se esperaba",
    "albaran_sin_pedido": "Albarán sin pedido",
    "entrada_sin_pedido": "Entrada sin pedido base",
    "pedido_no_coincide": "El documento es de otro pedido",
    "pedido_no_encontrado": "No se encuentra el pedido de la entrada",
    "dato_dudoso": "Dato dudoso",
    "sin_emparejar": "Línea sin emparejar",
    "emparejado_por_ia": "Emparejado por IA: confírmalo",
    "ubicacion_equivocada": "Almacén distinto al del pedido",
    "stock_previo_negativo": "Stock de antes negativo",
    "stock_real_distinto": "Stock real distinto del esperado",
}
COMPARACIONES = {
    "pedido_albaran": "Pedido ↔ albarán",
    "albaran_entrada": "Albarán ↔ entrada",
    "pedido_entrada": "Pedido ↔ entrada",
    "entrada_stock": "Entrada ↔ stock",
}
ACCIONES = {
    AccionDecision.ACEPTAR: "Aceptar",
    AccionDecision.CORREGIR_ENTRADA: "Corregir la entrada",
    AccionDecision.APARTAR: "Apartar el material",
    AccionDecision.DEVOLVER: "Devolver",
    AccionDecision.CONSULTAR_PROVEEDOR: "Consultar al proveedor",
}


@st.cache_data(show_spinner="Leyendo los CSV…")
def _datos_csv() -> evaluacion.DatosEvaluacion:
    return evaluacion.cargar_datos()


@st.cache_data(ttl=60, show_spinner="Leyendo Odoo…")
def _datos_odoo() -> evaluacion.DatosEvaluacion:
    return evaluacion.cargar_datos_odoo()


@st.cache_data
def _casos() -> tuple[evaluacion.Caso, ...]:
    return evaluacion.cargar_casos()


def _cargar_datos(fuente: str) -> evaluacion.DatosEvaluacion | None:
    if fuente == FUENTES[0]:
        return _datos_csv()
    try:
        return _datos_odoo()
    except (ErrorOdoo, httpx.HTTPError) as error:
        st.error(f"No se puede leer Odoo ({type(error).__name__}). ¿Está en marcha y la clave de lectura en .env?")
        return None


def _albaran_de_ejemplo() -> tuple[Albaran | None, str | None, str | None]:
    casos = _casos()
    preseleccion = st.query_params.get("caso")
    indice = next((i for i, c in enumerate(casos) if str(c.caso) == preseleccion), 0)
    caso = st.selectbox(
        "Caso de ejemplo", casos, index=indice, key="caso", format_func=lambda c: f"Caso {c.caso}: {c.descripcion}"
    )
    if caso.albaran is None:
        st.caption("Este caso no tiene albarán: solo se revisa la entrada.")
    return caso.albaran, caso.pedido, caso.entrada


def _leer_con_ia() -> Albaran | None:
    """Lee el albarán subido una sola vez por archivo: cada lectura es una llamada de pago."""
    subido = st.file_uploader("Albarán del proveedor (texto o PDF)", type=["txt", "pdf"])
    if subido is None:
        return None
    contenido = subido.getvalue()
    clave = tabla.huella(subido.name, hashlib.sha256(contenido).hexdigest())
    if st.session_state.get("albaran_ia", {}).get("clave") != clave:
        if not st.button("Leer el albarán con IA", type="primary"):
            return None
        try:
            texto = ia.texto_de_archivo(subido.name, contenido)
        except ValueError as error:
            st.error(str(error))
            return None
        try:
            with st.spinner("Leyendo el albarán…"):
                albaran, _ = ia.extraer_albaran(texto, ProveedorAnthropic.desde_env())
        except ErrorLLM as error:
            st.error(f"No se ha podido leer con IA: {error}")
            return None
        st.session_state["albaran_ia"] = {"clave": clave, "albaran": albaran}
        st.rerun()  # vuelve a pintar la pantalla sin el botón, que ya no hace falta
    albaran = st.session_state["albaran_ia"]["albaran"]
    st.caption(tabla.resumen_de_lectura(albaran))
    return albaran



def _emparejar_con_ia(
    albaran: Albaran, datos: evaluacion.DatosEvaluacion, numero_pedido: str | None, fuente: str
) -> dict[int, tuple[str, float]]:
    """Una sola llamada por albarán, pedido y origen; un fallo también se guarda, para no volver a pagarlo en cada clic."""
    pedido = next((p for p in datos.erp.pedidos if p.numero == numero_pedido), None)
    candidatos = tuple(a for a in datos.erp.articulos if pedido is None or a.proveedor == pedido.proveedor)
    pendientes = [(p, ia.describir_linea(albaran.lineas[p - 1])) for p in posiciones_sin_identificar(albaran, datos.erp.articulos)]
    if not pendientes:
        return {}
    clave = ("emparejamiento", tabla.huella(fuente, albaran, numero_pedido))
    if clave not in st.session_state:
        try:
            emparejados, _ = ia.emparejar_lineas(pendientes, candidatos, ProveedorAnthropic.desde_env())
            st.session_state[clave] = {"emparejados": {p: (e.ref_interna, e.confianza) for p, e in emparejados.items()}}
        except ErrorLLM as error:
            st.session_state[clave] = {"emparejados": {}, "error": str(error)}
    if st.session_state[clave].get("error"):
        st.warning(f"No se ha podido emparejar con IA: {st.session_state[clave]['error']}. Vuelve a subir el albarán para reintentarlo.")
    return st.session_state[clave]["emparejados"]


def _redactar_con_ia(discrepancias: tuple[Discrepancia, ...], datos: evaluacion.DatosEvaluacion) -> tuple[Discrepancia, ...]:
    """La clave es el contenido de los avisos: si cambian, se redacta de nuevo; si no, no se vuelve a pagar."""
    clave = ("redaccion", tabla.huella(discrepancias))
    if clave not in st.session_state:
        try:
            st.session_state[clave] = {"avisos": ia.redactar(discrepancias, ProveedorAnthropic.desde_env(), datos.erp.articulos)[0]}
        except ErrorLLM as error:
            st.session_state[clave] = {"avisos": discrepancias, "error": str(error)}
    if st.session_state[clave].get("error"):
        st.warning("No se han podido redactar las explicaciones con IA; se muestran las de las reglas.")
    return st.session_state[clave]["avisos"]


def _elegir(etiqueta: str, opciones: list[str], sugerida: str | None, clave: str) -> str | None:
    indice = opciones.index(sugerida) if sugerida in opciones else 0
    elegida = st.selectbox(etiqueta, opciones, index=indice, key=f"{clave}-{sugerida}")
    return None if elegida.startswith("(") else elegida


def _momento(datos: evaluacion.DatosEvaluacion, numero_entrada: str | None) -> EstadoEntrada | None:
    entrada = next((e for e in datos.erp.entradas if e.numero == numero_entrada), None)
    if entrada is None:
        st.info("**Antes de descargar.** Sin entrada todavía: solo se compara el pedido con el albarán.")
        return None
    if entrada.estado == EstadoEntrada.BORRADOR:
        st.info("**Antes de contabilizar.** La entrada está sin validar: la tabla muestra cómo quedará el stock si se confirma.")
    else:
        st.info("**Después de contabilizar.** Control: stock de antes más la entrada frente al stock real del sistema.")
    return entrada.estado


def _tabla(filas: tuple[tabla.FilaCadena, ...], contabilizada: bool) -> pd.DataFrame:
    def numero(valor: float | None) -> str:
        return "" if valor is None else f"{valor:g}"

    columnas = {
        "": [tabla.semaforo(f.gravedad, f.comprobada) for f in filas],
        "Referencia": [f.ref_interna for f in filas],
        "Artículo": [f"{f.descripcion}, {f.talla}, {f.color.lower()}" for f in filas],
        "Pedido": [numero(f.pedido) for f in filas],
        "Albarán": ["dudoso" if f.albaran_dudoso else numero(f.albaran) for f in filas],
        "Entrada": [numero(f.entrada) for f in filas],
        "Almacén": [f.almacen or "" for f in filas],
        "Stock antes": [numero(f.stock_antes) for f in filas],
        "Stock después": [numero(f.stock_despues) for f in filas],
    }
    if contabilizada:
        columnas["Stock real"] = [numero(f.stock_real) for f in filas]
    return pd.DataFrame(columnas)


def _titulo(d: Discrepancia) -> str:
    linea = f" · {d.linea}" if d.linea else ""
    return f"{tabla.semaforo(d.gravedad, True)} {d.gravedad.value.capitalize()} · {TIPOS.get(str(d.tipo), d.tipo)}{linea}"


def _aviso(d: Discrepancia, contexto: dict) -> None:
    with st.expander(_titulo(d), expanded=d.gravedad == Gravedad.GRAVE):
        st.caption(COMPARACIONES[d.comparacion.value])
        if d.esperado or d.recibido:
            st.write(f"Se esperaba **{d.esperado or '—'}** y figura **{d.recibido or '—'}**.")
        st.write(d.explicacion or ia.frase_de_origenes(d).strip())
        if d.pregunta_proveedor:
            st.write(f"Pregunta para el proveedor: _{d.pregunta_proveedor}_")
        with st.form(f"decision-{tabla.huella(d)}"):
            accion = st.radio("Decisión", list(ACCIONES), format_func=ACCIONES.get, horizontal=True)
            nota = st.text_input("Causa o nota")
            if st.form_submit_button("Registrar la decisión"):
                registro.guardar(
                    registro.RegistroDecision(
                        momento=datetime.now(),
                        comparacion=d.comparacion.value,
                        tipo=str(d.tipo),
                        linea=d.linea,
                        decision=Decision(accion=accion, nota=nota, fecha=datetime.now().date()),
                        **contexto,
                    )
                )
                st.success("Decisión registrada. Recuerda hacer en Odoo lo que hayas decidido.")


def _registro() -> None:
    decisiones, ilegibles = registro.leer_con_avisos()
    if ilegibles:
        st.warning(f"{ilegibles} línea(s) del registro de decisiones no se han podido leer y se han omitido.")
    with st.expander(f"Decisiones registradas ({len(decisiones)})"):
        if decisiones:
            st.dataframe(
                pd.DataFrame(
                    {
                        "Momento": [r.momento.strftime("%d/%m %H:%M") for r in decisiones],
                        "Entrada": [r.entrada or "" for r in decisiones],
                        "Aviso": [f"{TIPOS.get(r.tipo, r.tipo)} {r.linea}" for r in decisiones],
                        "Decisión": [ACCIONES[r.decision.accion] for r in decisiones],
                        "Nota": [r.decision.nota for r in decisiones],
                    }
                ).iloc[::-1],
                hide_index=True,
            )


def main() -> None:
    st.set_page_config(page_title="Verificación de entradas · MotoDemo", page_icon="📦", layout="wide")
    st.title("Verificación de entradas en cadena")
    st.caption("MotoDemo S.L. · datos ficticios · pedido, albarán, entrada y stock por variante. La herramienta avisa; decides tú.")

    with st.sidebar:
        fuente = st.radio("Origen de los datos", FUENTES, key="fuente")
        modo = st.radio("Albarán", MODOS, key="modo")
        st.caption("La herramienta solo lee: nunca escribe en Odoo.")
    datos = _cargar_datos(fuente)
    if datos is None:
        return

    izquierda, derecha = st.columns(2)
    with izquierda:
        st.subheader("1 · Albarán del proveedor")
        if modo == MODOS[0]:
            albaran, pedido_sugerido, entrada_sugerida = _albaran_de_ejemplo()
        else:
            albaran = _leer_con_ia()
            pedido_sugerido, entrada_sugerida = (albaran.pedido_base if albaran else None), None
    with derecha:
        st.subheader("2 · Entrada y pedido")
        numero_entrada = _elegir(
            "Entrada a revisar (recepción de Odoo)", [SIN_ENTRADA, *[e.numero for e in datos.erp.entradas]], entrada_sugerida, "entrada"
        )
        entrada = next((e for e in datos.erp.entradas if e.numero == numero_entrada), None)
        pedido_de_la_entrada = entrada.pedido_base if entrada else None
        numero_pedido = _elegir(
            "Pedido de compra", [SIN_PEDIDO, *[p.numero for p in datos.erp.pedidos]], pedido_sugerido or pedido_de_la_entrada, "pedido"
        )
        if pedido_de_la_entrada and numero_pedido != pedido_de_la_entrada:
            st.warning(f"La entrada {numero_entrada} es del pedido {pedido_de_la_entrada}, no del elegido.")

    emparejados = _emparejar_con_ia(albaran, datos, numero_pedido, fuente) if modo == MODOS[1] and albaran else {}

    st.subheader("3 · La cadena")
    estado = _momento(datos, numero_entrada)
    resultado = evaluacion.verificar_documentos(datos, numero_pedido, numero_entrada, albaran, emparejados)
    discrepancias = resultado.discrepancias
    if modo == MODOS[1] and albaran is not None and discrepancias:
        discrepancias = _redactar_con_ia(discrepancias, datos)

    filas, del_documento = tabla.construir_tabla(datos, numero_pedido, numero_entrada, albaran, resultado, emparejados)
    if filas:
        st.dataframe(_tabla(filas, estado == EstadoEntrada.CONTABILIZADA), hide_index=True)
    else:
        st.write("Elige un albarán, un pedido o una entrada para ver la cadena.")

    st.subheader("4 · Avisos y decisión")
    if not discrepancias:
        st.success("Todo cuadra: no hay avisos.")
    contexto = {"fuente": fuente, "pedido": numero_pedido, "entrada": numero_entrada, "albaran": albaran.numero if albaran else None}
    for d in sorted(discrepancias, key=lambda aviso: ORDEN[aviso.gravedad]):
        _aviso(d, contexto)
    if del_documento:
        st.caption(f"{len(del_documento)} aviso(s) son del documento en su conjunto, no de una variante.")
    _registro()


main()
