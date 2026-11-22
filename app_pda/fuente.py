"""Capa: integración. De dónde salen los datos del ERP para la PDA: por ahora, de la exportación CSV.

Lee los artículos, el stock y los movimientos con el adaptador común, la configuración de la demo (mínimos,
calendario y puesta en marcha) y calcula las llegadas con el disparador. Lo guarda mientras los archivos no cambien:
leer y calcular en cada petición sería lento sin necesidad. En la Fase 4 habrá una fuente de Odoo con la misma forma.
"""

from pathlib import Path

from comun.adaptadores import csv_adapter
from comun.modelo import Articulo, DatosErp, ModeloInmutable
from demos.demo_03_aviso_llegadas import configuracion, disparador
from demos.demo_03_aviso_llegadas.configuracion import Configuracion
from demos.demo_03_aviso_llegadas.disparador import Llegada

ARCHIVOS = ("articulos.csv", "movimientos.csv", "stock.csv", "familias.csv", "calendario.csv", "herramienta.csv")


class DatosDeLaPda(ModeloInmutable):
    datos: DatosErp
    configuracion: Configuracion
    llegadas: tuple[Llegada, ...]

    @property
    def articulos(self) -> tuple[Articulo, ...]:
        return self.datos.articulos


class FuenteCsv:
    def __init__(self, carpeta: Path) -> None:
        self._carpeta = carpeta
        self._firma: tuple[float, ...] | None = None
        self._datos: DatosDeLaPda | None = None

    def _firma_actual(self) -> tuple[float, ...]:
        """La hora de modificación de cada archivo: si cambia alguna, se vuelve a leer."""
        return tuple((self._carpeta / nombre).stat().st_mtime for nombre in ARCHIVOS)

    def leer(self) -> DatosDeLaPda:
        firma = self._firma_actual()
        if self._datos is None or firma != self._firma:
            datos = csv_adapter.leer_llegadas(self._carpeta)
            config = configuracion.leer(self._carpeta)
            self._datos = DatosDeLaPda(datos=datos, configuracion=config, llegadas=disparador.llegadas(datos, config.minimos))
            self._firma = firma
        return self._datos
