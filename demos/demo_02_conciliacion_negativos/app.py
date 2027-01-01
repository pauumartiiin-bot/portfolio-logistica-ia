"""Capa: diseño. Pantalla de la conciliación de stock negativo (Streamlit), en tres vistas:

1. Oficina (antes de contar): cada línea de la hoja con su previsión, su resumen y su historial; y la hoja
   de recuento ciega, para descargar.
2. Recuento (pensada para el móvil): lo que hay en cada zona, sin la cifra del ERP. Si la hoja se ha contado en la
   PDA y está terminada, se carga sola.
3. Resultado: el veredicto de cada línea, hipótesis de la IA solo si se piden, y la validación de la persona,
   que queda en el registro local y será el punto de partida de la próxima revisión.

La pantalla solo enseña lo que calculan las reglas y propone la IA; decide la persona. Nunca escribe en Odoo.

Uso, desde la raíz del repositorio:
    .venv\\Scripts\\streamlit run demos\\demo_02_conciliacion_negativos\\app.py
Se puede abrir directamente una hoja y una vista, con o sin el recuento de ejemplo:
    http://localhost:8502/?hoja=Chaquetas&vista=resultado&recuento=ejemplo
"""

import sys
from datetime import datetime
from pathlib import Path

import httpx
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).parents[2]))  # Streamlit ejecuta el archivo suelto, no como módulo

from comun.adaptadores import csv_adapter  # noqa: E402
from comun.adaptadores.odoo_adapter import ErrorOdoo  # noqa: E402
from comun.llm import ErrorLLM, ProveedorAnthropic  # noqa: E402
from comun.modelo import DatosErp, Gravedad, HojaNegativos, LineaRecuento, MovimientoStock, Recuento  # noqa: E402
from demos.demo_02_conciliacion_negativos import evaluacion, ia, recuento_pda, registro  # noqa: E402
from demos.demo_02_conciliacion_negativos.causas import DESCRIPCIONES, CausaRaiz  # noqa: E402
from demos.demo_02_conciliacion_negativos.conciliacion import (  # noqa: E402
    Accion,
    ConciliacionArticulo,
    OrigenExplicacion,
    Prevision,
    Veredicto,
    conciliar_hoja,
)
from demos.demo_02_conciliacion_negativos.recuento import MotivoRecuento, hoja_de_recuento  # noqa: E402
from demos.demo_02_conciliacion_negativos.recuento_pda import RecuentoPda  # noqa: E402
from demos.demo_02_conciliacion_negativos.registro import RecuentoValidado  # noqa: E402
from demos.demo_02_conciliacion_negativos.resumen import resumir  # noqa: E402

FUENTES = {"csv": "CSV con datos ficticios", "odoo": "Odoo (solo lectura)"}
VISTAS = {"oficina": "1 · Oficina", "recuento": "2 · Recuento", "resultado": "3 · Resultado"}
PREVISIONES = {
    Prevision.EXPLICADO: ("🟢", "Explicado"),
    Prevision.YA_RESUELTO: ("🟢", "Ya resuelto"),
    Prevision.PARCIAL: ("🟡", "Parcial"),
    Prevision.POR_CONTAR: ("🟡", "Depende del recuento"),
    Prevision.SIN_DOCUMENTOS: ("🔴", "Sin documentos"),
    Prevision.CODIGO_DESCONOCIDO: ("⚪", "Código desconocido"),
}
VEREDICTOS = {
    Veredicto.EXPLICADO: "Explicado",
    Veredicto.PARCIAL: "Parcialmente explicado",
    Veredicto.PATRON_CONOCIDO: "Patrón conocido",
    Veredicto.SIN_EXPLICAR: "Sin explicar",
    Veredicto.YA_RESUELTO: "Ya resuelto",
    Veredicto.RECUENTO_DUDOSO: "Recuento dudoso",
    Veredicto.SIN_CONTAR: "Sin contar",
    Veredicto.CODIGO_DESCONOCIDO: "Código desconocido",
}
SEMAFORO = {Gravedad.GRAVE: "🔴", Gravedad.AVISO: "🟡", Gravedad.INFORMATIVA: "🟢"}
ACCIONES = {
    Accion.DAR_ENTRADA: "Dar entrada a lo pendiente",
    Accion.RECIBIR_TRASPASO: "Recibir el traspaso",
    Accion.REGISTRAR_DEVOLUCION: "Registrar la devolución",
    Accion.REGISTRAR_SALIDA: "Registrar la salida",
    Accion.REVISAR_VARIANTE: "Revisar la talla o el color",
    Accion.INVESTIGAR: "Investigar y, si no aparece, proponer un ajuste",
    Accion.REPETIR_RECUENTO: "Repetir el recuento",
    Accion.REVISAR_CODIGO: "Revisar el código con la oficina",
    Accion.CONTAR: "Contarlo",
    Accion.NINGUNA: "Nada que hacer",
}
ACCIONES_QUE_SE_DECIDEN = [a for a in Accion if a not in (Accion.CONTAR, Accion.REPETIR_RECUENTO, Accion.REVISAR_CODIGO)]
NO_VALIDABLES = {Veredicto.RECUENTO_DUDOSO, Veredicto.SIN_CONTAR, Veredicto.CODIGO_DESCONOCIDO}
COSTE_APROXIMADO = "≈ 0,0003 $"


