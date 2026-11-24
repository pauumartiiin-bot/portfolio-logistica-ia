"""Capa: evaluación. La web app de la PDA, sin navegador: pantallas, respuestas, listas de bajada y demo.

Cada test usa su propia base SQLite y el reloj simulado de la demo sobre la semana del escenario (16–20 nov).
"""

import csv
import io
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app_pda.main import Ajustes, crear_app
from datos_ficticios.llegadas import escenario
from datos_ficticios.llegadas.exportar_csv import CARPETA_CSV
from demos.demo_03_aviso_llegadas.modelo import Respuesta


@pytest.fixture
def cliente(tmp_path):
    app = crear_app(Ajustes(carpeta_csv=CARPETA_CSV, base_datos=tmp_path / "pda.sqlite3"))
    with TestClient(app) as c:
        yield c


def _hora(cliente: TestClient, momento: datetime) -> None:
    respuesta = cliente.post("/demo/reloj", data={"momento": momento.isoformat(timespec="minutes")})
    assert respuesta.status_code == 200, respuesta.text


def _contador(cliente: TestClient) -> int:
    texto = cliente.get("/contador").text
    return int(texto.split('data-pendientes="')[1].split('"')[0])


def _responder(cliente: TestClient, modelo: str, accion: Respuesta, cantidades: dict[str, int] | None = None, **otros):
    datos = {"accion": accion.value, **{f"cantidad_{ref}": str(c) for ref, c in (cantidades or {}).items()}, **otros}
    return cliente.post(f"/llegadas/{modelo}/respuesta", data=datos, follow_redirects=False)


# --- Inicio y contador


def test_el_inicio_tiene_las_tres_secciones_y_recuento_esta_desactivado(cliente):
    pagina = cliente.get("/").text

    assert "Andén" in pagina
    assert 'href="/llegadas"' in pagina
    assert 'href="/bajadas"' in pagina
    assert "Recuento" in pagina and 'aria-disabled="true"' in pagina


def test_el_contador_empieza_con_el_pantalon_del_lunes_a_las_845(cliente):
    assert _contador(cliente) == 1
    assert 'data-pendientes="1"' in cliente.get("/").text


def test_el_contador_sigue_al_reloj(cliente):
    _hora(cliente, datetime(2026, 11, 16, 9, 5))
    assert _contador(cliente) == 2
    _hora(cliente, datetime(2026, 11, 20, 12, 0))
    assert _contador(cliente) == 7


def test_el_contador_se_actualiza_solo_con_htmx(cliente):
    pagina = cliente.get("/").text

    assert 'hx-get="/contador"' in pagina and 'hx-trigger="every 60s"' in pagina
    assert "/estaticos/htmx.min.js" in pagina


# --- Llegadas


def test_la_lista_de_llegadas_ensena_los_pendientes_con_su_tipo(cliente):
    _hora(cliente, datetime(2026, 11, 17, 8, 35))
    pagina = cliente.get("/llegadas").text

    assert "Pantalón Demo Ruta" in pagina and "Chaqueta Demo Invierno" in pagina and "Chaqueta Demo Ventisca" in pagina
    assert "Nuevo" in pagina and "Reposición" in pagina


def test_el_numero_de_la_pantalla_de_llegadas_es_el_del_contador(cliente):
    _hora(cliente, datetime(2026, 11, 17, 8, 35))

    pagina = cliente.get("/llegadas").text

    assert '<span class="titulo-cifra">3</span>' in pagina
    assert "Cuadricula(" not in pagina


def test_sin_llegadas_la_lista_lo_dice_y_no_inventa_nada(cliente):
    _hora(cliente, datetime(2026, 11, 16, 8, 0))

    pagina = cliente.get("/llegadas").text

    assert "No hay llegadas pendientes" in pagina
    assert _contador(cliente) == 0


def test_el_detalle_ensena_la_cuadricula_con_lo_que_ha_llegado(cliente):
    _hora(cliente, datetime(2026, 11, 18, 8, 35))

    pagina = cliente.get("/llegadas/CHU").text

    assert pagina.count('class="celda pendiente"') == 18
    assert 'name="cantidad_CHU-XXL-AZU"' in pagina
    assert "Entrará en la lista de Chaquetas" in pagina


def test_un_modelo_que_no_existe_da_404(cliente):
    assert cliente.get("/llegadas/NOEXISTE").status_code == 404


