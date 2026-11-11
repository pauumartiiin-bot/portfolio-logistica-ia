"""Capa: evaluación. Tabla de la cadena: una fila por variante con las cuatro fuentes y un semáforo."""

from comun.modelo import Gravedad
from demos.demo_01_verificacion_entradas import evaluacion, tabla

DATOS = evaluacion.cargar_datos()
CASOS = {c.caso: c for c in evaluacion.cargar_casos()}


def _tabla(numero):
    caso = CASOS[numero]
    resultado = evaluacion.verificar(caso, DATOS)
    return tabla.construir_tabla(DATOS, caso.pedido, caso.entrada, caso.albaran, resultado)


def _fila(filas, ref):
    return next(f for f in filas if f.ref_interna == ref)


def test_todo_cuadra_da_filas_en_verde():
    filas, avisos_documento = _tabla(1)
    assert {f.ref_interna for f in filas} == {"TEJ-40-NEG", "TEJ-42-NEG"}
    assert all(f.gravedad is None and f.comprobada for f in filas) and avisos_documento == ()
    fila = _fila(filas, "TEJ-40-NEG")
    assert (fila.pedido, fila.albaran, fila.entrada) == (10, 10, 10)
    assert fila.stock_despues == fila.stock_antes + 10
    assert fila.almacen == "MotoDemo Central" and fila.stock_real is None


def test_variante_equivocada_marca_las_dos_filas():
    filas, _ = _tabla(11)
    pedida, registrada = _fila(filas, "TEJ-38-NEG"), _fila(filas, "TEJ-38-AZU")
    assert (pedida.pedido, pedida.albaran, pedida.entrada) == (12, 12, None)
    assert (registrada.pedido, registrada.albaran, registrada.entrada) == (None, None, 12)
    assert pedida.gravedad == registrada.gravedad == Gravedad.GRAVE
    assert registrada.descripcion == "Tejano moto Demo Ruta" and registrada.color == "Azul"


def test_entrada_contabilizada_muestra_el_stock_real():
    filas, _ = _tabla(15)
    fila = _fila(filas, "CAS-M-NEG")
    assert (fila.pedido, fila.albaran, fila.entrada) == (20, 12, 12)
    assert fila.stock_real == fila.stock_despues
    assert fila.gravedad == Gravedad.AVISO


def test_cantidad_dudosa_del_albaran_se_marca_y_no_se_rellena():
    filas, _ = _tabla(10)
    fila = _fila(filas, "TEJ-40-NEG")
    assert fila.albaran is None and fila.albaran_dudoso
    assert fila.gravedad == Gravedad.AVISO


def test_lo_que_no_es_de_una_variante_va_aparte():
    filas, avisos_documento = _tabla(9)
    assert [d.tipo for d in avisos_documento] == ["albaran_sin_pedido"]
    assert [f.ref_interna for f in filas] == ["CHL-L-AMA"]


def test_semaforo():
    assert tabla.semaforo(None, True) == "🟢" and tabla.semaforo(Gravedad.GRAVE, True) == "🔴"
    assert tabla.semaforo(Gravedad.AVISO, False) == "🟠" and tabla.semaforo(Gravedad.INFORMATIVA, True) == "🔵"
    assert tabla.semaforo(None, False) == "⚪"


def test_una_variante_que_solo_esta_en_una_fuente_sale_sin_comprobar():
    filas, _ = _tabla(9)
    (fila,) = filas
    assert fila.gravedad is None and not fila.comprobada
    assert tabla.semaforo(fila.gravedad, fila.comprobada) == "⚪"


def test_entrada_y_pedido_que_no_casan_no_salen_en_verde():
    caso = CASOS[11]
    resultado = evaluacion.verificar_documentos(DATOS, "PC-DEMO-001", "ENT-DEMO-003", None)
    filas, _ = tabla.construir_tabla(DATOS, "PC-DEMO-001", "ENT-DEMO-003", None, resultado)
    assert caso.entrada == "ENT-DEMO-003"
    assert all(tabla.semaforo(f.gravedad, f.comprobada) != "🟢" for f in filas)


def test_el_resumen_de_lectura_dice_lo_que_ha_leido_la_ia():
    from comun.modelo import Albaran, LineaAlbaran

    albaran = Albaran(numero="ALB-1", pedido_base="PC-DEMO-001", lineas=(LineaAlbaran(cantidad=1), LineaAlbaran(campos_dudosos=("cantidad",))))
    assert tabla.resumen_de_lectura(albaran) == "Leído con IA: albarán ALB-1 · pedido citado PC-DEMO-001 · 2 línea(s) · 1 con datos dudosos"


def test_la_huella_cambia_si_cambia_cualquier_dato_y_no_si_no():
    from comun.modelo import Albaran, LineaAlbaran

    uno = Albaran(numero=None, lineas=(LineaAlbaran(ref_proveedor="A", cantidad=1),))
    otro = Albaran(numero=None, lineas=(LineaAlbaran(ref_proveedor="B", cantidad=1),))
    assert tabla.huella("CSV", uno, "PC-1") == tabla.huella("CSV", uno, "PC-1")
    assert tabla.huella("CSV", uno, "PC-1") != tabla.huella("CSV", otro, "PC-1")
    assert tabla.huella("CSV", uno, "PC-1") != tabla.huella("Odoo", uno, "PC-1")