def _n(valor: float | None) -> str:
    if valor is None:
        return "-"
    return str(int(valor)) if float(valor).is_integer() else f"{valor:g}"


# --- Datos


@st.cache_data(show_spinner="Leyendo los CSV…")
def _datos_csv() -> DatosErp:
    return csv_adapter.leer_negativos(evaluacion.CARPETA_CSV)


@st.cache_data(show_spinner="Leyendo Odoo…", ttl=60)
def _datos_odoo() -> DatosErp:
    return evaluacion.leer_de_odoo()


@st.cache_data
def _hojas() -> tuple[HojaNegativos, ...]:
    return csv_adapter.leer_hojas_negativos(evaluacion.CARPETA_CSV / "hojas_negativos.csv")


@st.cache_data
def _recuentos_de_ejemplo() -> dict[str, Recuento]:
    return {r.hoja: r for r in csv_adapter.leer_recuentos(evaluacion.CARPETA_CSV / "recuentos.csv")}


def _cargar_datos(fuente: str) -> DatosErp | None:
    if fuente == "csv":
        return _datos_csv()
    try:
        return _datos_odoo()
    except (ErrorOdoo, httpx.HTTPError) as error:
        st.error(f"No se ha podido leer Odoo: {error}. ¿Está en marcha? Usa los CSV mientras tanto.")
        return None


# --- Recuento: lo que teclea la persona vive en la sesión, una casilla por artículo y zona


def _clave(hoja: str, codigo: str, zona: str) -> str:
    return f"conteo|{hoja}|{codigo}|{zona}"


def _conservar_lo_contado() -> None:
    """Streamlit borra el valor de una casilla que no se dibuja: al pasar a otra vista se perdería lo contado.

    Reescribir la clave al principio de cada ejecución la conserva (es la forma que documenta Streamlit).
    """
    for clave in [k for k in st.session_state if str(k).startswith("conteo|")]:
        st.session_state[clave] = st.session_state[clave]


def _cargar_ejemplo(hoja: str) -> None:
    ejemplo = _recuentos_de_ejemplo().get(hoja)
    if ejemplo is None:
        return
    for linea in ejemplo.lineas:
        st.session_state[_clave(hoja, linea.codigo, linea.zona)] = linea.cantidad
    st.session_state[f"fecha|{hoja}"] = ejemplo.fecha


def _vaciar(hoja: str, lineas) -> None:
    for linea in lineas:
        for zona in linea.zonas:
            st.session_state.pop(_clave(hoja, linea.codigo, zona), None)
    st.session_state.pop(f"fecha|{hoja}", None)


def _tecleado(hoja: str, lineas) -> dict[str, dict[str, float]]:
    """Lo que hay escrito ahora en la hoja, por artículo y zona, sin las casillas vacías."""
    escrito: dict[str, dict[str, float]] = {}
    for linea in lineas:
        for zona in linea.zonas:
            valor = st.session_state.get(_clave(hoja, linea.codigo, zona))
            if valor is not None:
                escrito.setdefault(linea.codigo, {})[zona] = valor
    return escrito


