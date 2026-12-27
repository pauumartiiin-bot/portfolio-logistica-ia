"""Capa: evaluación. El módulo «Recuento» de la PDA, sin navegador, con las tres hojas y los recuentos de la demo 02."""

import html
import re
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app_pda.main import Ajustes, crear_app
from app_pda.registro import Registro
from comun.adaptadores import csv_adapter
from datos_ficticios.llegadas.exportar_csv import CARPETA_CSV
from datos_ficticios.negativos.exportar_csv import CARPETA_CSV as CARPETA_NEGATIVOS
from demos.demo_02_conciliacion_negativos.conciliacion import Veredicto, conciliar_hoja
from demos.demo_02_conciliacion_negativos.recuento import hoja_de_recuento
from demos.demo_02_conciliacion_negativos.resumen import resumir

DATOS = csv_adapter.leer_negativos(CARPETA_NEGATIVOS)
HOJAS = {h.nombre: h for h in csv_adapter.leer_hojas_negativos(CARPETA_NEGATIVOS / "hojas_negativos.csv")}
RECUENTOS = {r.hoja: r for r in csv_adapter.leer_recuentos(CARPETA_NEGATIVOS / "recuentos.csv")}


@pytest.fixture
def cliente(tmp_path):
    ajustes = Ajustes(
        carpeta_csv=CARPETA_CSV, base_datos=tmp_path / "pda.sqlite3", archivo_validados=tmp_path / "validados.jsonl"
    )
    with TestClient(crear_app(ajustes)) as c:
        yield c


def _version(cliente, hoja, codigo) -> str:
    texto = cliente.get(f"/recuento/{hoja}/articulo/{codigo}").text
    return html.unescape(re.search(r'name="version" value="([^"]*)"', texto).group(1))


def _contar(cliente, hoja, codigo, version=None, **zonas):
    datos = {f"cantidad_{zona.replace('almacen', 'almacén')}": str(n) for zona, n in zonas.items()}
    datos["version"] = _version(cliente, hoja, codigo) if version is None else version
    return cliente.post(f"/recuento/{hoja}/articulo/{codigo}", data=datos, follow_redirects=False)


def _contar_ejemplo(cliente, hoja) -> None:
    por_codigo: dict[str, dict[str, int]] = {}
    for linea in RECUENTOS[hoja].lineas:
        por_codigo.setdefault(linea.codigo, {})[linea.zona] = int(linea.cantidad)
    pedidos = {l.codigo for l in hoja_de_recuento(HOJAS[hoja], DATOS)}
    for codigo, zonas in por_codigo.items():
        if codigo in pedidos:
            assert _contar(cliente, hoja, codigo, **zonas).status_code == 303


def _terminar(cliente, hoja):
    return cliente.post(f"/recuento/{hoja}/terminar", follow_redirects=False)


# --- Contar


def test_el_inicio_ensena_las_hojas_por_contar_y_baja_al_terminar(cliente):
    assert '<span class="cifra">3<span class="oculto"> hojas por contar' in cliente.get("/").text
    _contar(cliente, "Cascos", "CIN-M-NEG", almacen=0, tienda=0, devoluciones=0)
    _terminar(cliente, "Cascos")
    assert '<span class="cifra">2<span class="oculto"> hojas por contar' in cliente.get("/").text


def test_cada_hoja_pide_lo_mismo_que_la_hoja_ciega_de_la_demo_02(cliente):
    for nombre, hoja in HOJAS.items():
        pagina = cliente.get(f"/recuento/{nombre}").text
        lineas = hoja_de_recuento(hoja, DATOS)
        assert re.findall(r"/articulo/([^\"]+)\"", pagina) == [l.codigo for l in lineas]


def test_al_guardar_pasa_al_siguiente_sin_contar_y_al_final_vuelve_a_la_hoja(cliente):
    codigos = [l.codigo for l in hoja_de_recuento(HOJAS["Cascos"], DATOS)]
    destinos = [_contar(cliente, "Cascos", c, almacen=1, tienda=0, devoluciones=0).headers["location"] for c in codigos]

    assert destinos == [*(f"/recuento/Cascos/articulo/{c}" for c in codigos[1:]), "/recuento/Cascos"]
    assert "Todo contado" in cliente.get("/recuento/Cascos").text


