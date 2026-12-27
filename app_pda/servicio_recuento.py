"""Capa: lógica. El recuento de las hojas de negativos desde la PDA: qué se cuenta, qué falta y cuándo se cierra.

No hay reglas nuevas de conciliación: la hoja ciega la prepara `hoja_de_recuento` y el veredicto lo da
`conciliar_hoja`, las mismas funciones de la demo 02. Aquí solo se decide lo propio de contar en la PDA:
- Un artículo sin nada escrito está «sin contar». Si tiene alguna zona escrita, las vacías valen 0 y se avisa.
- El resultado, que enseña la cifra del ERP, solo se calcula para las pantallas con el recuento terminado.
- Terminado el recuento, solo se puede volver a contar lo que lo necesita: lo no contado y lo dudoso.
Comprobar y guardar va bajo un cerrojo: dos móviles no pueden pisarse sin que la segunda persona lo vea.
"""

import threading
from datetime import datetime
from pathlib import Path

from app_pda.fuente import FuenteNegativos
from app_pda.registro import Registro
from app_pda.reloj import Reloj
from app_pda.servicio import leer_cantidad
from comun.modelo import HojaNegativos, LineaRecuento, ModeloInmutable, Recuento
from demos.demo_02_conciliacion_negativos import registro as validados
from demos.demo_02_conciliacion_negativos.conciliacion import ConciliacionArticulo, Veredicto, conciliar_hoja
from demos.demo_02_conciliacion_negativos.recuento import LineaHojaRecuento, MotivoRecuento, hoja_de_recuento


class ErrorDeRecuento(ValueError):
    """No se puede guardar o terminar; el mensaje es para la persona que cuenta."""


class CambioAjeno(ErrorDeRecuento):
    """Otra persona ha guardado el mismo artículo mientras tanto."""


class SinHoja(LookupError):
    """No hay ninguna hoja (o ningún artículo en ella) con ese nombre."""


class ArticuloPorContar(ModeloInmutable):
    """Una línea de la hoja ciega con lo que ya se ha contado. No lleva la cifra del ERP."""

    codigo: str
    descripcion: str
    otra_variante: bool
    zonas: tuple[tuple[str, int | None], ...]
    """Zona y cantidad; `None` es que no se ha escrito nada, que no es lo mismo que 0."""

    @property
    def contado(self) -> bool:
        return any(cantidad is not None for _, cantidad in self.zonas)

    @property
    def zonas_vacias(self) -> tuple[str, ...]:
        """Solo si está contado: las zonas que la herramienta tomará como 0."""
        return tuple(zona for zona, cantidad in self.zonas if cantidad is None) if self.contado else ()

    @property
    def version(self) -> str:
        """Lo que se veía al abrir la pantalla: si al guardar es otra cosa, alguien ha contado entre medias."""
        return "|".join("" if cantidad is None else str(cantidad) for _, cantidad in self.zonas)


class HojaEnCurso(ModeloInmutable):
    hoja: HojaNegativos
    articulos: tuple[ArticuloPorContar, ...]
    fecha: datetime | None
    """La del último número guardado: los movimientos de después no los ha visto quien cuenta."""
    terminada: datetime | None

    @property
    def contados(self) -> int:
        return sum(a.contado for a in self.articulos)

    @property
    def sin_contar(self) -> tuple[ArticuloPorContar, ...]:
        return tuple(a for a in self.articulos if not a.contado)

    @property
    def incompletos(self) -> tuple[ArticuloPorContar, ...]:
        return tuple(a for a in self.articulos if a.zonas_vacias)

    @property
    def recuento(self) -> Recuento | None:
        if self.fecha is None:
            return None
        return Recuento(
            hoja=self.hoja.nombre,
            fecha=self.fecha,
            lineas=tuple(
                LineaRecuento(codigo=a.codigo, zona=zona, cantidad=cantidad or 0)
                for a in self.articulos
                if a.contado
                for zona, cantidad in a.zonas
            ),
        )