def _cargar_pda(hoja: str, lineas, de_la_pda: RecuentoPda) -> None:
    """Sustituye lo escrito por lo contado en la PDA. Una zona vacía allí queda vacía aquí."""
    for linea in lineas:
        for zona in linea.zonas:
            st.session_state[_clave(hoja, linea.codigo, zona)] = de_la_pda.cantidades.get(linea.codigo, {}).get(zona)
    st.session_state[f"fecha|{hoja}"] = de_la_pda.fecha


def _leer_pda(hoja: HojaNegativos, lineas) -> RecuentoPda | None:
    """Si la hoja está terminada en la PDA y aquí no hay nada escrito, la carga, una sola vez por sesión.

    Así «Vaciar» vacía de verdad, y lo que ya se ha escrito nunca se cambia sin que la persona lo pida.
    """
    try:
        de_la_pda = recuento_pda.leer(hoja)
    except recuento_pda.ErrorBasePda as error:
        st.warning(f"No se ha podido leer el recuento de la PDA: {error}. Puedes teclearlo aquí.")
        return None
    if de_la_pda and not st.session_state.get(f"pda|{hoja.nombre}"):
        st.session_state[f"pda|{hoja.nombre}"] = True
        if not _tecleado(hoja.nombre, lineas):
            _cargar_pda(hoja.nombre, lineas, de_la_pda)
    return de_la_pda


def _aviso_pda(hoja: str, lineas, de_la_pda: RecuentoPda | None, con_boton: bool) -> None:
    if de_la_pda is None:
        return
    cuando = f"terminado el {de_la_pda.terminado:%d/%m/%Y a las %H:%M}"
    if _tecleado(hoja, lineas) == de_la_pda.cantidades:
        st.success(f"Recuento de la PDA, {cuando}.")
        return
    st.info(f"Hay un recuento de la PDA, {cuando}, distinto de lo que hay aquí." + ("" if con_boton else " Se carga en la vista 2 · Recuento."))
    if con_boton:
        st.button(
            "Cargar el recuento de la PDA (sustituye lo escrito)", on_click=_cargar_pda, args=(hoja, lineas, de_la_pda), key="pda"
        )


def _ahora() -> datetime:
    return datetime.now().replace(second=0, microsecond=0)


def _anotar_hora(hoja: str) -> None:
    """La hora del recuento es la del último número tecleado: los movimientos de después no los ha visto quien cuenta."""
    st.session_state[f"fecha|{hoja}"] = _ahora()


def _recuento(hoja: HojaNegativos, lineas) -> tuple[Recuento | None, tuple[str, ...]]:
    """Un artículo cuenta como contado si se ha escrito algo en alguna de sus zonas; las vacías son 0.

    Devuelve también los artículos con alguna zona vacía, para avisar: ese 0 lo ha puesto la herramienta.
    """
    contado, incompletos = [], []
    for linea in lineas:
        valores = {zona: st.session_state.get(_clave(hoja.nombre, linea.codigo, zona)) for zona in linea.zonas}
        if all(valor is None for valor in valores.values()):
            continue
        if any(valor is None for valor in valores.values()):
            incompletos.append(linea.codigo)
        contado += [LineaRecuento(codigo=linea.codigo, zona=zona, cantidad=valor or 0) for zona, valor in valores.items()]
    if not contado:
        return None, ()
    fecha = st.session_state.setdefault(f"fecha|{hoja.nombre}", _ahora())
    return Recuento(hoja=hoja.nombre, fecha=fecha, lineas=tuple(contado)), tuple(incompletos)


# --- Vista 1: oficina


def _tabla_movimientos(movimientos: tuple[MovimientoStock, ...]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Fecha": [m.fecha.strftime("%d/%m/%Y") for m in movimientos],
            "Documento": [m.documento for m in movimientos],
            "Pedido": [m.documento_base or "" for m in movimientos],
            "Unidades": [_n(m.cantidad) for m in movimientos],
        }
    )


