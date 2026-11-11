"""Capa: evaluación. Registro de decisiones de la persona: se añade al final y se relee igual."""

from datetime import date, datetime

from comun.modelo import AccionDecision, Decision
from demos.demo_01_verificacion_entradas import registro


def _registro(nota="Confirmado por teléfono", accion=AccionDecision.CONSULTAR_PROVEEDOR):
    return registro.RegistroDecision(
        momento=datetime(2026, 11, 12, 10, 30),
        pedido="PC-DEMO-003",
        entrada=None,
        albaran="ALB-ALFA-0002",
        comparacion="pedido_albaran",
        tipo="color_distinto",
        linea="TEJ-38-NEG",
        decision=Decision(accion=accion, nota=nota, fecha=date(2026, 11, 12)),
    )


def test_guardar_y_leer_conserva_cada_decision_en_orden(tmp_path):
    ruta = tmp_path / "registros" / "decisiones.jsonl"
    primera, segunda = _registro(), _registro("Era el pedido", AccionDecision.ACEPTAR)
    registro.guardar(primera, ruta)
    registro.guardar(segunda, ruta)
    assert registro.leer(ruta) == (primera, segunda)


def test_sin_archivo_no_hay_decisiones(tmp_path):
    assert registro.leer(tmp_path / "no_existe.jsonl") == ()


def test_las_tildes_se_guardan_legibles(tmp_path):
    ruta = tmp_path / "decisiones.jsonl"
    registro.guardar(_registro("Llegó azul; pregunté al proveedor"), ruta)
    assert "Llegó azul" in ruta.read_text(encoding="utf-8")


def test_el_registro_va_fuera_del_repositorio():
    assert registro.ARCHIVO_REGISTRO.parent.name == "registros"


def test_una_linea_estropeada_se_omite_y_se_cuenta(tmp_path):
    ruta = tmp_path / "decisiones.jsonl"
    registro.guardar(_registro(), ruta)
    with ruta.open("a", encoding="utf-8") as archivo:
        archivo.write('{"momento": "2026-11-12T10:30", "tipo": "cort\n')
    registro.guardar(_registro("Segunda"), ruta)
    decisiones, ilegibles = registro.leer_con_avisos(ruta)
    assert [d.decision.nota for d in decisiones] == ["Confirmado por teléfono", "Segunda"]
    assert ilegibles == 1