def test_vacio_no_es_cero(cliente):
    _contar(cliente, "Cascos", "CIN-M-NEG", almacen=0, tienda="", devoluciones=2)

    assert "Almacén 0 · Tienda – · Devoluciones 2" in cliente.get("/recuento/Cascos").text
    assert "vacía: tienda" in cliente.get("/recuento/Cascos/terminar").text


def test_sin_escribir_nada_no_se_guarda_y_borrarlo_todo_lo_deja_sin_contar(cliente):
    assert _contar(cliente, "Cascos", "CIN-M-NEG", almacen="", tienda="", devoluciones="").status_code == 422
    _contar(cliente, "Cascos", "CIN-M-NEG", almacen=3)
    assert "1 de 7 contados" in cliente.get("/recuento/Cascos").text
    assert _contar(cliente, "Cascos", "CIN-M-NEG", almacen="").status_code == 303
    assert "0 de 7 contados" in cliente.get("/recuento/Cascos").text


@pytest.mark.parametrize("cantidad", ["-1", "2,5", "muchos", "10000", "²"])
def test_una_cantidad_no_valida_se_rechaza_y_no_se_pierde_lo_tecleado(cliente, cantidad):
    respuesta = _contar(cliente, "Cascos", "CIN-M-NEG", almacen=4, tienda=cantidad)

    assert respuesta.status_code == 422
    assert 'name="cantidad_almacén" value="4"' in respuesta.text
    assert "0 de 7 contados" in cliente.get("/recuento/Cascos").text


def test_dos_personas_con_el_mismo_articulo_no_se_pisan(cliente):
    al_abrir = _version(cliente, "Cascos", "CIN-M-NEG")
    _contar(cliente, "Cascos", "CIN-M-NEG", version=al_abrir, almacen=5)

    segunda = _contar(cliente, "Cascos", "CIN-M-NEG", version=al_abrir, tienda=2)

    assert segunda.status_code == 422 and "Otra persona ha contado" in segunda.text
    assert 'name="cantidad_almacén" value="5"' in segunda.text
    assert "Almacén 5 · Tienda –" in cliente.get("/recuento/Cascos").text


def test_lo_que_no_existe_da_404_y_una_zona_inventada_se_rechaza(cliente):
    assert cliente.get("/recuento/Guantes").status_code == 404
    assert cliente.get("/recuento/Cascos/articulo/NOEXISTE").status_code == 404
    assert _contar(cliente, "Cascos", "CIN-M-NEG", garaje=1).status_code == 422


# --- A ciegas


@pytest.mark.parametrize("nombre", HOJAS)
def test_antes_de_terminar_ninguna_pantalla_ensena_la_cifra_del_erp(cliente, nombre):
    _contar_ejemplo(cliente, nombre)
    rutas = ["/recuento", f"/recuento/{nombre}", f"/recuento/{nombre}/terminar"]
    rutas += [f"/recuento/{nombre}/articulo/{l.codigo}" for l in hoja_de_recuento(HOJAS[nombre], DATOS)]
    for ruta in rutas:
        texto = cliente.get(ruta).text.replace("sin ver la cifra del ERP", "")
        assert "ERP" not in texto and "stock" not in texto.lower(), ruta
        for linea in HOJAS[nombre].lineas:
            assert f">{linea.stock_actual:g}<" not in texto and f" {linea.stock_actual:g} " not in texto, ruta


def test_sin_terminar_no_hay_resultado_ni_descarga(cliente):
    _contar_ejemplo(cliente, "Cascos")
    for final in ("resultado", "recuento.csv"):
        respuesta = cliente.get(f"/recuento/Cascos/{final}", follow_redirects=False)
        assert respuesta.status_code == 303 and respuesta.headers["location"] == "/recuento/Cascos"


# --- Terminar y resultado