def _historial(r: ConciliacionArticulo) -> None:
    historial = r.historial
    punto = historial.punto_de_partida
    if not punto.es_fiable:
        st.warning("Sin punto de partida fiable: el stock venía de antes del periodo. Manda el recuento.")
    elif punto.origen == "recuento_validado":
        st.caption(f"Punto de partida: recuento validado el {punto.fecha:%d/%m/%Y} con {_n(punto.cantidad)}.")
    else:
        st.caption(f"Punto de partida: 0 antes de la primera entrada, el {punto.fecha:%d/%m/%Y}.")
    if historial.paso_a_negativo:
        m = historial.paso_a_negativo
        st.caption(f"Pasó a negativo con {m.documento} el {m.fecha:%d/%m/%Y}.")
    for aviso in r.avisos:
        st.caption(f"⚠️ {aviso}")
    if historial.entradas or historial.devoluciones:
        st.markdown("**Entradas y devoluciones**")
        st.dataframe(_tabla_movimientos((*historial.entradas, *historial.devoluciones)), hide_index=True)
    if historial.salidas:
        st.markdown("**Salidas por canal**")
        st.dataframe(
            pd.DataFrame(
                {
                    "Canal": [g.grupo for g in historial.salidas],
                    "Unidades": [_n(g.unidades) for g in historial.salidas],
                    "Documentos": [len(g.movimientos) for g in historial.salidas],
                    "Últimos": [", ".join(m.documento for m in g.movimientos[-3:]) for g in historial.salidas],
                }
            ),
            hide_index=True,
        )
    if historial.pendientes:
        st.markdown("**Pendiente de registrar**")
        st.dataframe(_tabla_movimientos(historial.pendientes), hide_index=True)


def _hoja_de_recuento_csv(lineas, zonas) -> bytes:
    filas = pd.DataFrame(
        {
            "codigo": [l.codigo for l in lineas],
            "descripcion": [l.descripcion for l in lineas],
            "motivo": ["en la hoja" if l.motivo == MotivoRecuento.EN_LA_HOJA else "otra talla o color" for l in lineas],
            **{zona: [""] * len(lineas) for zona in zonas},
        }
    )
    return filas.to_csv(sep=";", index=False).encode("utf-8-sig")


def _vista_oficina(hoja: HojaNegativos, previos: tuple[ConciliacionArticulo, ...], lineas_recuento) -> None:
    st.subheader(f"Hoja «{hoja.nombre}» · exportada el {hoja.fecha_exportacion:%d/%m/%Y}")
    st.dataframe(
        pd.DataFrame(
            {
                "": [PREVISIONES[r.prevision][0] for r in previos],
                "Código": [r.codigo for r in previos],
                "Descripción": [r.descripcion for r in previos],
                "En la hoja": [_n(r.stock_hoja) for r in previos],
                "ERP ahora": [_n(r.stock_erp) for r in previos],
                "Antes de contar": [PREVISIONES[r.prevision][1] for r in previos],
                "Resumen": [resumir(r) for r in previos],
            }
        ),
        hide_index=True,
    )
    for r in previos:
        if r.historial is None:
            continue
        with st.expander(f"{r.codigo} · {r.descripcion} · {_n(r.stock_hoja)}"):
            _historial(r)
    zonas = lineas_recuento[0].zonas if lineas_recuento else ()
    st.download_button(
        "Descargar la hoja de recuento (CSV)",
        _hoja_de_recuento_csv(lineas_recuento, zonas),
        file_name=f"recuento_{hoja.nombre.lower()}.csv",
        mime="text/csv",
    )
    st.caption("La hoja de recuento es ciega: no trae lo que dice el ERP, para que no influya en quien cuenta.")


# --- Vista 2: recuento


