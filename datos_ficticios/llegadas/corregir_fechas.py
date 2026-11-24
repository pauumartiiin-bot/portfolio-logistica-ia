"""Capa: integración. Pone en UTC las fechas de los albaranes que se cargaron en motodemo03 antes del 24 nov.

La primera carga escribió las horas de la tienda como si fueran UTC: en la pantalla de Odoo, una entrada de las
8:30 salía a las 9:30. Este script reescribe la fecha de validación de cada albarán del escenario con su hora en
UTC; Odoo la pasa a sus movimientos y a sus líneas (D-026). Solo toca motodemo03 y no vuelve a cambiar lo que ya
está bien, así que se puede repetir sin riesgo (D-041).

Uso, desde la raíz del repositorio:
    .venv\\Scripts\\python -m datos_ficticios.llegadas.corregir_fechas            enseña qué cambiaría
    .venv\\Scripts\\python -m datos_ficticios.llegadas.corregir_fechas --aplicar  lo cambia
"""

import sys

from datos_ficticios.cliente_odoo import BASE_DEMO_03, ClienteOdoo
from datos_ficticios.llegadas import escenario
from datos_ficticios.llegadas.cargar_odoo import VARIABLE_BASE, VARIABLE_CLAVE, en_utc
from datos_ficticios.negativos import cargar_odoo as demo_02

Cambio = tuple[int, str, str, str]
"""Id del albarán, número, fecha que tiene en Odoo y fecha correcta en UTC."""


def fechas_a_corregir(albaranes: list[dict], completo: bool = False) -> list[Cambio]:
    """Los albaranes del escenario cuya fecha en Odoo no es la correcta en UTC. Lo que no es del escenario no se toca.

    Con `completo`, se detiene si falta en Odoo algún albarán del escenario: la base no sería la de la demo.
    """
    correcta = {d.numero: demo_02.fecha_odoo(en_utc(d).fecha) for d in escenario.documentos()}
    if completo and (faltan := sorted(set(correcta) - {a["name"] for a in albaranes})):
        raise ValueError(f"Faltan en Odoo albaranes del escenario: {', '.join(faltan)}")
    return [
        (a["id"], a["name"], a["date_done"], correcta[a["name"]])
        for a in albaranes
        if a["name"] in correcta and a["date_done"] != correcta[a["name"]]
    ]


def main(argumentos: list[str]) -> int:
    aplicar = "--aplicar" in argumentos
    print(f"Base: {BASE_DEMO_03} (la única que admite este script)")
    with ClienteOdoo.desde_env(VARIABLE_CLAVE, VARIABLE_BASE, BASE_DEMO_03) as odoo:
        albaranes = odoo.buscar("stock.picking", [["state", "=", "done"]], ["id", "name", "date_done"])
        cambios = fechas_a_corregir(albaranes, completo=True)
        for id_albaran, nombre, actual, nueva in cambios:
            print(f"  {nombre}: {actual} -> {nueva} (UTC)")
            if aplicar:
                odoo.modificar("stock.picking", [id_albaran], {"date_done": nueva})
    if not cambios:
        print("Todas las fechas ya están en UTC: no hay nada que cambiar.")
    elif aplicar:
        print(f"Corregidos {len(cambios)} albaranes.")
    else:
        print(f"{len(cambios)} albaranes por corregir. Para cambiarlos: --aplicar")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