# --- Responder


def test_ya_lo_tengo_baja_el_contador_y_no_va_a_la_lista(cliente):
    _hora(cliente, datetime(2026, 11, 16, 9, 5))

    respuesta = _responder(cliente, "PTR", Respuesta.YA_LO_TENGO)

    assert respuesta.status_code == 303
    assert _contador(cliente) == 1
    assert "PTR-S-NEG" not in cliente.get("/bajadas").text


def test_lo_pido_va_a_la_lista_de_su_familia_y_dice_cuando_se_baja(cliente):
    _hora(cliente, datetime(2026, 11, 16, 11, 0))

    respuesta = _responder(cliente, "CHI", Respuesta.LO_PIDO, {"CHI-M-NEG": 2, "CHI-L-NEG": 2})

    assert respuesta.status_code == 303
    pagina = cliente.get("/bajadas").text
    assert "Chaquetas" in pagina and "CHI-M-NEG" in pagina
    assert "martes 17" in pagina and "mañana" in pagina


def test_pedir_solo_una_parte_deja_el_resto_pendiente(cliente):
    _hora(cliente, datetime(2026, 11, 17, 9, 10))

    _responder(cliente, "CHV", Respuesta.LO_PIDO, {"CHV-M-NEG": 2, "CHV-L-NEG": 0, "CHV-XL-NEG": 0})

    pagina = cliente.get("/llegadas/CHV").text
    assert pagina.count('class="celda pendiente"') == 2


def test_lo_pido_sin_ninguna_cantidad_se_rechaza_y_no_guarda_nada(cliente):
    respuesta = _responder(cliente, "PTR", Respuesta.LO_PIDO, {"PTR-S-NEG": 0})

    assert respuesta.status_code == 422
    assert "al menos una cantidad" in respuesta.text
    assert _contador(cliente) == 1


@pytest.mark.parametrize("cantidad", ["-1", "2.5", "muchas"])
def test_una_cantidad_que_no_es_un_entero_positivo_se_rechaza(cliente, cantidad):
    respuesta = cliente.post("/llegadas/PTR/respuesta", data={"accion": "lo_pido", "cantidad_PTR-S-NEG": cantidad})

    assert respuesta.status_code == 422
    assert _contador(cliente) == 1


def test_no_se_puede_pedir_una_variante_que_no_esta_pendiente(cliente):
    respuesta = _responder(cliente, "PTR", Respuesta.LO_PIDO, {"PTR-L-NEG": 2})

    assert respuesta.status_code == 422
    assert "PTR-L-NEG" in respuesta.text


def test_no_se_puede_responder_dos_veces(cliente):
    _responder(cliente, "PTR", Respuesta.YA_LO_TENGO)

    respuesta = _responder(cliente, "PTR", Respuesta.NO_LO_QUIERO)

    assert respuesta.status_code == 422


def test_recargar_tras_un_error_vuelve_al_detalle(cliente):
    respuesta = cliente.get("/llegadas/PTR/respuesta", follow_redirects=False)

    assert (respuesta.status_code, respuesta.headers["location"]) == (303, "/llegadas/PTR")


def test_una_accion_desconocida_se_rechaza(cliente):
    assert cliente.post("/llegadas/PTR/respuesta", data={"accion": "borrar"}).status_code == 422


def test_responder_a_un_modelo_sin_aviso_da_404(cliente):
    assert _responder(cliente, "GTV", Respuesta.YA_LO_TENGO).status_code == 404


# --- Bajadas


def _pedir_la_chaqueta_invierno(cliente):
    _hora(cliente, datetime(2026, 11, 16, 11, 0))
    _responder(cliente, "CHI", Respuesta.LO_PIDO, {"CHI-M-NEG": 2, "CHI-L-NEG": 1})


def test_la_lista_se_descarga_en_csv(cliente):
    _pedir_la_chaqueta_invierno(cliente)

    respuesta = cliente.get("/bajadas/2026-11-16/Chaquetas.csv")

    assert respuesta.headers["content-type"].startswith("text/csv")
    filas = list(csv.DictReader(io.StringIO(respuesta.text.lstrip("﻿")), delimiter=";"))
    assert [(f["ref_interna"], f["cantidad"]) for f in filas] == [("CHI-M-NEG", "2"), ("CHI-L-NEG", "1")]