class ServicioRecuento:
    def __init__(self, fuente: FuenteNegativos, registro: Registro, reloj: Reloj, archivo_validados: Path) -> None:
        self._fuente = fuente
        self._registro = registro
        self._reloj = reloj
        self._archivo_validados = archivo_validados
        self._cerrojo = threading.Lock()

    def hojas(self) -> tuple[HojaEnCurso, ...]:
        return tuple(self._en_curso(hoja) for hoja in self._fuente.leer().hojas)

    def por_terminar(self) -> int:
        cerradas = self._registro.recuentos_terminados()
        return sum((h.nombre, h.fecha_exportacion) not in cerradas for h in self._fuente.leer().hojas)

    def hoja(self, nombre: str) -> HojaEnCurso:
        hoja = next((h for h in self._fuente.leer().hojas if h.nombre == nombre), None)
        if hoja is None:
            raise SinHoja(f"No hay ninguna hoja «{nombre}».")
        return self._en_curso(hoja)

    def _en_curso(self, hoja: HojaNegativos) -> HojaEnCurso:
        conteos = self._registro.conteos(hoja.nombre, hoja.fecha_exportacion)

        def articulo(linea: LineaHojaRecuento) -> ArticuloPorContar:
            _, cantidades = conteos.get(linea.codigo, (None, {}))
            return ArticuloPorContar(
                codigo=linea.codigo,
                descripcion=linea.descripcion,
                otra_variante=linea.motivo == MotivoRecuento.MISMO_MODELO,
                zonas=tuple((zona, cantidades.get(zona)) for zona in linea.zonas),
            )

        articulos = tuple(articulo(linea) for linea in hoja_de_recuento(hoja, self._fuente.leer().datos))
        de_la_hoja = {a.codigo for a in articulos if a.contado}
        return HojaEnCurso(
            hoja=hoja,
            articulos=articulos,
            fecha=max((fecha for codigo, (fecha, _) in conteos.items() if codigo in de_la_hoja), default=None),
            terminada=self._registro.recuentos_terminados().get((hoja.nombre, hoja.fecha_exportacion)),
        )

    def articulo(self, nombre: str, codigo: str) -> ArticuloPorContar:
        encontrado = next((a for a in self.hoja(nombre).articulos if a.codigo == codigo), None)
        if encontrado is None:
            raise SinHoja(f"«{codigo}» no está en la hoja «{nombre}».")
        return encontrado

    def se_puede_contar(self, nombre: str, codigo: str) -> bool:
        return codigo in self.contables(self.hoja(nombre))

    def contables(self, en_curso: HojaEnCurso) -> frozenset[str]:
        """Todo, mientras no se termine. Después, solo lo que no se contó y lo que hay que repetir por dudoso."""
        if en_curso.terminada is None:
            return frozenset(a.codigo for a in en_curso.articulos)
        dudosos = {r.codigo for r in self._conciliar(en_curso) if r.veredicto == Veredicto.RECUENTO_DUDOSO}
        return frozenset(dudosos | {a.codigo for a in en_curso.sin_contar})

    def guardar(self, nombre: str, codigo: str, cantidades: dict[str, str], version: str) -> None:
        """`cantidades` va por zona, en texto; vacío es «no contado». Si todo está vacío, el artículo queda sin contar."""
        with self._cerrojo:
            en_curso = self.hoja(nombre)
            articulo = self.articulo(nombre, codigo)
            if codigo not in self.contables(en_curso):
                raise ErrorDeRecuento("Este recuento ya está terminado: no se puede cambiar.")
            if version != articulo.version:
                raise CambioAjeno("Otra persona ha contado este artículo mientras tanto. Revisa las cifras y vuelve a guardar.")
            zonas = {zona for zona, _ in articulo.zonas}
            if ajenas := sorted(set(cantidades) - zonas):
                raise ErrorDeRecuento(f"No existe la zona «{ajenas[0][:20]}».")
            contado = {zona: leer_cantidad(zona, texto) for zona, texto in cantidades.items() if texto.strip()}
            if not contado and not articulo.contado:
                raise ErrorDeRecuento("Escribe al menos una zona. Si no hay nada, pon 0.")
            if not contado and en_curso.terminada is not None:
                raise ErrorDeRecuento("El recuento ya está terminado: escribe lo que has contado.")
            self._registro.guardar_conteo(
                nombre, en_curso.hoja.fecha_exportacion, codigo, self._reloj.ahora(), contado
            )

    def terminar(self, nombre: str) -> None:
        with self._cerrojo:
            en_curso = self.hoja(nombre)
            if en_curso.terminada is not None:
                return  # un doble toque: ya está hecho
            if not en_curso.contados:
                raise ErrorDeRecuento("Todavía no se ha contado nada.")
            self._registro.terminar_recuento(nombre, en_curso.hoja.fecha_exportacion, self._reloj.ahora())

    def resultado(self, nombre: str) -> tuple[ConciliacionArticulo, ...]:
        """El veredicto por artículo. Con el recuento abierto no se da: enseña la cifra del ERP."""
        en_curso = self.hoja(nombre)
        if en_curso.terminada is None:
            raise ErrorDeRecuento("El resultado sale al terminar el recuento.")
        return self._conciliar(en_curso)

    def _conciliar(self, en_curso: HojaEnCurso) -> tuple[ConciliacionArticulo, ...]:
        hoja = en_curso.hoja
        referencias = validados.referencias(
            validados.leer(self._archivo_validados), hoja.almacen, antes_de=hoja.fecha_exportacion
        )
        return conciliar_hoja(hoja, self._fuente.leer().datos, en_curso.recuento, referencias)