def _vista_recuento(hoja: HojaNegativos, lineas) -> None:
    st.subheader(f"Recuento · {hoja.nombre}")
    st.caption("Cuenta lo que hay en cada zona. Deja vacío lo que no hayas contado; una zona vacía de un artículo contado es 0.")
    izquierda, derecha = st.columns(2)
    izquierda.button("Cargar el recuento de ejemplo", on_click=_cargar_ejemplo, args=(hoja.nombre,), key="ejemplo")
    derecha.button("Vaciar", on_click=_vaciar, args=(hoja.nombre, lineas), key="vaciar")
    fecha = st.session_state.get(f"fecha|{hoja.nombre}")
    if fecha:
        st.caption(f"Hora del recuento: {fecha:%d/%m/%Y %H:%M} (la del último número tecleado).")
    for linea in lineas:
        with st.container(border=True):
            st.markdown(f"**{linea.codigo}** · {linea.descripcion}")
            if linea.motivo == MotivoRecuento.MISMO_MODELO:
                st.caption("Otra talla o color del mismo modelo: se cuenta por si hay un cruce.")
            for zona, columna in zip(linea.zonas, st.columns(len(linea.zonas))):
                columna.number_input(
                    zona, min_value=0, step=1, value=None, key=_clave(hoja.nombre, linea.codigo, zona),
                    on_change=_anotar_hora, args=(hoja.nombre,),
                )


# --- Vista 3: resultado


def _explicaciones(r: ConciliacionArticulo) -> None:
    if len(r.opciones) > 1:
        st.markdown("**Lo explicaría cualquiera de estas opciones** (la herramienta no elige):")
    for opcion in r.opciones:
        st.markdown("- " + ", ".join(f"{e.referencia} ({_n(e.unidades)})" for e in opcion))
    for patron in r.patrones:
        if patron.origen == OrigenExplicacion.VARIANTE_CRUZADA:
            st.markdown(f"- Posible variante cruzada con **{patron.variante}** ({_n(patron.unidades)})")
        else:
            st.markdown(f"- {_n(patron.unidades)} en devoluciones sin devolución registrada")
    for aviso in r.avisos:
        st.caption(f"⚠️ {aviso}")


@st.cache_resource
def _proveedor_ia() -> ProveedorAnthropic:
    return ProveedorAnthropic.desde_env()


def _hipotesis(r: ConciliacionArticulo, hoja: str) -> None:
    if not ia.necesita_hipotesis(r):
        return
    clave = f"hipotesis|{hoja}|{r.codigo}|{hash(ia.ficha(r).texto)}"
    if st.button(f"Pedir hipótesis a la IA ({COSTE_APROXIMADO})", key=f"pedir|{hoja}|{r.codigo}"):
        try:
            st.session_state[clave] = ia.proponer_hipotesis(r, _proveedor_ia())
        except ErrorLLM as error:
            st.error(f"La IA no ha respondido: {error}")
    if clave in st.session_state:
        resultado, uso = st.session_state[clave]
        st.markdown("**Hipótesis de la IA, sin confirmar**")
        if not resultado.hipotesis:
            st.caption("La IA no ve ninguna causa en los datos.")
        for h in resultado.hipotesis:
            evidencias = f" · se apoya en {', '.join(h.evidencias)}" if h.evidencias else ""
            st.markdown(f"- {DESCRIPCIONES[h.causa].split(':')[0]} · confianza {h.confianza.value}{evidencias}")
            if h.explicacion:
                st.caption(h.explicacion)
        if uso:
            st.caption(f"Coste de la consulta: {uso.coste_usd:.4f} $")


def _ya_validado(validados: tuple[RecuentoValidado, ...], hoja: HojaNegativos, r: ConciliacionArticulo) -> bool:
    """Validado en esta revisión (después de exportar la hoja) y con las mismas cifras por zona.

    Si la persona corrige el recuento de ese artículo, deja de estar validado y puede validarlo de nuevo.
    """
    return any(
        v.hoja == hoja.nombre and v.almacen == hoja.almacen and v.codigo == r.codigo
        and v.fecha_recuento >= hoja.fecha_exportacion and v.por_zona == r.por_zona
        for v in validados
    )


def _sugerir_causa(causa: str, sufijo: str) -> None:
    if not causa.strip():
        st.warning("Escribe primero la causa con tus palabras.")
        return
    try:
        clasificacion, _ = ia.clasificar_nota(causa, _proveedor_ia())
    except ErrorLLM as error:
        st.error(f"La IA no ha respondido: {error}")
        return
    st.session_state[f"dudosa|{sufijo}"] = clasificacion.dudosa
    if clasificacion.causa is not None:
        # Se escribe antes de dibujar el desplegable: así lo enseña elegido y la persona puede cambiarlo
        st.session_state[f"raiz|{sufijo}"] = clasificacion.causa