def test_la_lista_tiene_una_vista_para_imprimir(cliente):
    _pedir_la_chaqueta_invierno(cliente)

    pagina = cliente.get("/bajadas/2026-11-16/Chaquetas/imprimir").text

    assert "CHI-L-NEG" in pagina and "data-imprimir" in pagina and "/estaticos/pda.js" in pagina


def test_una_lista_que_no_existe_da_404(cliente):
    assert cliente.get("/bajadas/2026-11-16/Cascos.csv").status_code == 404
    assert cliente.get("/bajadas/no-es-fecha/Cascos.csv").status_code == 404


def test_marcar_una_lista_como_bajada(cliente):
    _pedir_la_chaqueta_invierno(cliente)
    _hora(cliente, datetime(2026, 11, 17, 10, 30))

    respuesta = cliente.post("/bajadas/2026-11-16/Chaquetas/hecha", follow_redirects=False)

    assert respuesta.status_code == 303
    assert "Bajada el martes 17 a las 10:30" in cliente.get("/bajadas").text


# --- Demo


def test_siguiente_llegada_adelanta_el_reloj_a_la_proxima_entrada(cliente):
    cliente.post("/demo/siguiente")

    assert "lunes 16 · 09:00" in cliente.get("/").text
    assert _contador(cliente) == 2


def test_el_reloj_no_puede_volver_antes_de_la_ultima_respuesta(cliente):
    _hora(cliente, datetime(2026, 11, 16, 11, 0))
    _responder(cliente, "PTR", Respuesta.YA_LO_TENGO)

    respuesta = cliente.post("/demo/reloj", data={"momento": "2026-11-16T09:00"})

    assert respuesta.status_code == 422
    assert "reinicia" in respuesta.text


def test_reiniciar_la_demo_lo_deja_como_al_principio(cliente):
    _hora(cliente, datetime(2026, 11, 16, 11, 0))
    _responder(cliente, "PTR", Respuesta.YA_LO_TENGO)

    cliente.post("/demo/reiniciar")

    assert _contador(cliente) == 1
    assert "lunes 16 · 08:45" in cliente.get("/").text


def test_sin_modo_demo_no_hay_panel_de_demo(tmp_path):
    app = crear_app(Ajustes(carpeta_csv=CARPETA_CSV, base_datos=tmp_path / "pda.sqlite3", modo_demo=False))
    with TestClient(app) as c:
        assert c.get("/demo").status_code == 404
        assert c.post("/demo/reiniciar").status_code == 404


# --- La semana entera, desde la PDA


def test_respondiendo_la_semana_desde_la_pda_salen_las_listas_y_el_contador_esperados(cliente):
    """Cada respuesta del escenario, tecleada en la PDA a su hora: el resultado tiene que ser el del examen."""
    for modelo, r in escenario.respuestas():
        _hora(cliente, r.fecha)
        cantidades = {l.ref_interna: l.cantidad for l in r.lineas}
        if r.respuesta != Respuesta.LO_PIDO:
            assert _responder(cliente, modelo, r.respuesta).status_code == 303, (modelo, r.fecha)
        else:
            assert _responder(cliente, modelo, r.respuesta, cantidades).status_code == 303, (modelo, r.fecha)

    for lista in escenario.bajadas_esperadas():
        texto = cliente.get(f"/bajadas/{lista.dia.isoformat()}/{lista.familia}.csv").text.lstrip("﻿")
        filas = [(f["ref_interna"], int(f["cantidad"])) for f in csv.DictReader(io.StringIO(texto), delimiter=";")]
        assert filas == [(l.ref_interna, l.cantidad) for l in lista.lineas], (lista.dia, lista.familia)
    _hora(cliente, datetime(2026, 11, 20, 12, 0))
    assert _contador(cliente) == 0


# --- Tras la revisión de código: robustez y seguridad


