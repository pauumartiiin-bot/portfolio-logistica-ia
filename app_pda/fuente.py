"""Capa: integración. De dónde salen los datos del ERP para la PDA: la exportación CSV o Odoo en solo lectura.

Las dos fuentes tienen la misma forma (`leer()`): leen los artículos, el stock y los movimientos con el adaptador
común, la configuración de la demo (mínimos, calendario y puesta en marcha, siempre del CSV: no es del ERP) y
calculan las llegadas con el disparador. Lo guardan para no repetir el trabajo en cada pantalla:
- la del CSV, mientras los archivos no cambien;
- la de Odoo, un minuto: una entrada validada aparece en la PDA como mucho un minuto después.
"""

import threading
import time
from collections.abc import Callable
from pathlib import Path

import httpx

from comun.adaptadores import csv_adapter, odoo_adapter
from comun.modelo import Articulo, DatosErp, HojaNegativos, ModeloInmutable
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


ARCHIVOS_NEGATIVOS = ("articulos.csv", "movimientos.csv", "stock.csv", "ubicaciones.csv", "proveedores.csv", "hojas_negativos.csv")


class DatosDeNegativos(ModeloInmutable):
    datos: DatosErp
    hojas: tuple[HojaNegativos, ...]


class FuenteNegativos:
    """Las hojas de negativos y los datos de la demo 02, siempre del CSV: en Odoo están en otra base (motodemo02)."""

    def __init__(self, carpeta: Path) -> None:
        self._carpeta = carpeta
        self._leido: tuple[tuple[float, ...], DatosDeNegativos] | None = None

    def leer(self) -> DatosDeNegativos:
        firma = tuple((self._carpeta / nombre).stat().st_mtime for nombre in ARCHIVOS_NEGATIVOS)
        if self._leido is None or self._leido[0] != firma:
            datos = csv_adapter.leer_negativos(self._carpeta)
            hojas = csv_adapter.leer_hojas_negativos(self._carpeta / "hojas_negativos.csv")
            self._leido = (firma, DatosDeNegativos(datos=datos, hojas=hojas))
        return self._leido[1]


SEGUNDOS_EN_MEMORIA = 60
SEGUNDOS_ANTES_DE_REINTENTAR = 10
VARIABLE_BASE_ODOO = "ODOO_DB_LLEGADAS"
VARIABLE_CLAVE_ODOO = "ODOO_API_KEY_LECTURA_LLEGADAS"
FALLOS_DE_ODOO = (odoo_adapter.ErrorOdoo, httpx.HTTPError)


class SinDatosDelErp(RuntimeError):
    """Odoo no responde y no hay nada leído antes que enseñar."""


class FuenteOdoo:
    """Lee de motodemo03 con la clave de lectura. La configuración de la herramienta sigue en `carpeta`.

    Si Odoo deja de responder (red caída, clave caducada), sigue con lo último que leyó y lo dice en `aviso`.
    Varias pantallas a la vez no leen Odoo a la vez: la lectura va bajo un cerrojo.
    """

    def __init__(
        self,
        carpeta: Path,
        crear_lector: Callable[[], odoo_adapter.Lector] | None = None,
        segundos: float | None = None,
    ) -> None:
        self._carpeta = carpeta
        self._crear_lector = crear_lector or (lambda: odoo_adapter.LectorOdoo.desde_env(VARIABLE_BASE_ODOO, VARIABLE_CLAVE_ODOO))
        self._segundos = segundos
        self._lector: odoo_adapter.Lector | None = None
        self._cerrojo = threading.Lock()
        self._leido_a: float | None = None
        self._fallo_a: float | None = None
        self._datos: DatosDeLaPda | None = None
        self.aviso: str | None = None

    def _caducado(self) -> bool:
        segundos = SEGUNDOS_EN_MEMORIA if self._segundos is None else self._segundos
        return self._leido_a is None or time.monotonic() - self._leido_a >= segundos

    def _leer_de_odoo(self) -> DatosDeLaPda:
        if self._lector is None:
            self._lector = self._crear_lector()  # uno solo para toda la app: no abre una conexión por pantalla
        datos = odoo_adapter.leer_llegadas(self._lector)
        config = configuracion.leer(self._carpeta)
        return DatosDeLaPda(datos=datos, configuracion=config, llegadas=disparador.llegadas(datos, config.minimos))

    def leer(self) -> DatosDeLaPda:
        with self._cerrojo:
            if self._datos is not None and not self._caducado():
                return self._datos
            if self._datos is None and self._fallo_a is not None and time.monotonic() - self._fallo_a < SEGUNDOS_ANTES_DE_REINTENTAR:
                raise SinDatosDelErp(self.aviso or "Odoo no responde")
            try:
                self._datos = self._leer_de_odoo()
                self.aviso = None
            except FALLOS_DE_ODOO as error:
                desde = "nunca" if self._datos is None else f"las {time.strftime('%H:%M')}"
                self.aviso = f"Datos del ERP sin actualizar ({error}). Último intento: {desde}."
                self._fallo_a = time.monotonic()
                if self._datos is None:
                    raise SinDatosDelErp(str(error)) from error
            self._leido_a = time.monotonic()
            return self._datos