@pytest.mark.parametrize("nombre", HOJAS)
def test_el_veredicto_es_el_mismo_que_en_la_demo_02(cliente, nombre):
    _contar_ejemplo(cliente, nombre)
    _terminar(cliente, nombre)

    obtenido = cliente.app.state.recuento.resultado(nombre)

    esperado = conciliar_hoja(HOJAS[nombre], DATOS, RECUENTOS[nombre])
    assert obtenido == esperado
    pagina = html.unescape(cliente.get(f"/recuento/{nombre}/resultado").text)
    for r in esperado:
        assert r.codigo in pagina and resumir(r) in pagina


def test_no_se_termina_sin_haber_contado_nada_y_terminar_dos_veces_no_falla(cliente):
    assert _terminar(cliente, "Cascos").status_code == 422
    _contar(cliente, "Cascos", "CIN-M-NEG", almacen=1)
    assert _terminar(cliente, "Cascos").status_code == 303
    assert _terminar(cliente, "Cascos").status_code == 303


def test_terminado_solo_se_vuelve_a_contar_lo_dudoso_y_lo_no_contado(cliente):
    _contar_ejemplo(cliente, "Pantalones")
    _terminar(cliente, "Pantalones")
    resultados = cliente.app.state.recuento.resultado("Pantalones")
    dudoso = next(r.codigo for r in resultados if r.veredicto == Veredicto.RECUENTO_DUDOSO)
    firme = next(r.codigo for r in resultados if r.veredicto == Veredicto.EXPLICADO)

    assert 'name="version"' not in cliente.get(f"/recuento/Pantalones/articulo/{firme}").text
    rechazo = cliente.post(f"/recuento/Pantalones/articulo/{firme}", data={"cantidad_almacén": "9"})
    assert rechazo.status_code == 422 and "terminado" in rechazo.text

    repetido = _contar(cliente, "Pantalones", dudoso, almacen=0, tienda=0, devoluciones=0)
    assert repetido.headers["location"] == "/recuento/Pantalones/resultado"
    nuevo = {r.codigo: r for r in cliente.app.state.recuento.resultado("Pantalones")}[dudoso]
    assert nuevo.veredicto != Veredicto.RECUENTO_DUDOSO and nuevo.fisico == 0


def test_el_csv_lo_lee_el_adaptador_de_la_demo_02(cliente, tmp_path):
    _contar_ejemplo(cliente, "Chaquetas")
    _terminar(cliente, "Chaquetas")
    archivo = tmp_path / "recuento.csv"
    archivo.write_bytes(cliente.get("/recuento/Chaquetas/recuento.csv").content)

    (leido,) = csv_adapter.leer_recuentos(archivo)

    assert leido == cliente.app.state.recuento.hoja("Chaquetas").recuento
    assert leido.fecha == datetime(2026, 11, 16, 8, 45)


# --- Reloj, demo y registro


def test_el_reloj_no_vuelve_antes_del_recuento_y_reiniciar_lo_borra(cliente):
    _contar(cliente, "Cascos", "CIN-M-NEG", almacen=1)
    _terminar(cliente, "Cascos")
    assert cliente.post("/demo/reloj", data={"momento": "2026-11-15T08:00"}).status_code == 422

    cliente.post("/demo/reiniciar")

    assert "0 de 7 contados" in cliente.get("/recuento/Cascos").text
    assert cliente.app.state.recuento.por_terminar() == 3


def test_la_misma_hoja_de_otra_exportacion_empieza_de_cero(tmp_path):
    registro = Registro(tmp_path / "pda.sqlite3")
    noviembre, diciembre = datetime(2026, 11, 2, 9), datetime(2026, 12, 2, 9)
    registro.guardar_conteo("Cascos", noviembre, "A", noviembre, {"tienda": 3})
    registro.terminar_recuento("Cascos", noviembre, noviembre)

    assert registro.conteos("Cascos", diciembre) == {}
    assert ("Cascos", diciembre) not in registro.recuentos_terminados()
    assert registro.conteos("Cascos", noviembre) == {"A": (noviembre, {"tienda": 3})}