def test_dos_moviles_respondiendo_a_la_vez_solo_guardan_una_respuesta(cliente):
    """Sin bloqueo, las dos pasaban la validación y luego todas las pantallas daban error."""
    import threading

    servicio = cliente.app.state.servicio
    salida = threading.Barrier(2)
    resultados = []

    def responder():
        salida.wait()
        try:
            servicio.responder("PTR", "ya_lo_tengo", {})
            resultados.append("guardada")
        except ValueError:
            resultados.append("rechazada")

    hilos = [threading.Thread(target=responder) for _ in range(2)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()

    assert sorted(resultados) == ["guardada", "rechazada"]
    assert cliente.get("/").status_code == 200


@pytest.mark.parametrize("momento", ["2026-11-16T09:00+01:00", "ayer"])
def test_una_hora_no_valida_en_la_demo_se_rechaza_sin_romper_nada(cliente, momento):
    assert cliente.post("/demo/reloj", data={"momento": momento}).status_code == 422
    assert cliente.get("/").status_code == 200


@pytest.mark.parametrize("cantidad", ["1" * 5000, "99999999999999999999", "100000"])
def test_una_cantidad_desmesurada_se_rechaza_sin_romper_nada(cliente, cantidad):
    respuesta = cliente.post("/llegadas/PTR/respuesta", data={"accion": "lo_pido", "cantidad_PTR-S-NEG": cantidad})

    assert respuesta.status_code == 422
    assert _contador(cliente) == 1


def test_un_post_desde_otra_web_se_rechaza(cliente):
    """CSRF: una página de fuera no puede borrar la demo ni responder por la tienda."""
    respuesta = cliente.post("/demo/reiniciar", headers={"Origin": "http://malvado.example"})

    assert respuesta.status_code == 403


def test_un_post_desde_la_propia_app_se_acepta(cliente):
    respuesta = cliente.post(
        "/llegadas/PTR/respuesta",
        data={"accion": "ya_lo_tengo"},
        headers={"Origin": "http://testserver"},
        follow_redirects=False,
    )

    assert respuesta.status_code == 303


def test_no_se_exponen_la_documentacion_ni_el_esquema_de_la_api(cliente):
    for ruta in ("/docs", "/redoc", "/openapi.json"):
        assert cliente.get(ruta).status_code == 404


def test_las_paginas_llevan_cabeceras_de_seguridad(cliente):
    cabeceras = cliente.get("/").headers

    assert cabeceras["x-frame-options"] == "DENY"
    assert cabeceras["x-content-type-options"] == "nosniff"
    assert "default-src 'self'" in cabeceras["content-security-policy"]
    assert "unsafe-inline" not in cabeceras["content-security-policy"].split("script-src")[1].split(";")[0]


def test_los_errores_se_ven_en_html_y_no_en_json(cliente):
    respuesta = cliente.get("/bajadas/2026-11-16/Cascos.csv")

    assert respuesta.status_code == 404
    assert respuesta.headers["content-type"].startswith("text/html")
    assert "No encontrado" in respuesta.text


def test_un_formulario_incompleto_tambien_da_un_error_en_html(cliente):
    respuesta = cliente.post("/demo/reloj", data={})

    assert respuesta.status_code == 422
    assert respuesta.headers["content-type"].startswith("text/html")


def test_el_csv_no_deja_pasar_formulas_de_excel():
    from app_pda.modulos.bajadas import celda_segura

    assert celda_segura("=HYPERLINK(1)") == "'=HYPERLINK(1)"
    assert celda_segura("+34") == "'+34"
    assert celda_segura("@SUMA") == "'@SUMA"
    assert celda_segura("Chaqueta Demo") == "Chaqueta Demo"
    assert celda_segura(3) == 3


def test_el_reinicio_de_la_demo_pide_confirmacion_con_htmx(cliente):
    assert 'hx-confirm="' in cliente.get("/demo").text


def test_el_detalle_tiene_un_solo_titulo_principal(cliente):
    _hora(cliente, datetime(2026, 11, 18, 9, 5))
    _responder(cliente, "CHI", Respuesta.NO_LO_QUIERO)  # el lunes no se respondió: lo cierra entero

    assert cliente.get("/llegadas/CHI").text.count("<h1") == 1


def test_el_contador_se_anuncia_a_los_lectores_de_pantalla(cliente):
    contador = cliente.get("/contador").text

    assert 'aria-live="polite"' in contador and "modelos por revisar" in contador



def test_la_fuente_de_odoo_guarda_lo_leido_un_rato_y_luego_vuelve_a_leer(monkeypatch):
    """Sin Odoo: se simula la lectura y se cuenta cuántas veces se pide."""
    from app_pda import fuente
    from comun.adaptadores import csv_adapter

    lecturas = []
    monkeypatch.setattr(fuente.odoo_adapter, "leer_llegadas", lambda lector: lecturas.append(1) or csv_adapter.leer_llegadas(CARPETA_CSV))
    reloj = iter([0.0, 30.0, 61.0, 61.0])  # hora al leer, al comprobar a los 30 s y a los 61 s, y al volver a leer
    monkeypatch.setattr(fuente.time, "monotonic", lambda: next(reloj))
    odoo = fuente.FuenteOdoo(CARPETA_CSV, crear_lector=lambda: None, segundos=60)

    odoo.leer()  # lee (y apunta la hora 0)
    odoo.leer()  # a los 30 s: de memoria
    odoo.leer()  # a los 61 s: vuelve a leer

    assert len(lecturas) == 2


class _OdooQueFalla:
    """Simula un Odoo que responde una vez y luego deja de responder."""

    def __init__(self, respuestas_buenas: int) -> None:
        self.buenas = respuestas_buenas

    def __call__(self, lector):
        from comun.adaptadores import csv_adapter, odoo_adapter

        if self.buenas <= 0:
            raise odoo_adapter.ErrorOdoo("HTTP 401: clave caducada")
        self.buenas -= 1
        return csv_adapter.leer_llegadas(CARPETA_CSV)


def test_si_odoo_deja_de_responder_la_pda_sigue_con_lo_ultimo_que_leyo(monkeypatch):
    from app_pda import fuente

    monkeypatch.setattr(fuente.odoo_adapter, "leer_llegadas", _OdooQueFalla(1))
    odoo = fuente.FuenteOdoo(CARPETA_CSV, crear_lector=lambda: None, segundos=0)

    primera = odoo.leer()
    segunda = odoo.leer()

    assert segunda is primera
    assert "clave caducada" in odoo.aviso


def test_si_odoo_no_responde_desde_el_principio_la_pda_lo_dice_claro(tmp_path, monkeypatch):
    from app_pda import fuente

    monkeypatch.setattr(fuente.odoo_adapter, "leer_llegadas", _OdooQueFalla(0))
    monkeypatch.setattr(fuente.odoo_adapter.LectorOdoo, "desde_env", classmethod(lambda cls, *a: None))
    app = crear_app(Ajustes(carpeta_csv=CARPETA_CSV, base_datos=tmp_path / "pda.sqlite3", fuente="odoo"))

    with TestClient(app) as c:
        respuesta = c.get("/")

    assert respuesta.status_code == 503
    assert "No se puede leer el ERP" in respuesta.text and "clave caducada" in respuesta.text


def test_con_datos_antiguos_la_pda_avisa_de_que_no_estan_al_dia(tmp_path, monkeypatch):
    from app_pda import fuente

    monkeypatch.setattr(fuente.odoo_adapter, "leer_llegadas", _OdooQueFalla(1))
    monkeypatch.setattr(fuente.odoo_adapter.LectorOdoo, "desde_env", classmethod(lambda cls, *a: None))
    monkeypatch.setattr(fuente, "SEGUNDOS_EN_MEMORIA", 0)
    app = crear_app(Ajustes(carpeta_csv=CARPETA_CSV, base_datos=tmp_path / "pda.sqlite3", fuente="odoo"))

    with TestClient(app) as c:
        assert c.get("/").status_code == 200
        pagina = c.get("/").text

    assert "Datos del ERP sin actualizar" in pagina


def test_una_fuente_desconocida_se_dice_al_arrancar(monkeypatch):
    from app_pda.main import ajustes_desde_entorno

    monkeypatch.setenv("PDA_FUENTE", "sap")

    with pytest.raises(ValueError, match="PDA_FUENTE"):
        ajustes_desde_entorno()


def test_el_inicio_ensena_el_resumen_del_dia(cliente):
    assert "Llegadas de hoy: reposición de 1 modelo de pantalones. Queda 1 por revisar." in cliente.get("/").text


def test_la_pda_tiene_icono_y_el_navegador_lo_encuentra(cliente):
    assert 'rel="icon"' in cliente.get("/").text
    for ruta in ("/favicon.ico", "/estaticos/icono.svg"):
        icono = cliente.get(ruta)
        assert icono.status_code == 200
        assert icono.headers["content-type"].startswith("image/svg+xml")
        assert "default-src 'self'" in icono.headers["content-security-policy"]