def _validacion(
    r: ConciliacionArticulo, hoja: HojaNegativos, recuento: Recuento, validados: tuple[RecuentoValidado, ...]
) -> None:
    sufijo = f"{hoja.nombre}|{r.codigo}"
    if r.veredicto in NO_VALIDABLES:
        motivo = {
            Veredicto.RECUENTO_DUDOSO: "Recuento dudoso: repite el recuento antes de validar.",
            Veredicto.SIN_CONTAR: "Cuéntalo antes de validar.",
            Veredicto.CODIGO_DESCONOCIDO: "Primero hay que saber qué artículo es.",
        }[r.veredicto]
        st.caption(motivo)
        return
    if _ya_validado(validados, hoja, r):
        st.success("Validado. Recuerda hacer en Odoo lo que hayas decidido.")
        return
    st.markdown("**Tu decisión**")
    propuesta = next((a for a in r.acciones if a in ACCIONES_QUE_SE_DECIDEN), Accion.INVESTIGAR)
    accion = st.selectbox(
        "Acción", ACCIONES_QUE_SE_DECIDEN, index=ACCIONES_QUE_SE_DECIDEN.index(propuesta),
        # Con el veredicto en la clave, si un recuento corregido lo cambia, vuelve la acción que toca
        format_func=ACCIONES.get, key=f"accion|{sufijo}|{r.veredicto.value}",
    )
    opcion = None
    if len(r.opciones) > 1:
        opcion = st.radio(
            "¿Cuál se ha confirmado?", range(len(r.opciones)), index=None,  # la herramienta no elige
            format_func=lambda i: ", ".join(e.referencia for e in r.opciones[i]), key=f"opcion|{sufijo}",
        )
    causa = st.text_input("Causa, con tus palabras", key=f"causa|{sufijo}")
    if st.button(f"Proponer la causa del catálogo con IA ({COSTE_APROXIMADO})", key=f"sugerir|{sufijo}"):
        _sugerir_causa(causa, sufijo)
    if st.session_state.get(f"dudosa|{sufijo}"):
        st.info("La IA no ve una causa clara en la nota: elígela tú.")
    causa_raiz = st.selectbox(
        "Causa del catálogo", [None, *CausaRaiz],
        format_func=lambda c: "(sin decidir)" if c is None else DESCRIPCIONES[c].split(":")[0], key=f"raiz|{sufijo}",
    )
    nota = st.text_input("Nota", key=f"nota|{sufijo}")
    if st.button("Validar el recuento", key=f"validar|{sufijo}", type="primary"):
        try:
            validado = registro.validar(
                r, hoja, recuento, accion, datetime.now(), causa=causa, nota=nota, opcion=opcion, causa_raiz=causa_raiz
            )
            registro.guardar(validado)
        except ValueError as error:
            st.error(str(error))
            return
        except OSError as error:
            st.error(f"No se ha podido guardar en el registro: {error}")
            return
        st.rerun()  # se vuelve a dibujar ya como validado: el formulario desaparece y no se puede guardar dos veces


def _vista_resultado(
    hoja: HojaNegativos,
    finales: tuple[ConciliacionArticulo, ...] | None,
    recuento: Recuento | None,
    incompletos: tuple[str, ...],
    validados: tuple[RecuentoValidado, ...],
) -> None:
    if finales is None or recuento is None:
        st.info("Introduce el recuento en la vista 2 · Recuento, o carga el de ejemplo.")
        return
    st.subheader(f"Resultado · {hoja.nombre} · recuento del {recuento.fecha:%d/%m/%Y %H:%M}")
    if incompletos:
        st.warning(
            f"Zonas sin rellenar en {', '.join(incompletos)}: se han tomado como 0. Si no las has contado, cuéntalas antes de validar."
        )
    st.dataframe(
        pd.DataFrame(
            {
                "": [SEMAFORO.get(r.gravedad, "") for r in finales],
                "Código": [r.codigo for r in finales],
                "Contado": [_n(r.fisico) for r in finales],
                "ERP": [_n(r.stock_erp) for r in finales],
                "Veredicto": [VEREDICTOS[r.veredicto] for r in finales],
                "Sin explicar": [_n(r.sin_explicar) for r in finales],
                "Resumen": [resumir(r) for r in finales],
            }
        ),
        hide_index=True,
    )
    for r in finales:
        with st.expander(f"{SEMAFORO.get(r.gravedad, '')} {r.codigo} · {VEREDICTOS[r.veredicto]}"):
            st.write(resumir(r))
            _explicaciones(r)
            if r.acciones:
                st.caption("Acciones propuestas: " + "; ".join(ACCIONES[a] for a in r.acciones))
            _hipotesis(r, hoja.nombre)
            _validacion(r, hoja, recuento, validados)
    validados = registro.leer()  # otra vez: puede haber uno nuevo de esta misma ejecución
    with st.expander(f"Recuentos validados ({len(validados)})"):
        if validados:
            st.dataframe(
                pd.DataFrame(
                    {
                        "Validado": [v.momento.strftime("%d/%m %H:%M") for v in validados],
                        "Hoja": [v.hoja for v in validados],
                        "Código": [v.codigo for v in validados],
                        "Contado": [_n(v.cantidad) for v in validados],
                        "Veredicto": [VEREDICTOS[v.veredicto] for v in validados],
                        "Acción": [ACCIONES[v.accion] for v in validados],
                        "Causa": [v.causa_raiz.value if v.causa_raiz else "" for v in validados],
                    }
                ).iloc[::-1],
                hide_index=True,
            )


# --- Página


def _parametro(nombre: str, opciones, por_defecto):
    valor = st.query_params.get(nombre)
    return valor if valor in opciones else por_defecto


def main() -> None:
    st.set_page_config(page_title="Negativos · MotoDemo", page_icon="📦", layout="wide")
    st.title("Conciliación de stock negativo")
    st.caption("MotoDemo S.L. · datos ficticios · la herramienta prepara y propone; cuentas y decides tú. Nunca escribe en Odoo.")

    _conservar_lo_contado()
    hojas = {h.nombre: h for h in _hojas()}
    with st.sidebar:
        fuente = st.radio(
            "Origen de los datos del ERP", list(FUENTES), format_func=FUENTES.get,
            index=list(FUENTES).index(_parametro("fuente", FUENTES, "csv")), key="fuente",
        )
        nombre = st.selectbox(
            "Hoja de negativos", list(hojas), index=list(hojas).index(_parametro("hoja", hojas, next(iter(hojas)))), key="hoja"
        )
        st.caption("La hoja de negativos sale siempre del CSV: la pasa la oficina. El recuento lo teclea la persona, aquí o en la PDA.")
    hoja = hojas[nombre]
    if st.query_params.get("recuento") == "ejemplo" and not st.session_state.get(f"ejemplo_cargado|{nombre}"):
        _cargar_ejemplo(nombre)
        st.session_state[f"ejemplo_cargado|{nombre}"] = True

    datos = _cargar_datos(fuente)
    if datos is None:
        return
    vista = st.radio(
        "Vista", list(VISTAS), format_func=VISTAS.get, horizontal=True,
        index=list(VISTAS).index(_parametro("vista", VISTAS, "oficina")), key="vista", label_visibility="collapsed",
    )
    validados, ilegibles = registro.leer_con_avisos()
    if ilegibles:
        st.warning(f"{ilegibles} línea(s) del registro de recuentos no se han podido leer y se han omitido.")
    referencias = registro.referencias(validados, hoja.almacen, antes_de=hoja.fecha_exportacion)
    lineas_recuento = hoja_de_recuento(hoja, datos)
    if vista == "oficina":
        _vista_oficina(hoja, conciliar_hoja(hoja, datos, referencias=referencias), lineas_recuento)
    elif vista == "recuento":
        _aviso_pda(nombre, lineas_recuento, _leer_pda(hoja, lineas_recuento), con_boton=True)
        _vista_recuento(hoja, lineas_recuento)
    else:
        _aviso_pda(nombre, lineas_recuento, _leer_pda(hoja, lineas_recuento), con_boton=False)
        recuento, incompletos = _recuento(hoja, lineas_recuento)
        finales = conciliar_hoja(hoja, datos, recuento, referencias) if recuento else None
        _vista_resultado(hoja, finales, recuento, incompletos, validados)


main()
