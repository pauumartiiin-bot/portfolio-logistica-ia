"""Capa: diseño. Modelo de la demo 03: avisos de llegada, respuestas de la tienda y listas de bajada.

No va en el modelo común porque no lo entrega ningún adaptador: lo producen las reglas de la demo y lo guarda
la web app fuera del ERP. Del modelo común solo se usa `Articulo.familia`.
Todo es inmutable: responder a un aviso crea un aviso nuevo con la respuesta añadida (`Aviso.con_respuesta`).
No se usa `model_copy(update=…)` para eso, porque no vuelve a comprobar el aviso.
"""

from collections import Counter
from collections.abc import Iterable
from datetime import date, time
from enum import StrEnum
from typing import Annotated, Any, Self

from pydantic import BeforeValidator, Field, NaiveDatetime, field_validator, model_validator

from comun.modelo import CodigoObligatorio, ModeloInmutable, NumeroFinito


def _sin_booleanos(valor: Any) -> Any:
    if isinstance(valor, bool):
        raise ValueError("una cantidad no puede ser verdadero o falso")
    return valor


UnidadesPedidas = Annotated[int, Field(gt=0), BeforeValidator(_sin_booleanos)]
"""Unidades enteras. Acepta «3» (lo que envía un formulario) y 3.0, pero rechaza 2.5 y `True` en vez de convertirlos."""


def _repetidos(codigos: Iterable[str]) -> list[str]:
    return sorted(codigo for codigo, veces in Counter(codigos).items() if veces > 1)


class TipoAviso(StrEnum):
    NUEVO = "nuevo"
    """Primera entrada del modelo."""
    VARIANTE_NUEVA = "variante_nueva"
    """El modelo ya había entrado, pero esta talla o color no."""
    REPOSICION = "reposicion"
    """La variante ya había entrado y su stock de antes era 0 o menor que el mínimo de la familia."""


class Respuesta(StrEnum):
    LO_PIDO = "lo_pido"
    YA_LO_TENGO = "ya_lo_tengo"
    NO_LO_QUIERO = "no_lo_quiero"


class VarianteAvisada(ModeloInmutable):
    """Una talla y color de un aviso, con lo que justificó avisar. `stock_antes` es el total del ERP (unificado)."""

    ref_interna: CodigoObligatorio
    talla: CodigoObligatorio
    color: CodigoObligatorio
    tipo: TipoAviso
    stock_antes: NumeroFinito
    unidades_recibidas: NumeroFinito = Field(gt=0)
    documentos: tuple[CodigoObligatorio, ...] = Field(min_length=1)
    """Las entradas que la hicieron saltar: el aviso solo cita documentos que existen."""


class LineaPeticion(ModeloInmutable):
    ref_interna: CodigoObligatorio
    cantidad: UnidadesPedidas


class RespuestaTienda(ModeloInmutable):
    """Lo que contesta la tienda a las variantes que tenía pendientes. Si es «lo pido», es una petición."""

    respuesta: Respuesta
    fecha: NaiveDatetime
    variantes: tuple[CodigoObligatorio, ...] = Field(min_length=1)
    lineas: tuple[LineaPeticion, ...] = ()

    @model_validator(mode="after")
    def _comprobar_lineas(self) -> Self:
        if self.respuesta == Respuesta.LO_PIDO and not self.lineas:
            raise ValueError("«lo pido» necesita cantidades por variante")
        if self.respuesta != Respuesta.LO_PIDO and self.lineas:
            raise ValueError(f"«{self.respuesta}» no pide unidades")
        if repetidas := _repetidos(self.variantes):
            raise ValueError(f"La respuesta repite variantes: {', '.join(repetidas)}")
        refs = [linea.ref_interna for linea in self.lineas]
        if repetidas := _repetidos(refs):
            raise ValueError(f"La petición repite variantes: {', '.join(repetidas)}")
        if ajenas := sorted(set(refs) - set(self.variantes)):
            raise ValueError(f"Se piden variantes que no se están respondiendo: {', '.join(ajenas)}")
        if self.lineas and (sin_cantidad := sorted(set(self.variantes) - set(refs))):
            # Si no, la variante quedaría respondida sin cantidad y desaparecería de las pendientes.
            raise ValueError(f"«lo pido» sin cantidad para: {', '.join(sin_cantidad)}")
        return self


class Aviso(ModeloInmutable):
    """Un aviso por modelo. Una entrada nueva del mismo modelo lo actualiza; no se crea otro."""

    modelo: CodigoObligatorio
    descripcion: str
    familia: str | None = None
    variantes: tuple[VarianteAvisada, ...] = Field(min_length=1)
    creado: NaiveDatetime
    actualizado: NaiveDatetime
    respuestas: tuple[RespuestaTienda, ...] = ()

    @model_validator(mode="after")
    def _comprobar_coherencia(self) -> Self:
        refs = [v.ref_interna for v in self.variantes]
        if repetidas := _repetidos(refs):
            raise ValueError(f"El aviso de {self.modelo} repite variantes: {', '.join(repetidas)}")
        if self.actualizado < self.creado:
            raise ValueError("Un aviso no se puede actualizar antes de crearse")
        respondidas = [ref for r in self.respuestas for ref in r.variantes]
        if ajenas := sorted(set(respondidas) - set(refs)):
            raise ValueError(f"Hay respuestas a variantes que no están en el aviso: {', '.join(ajenas)}")
        if dobles := _repetidos(respondidas):
            raise ValueError(f"Variantes respondidas dos veces: {', '.join(dobles)}")
        if any(r.fecha < self.creado for r in self.respuestas):
            raise ValueError("Una respuesta no puede ser anterior al aviso")
        return self

    def con_respuesta(self, respuesta: RespuestaTienda) -> "Aviso":
        """Un aviso nuevo con la respuesta añadida, comprobado entero. El original no cambia."""
        return Aviso.model_validate(self.model_dump() | {"respuestas": (*self.respuestas, respuesta)})

    @property
    def pendientes(self) -> tuple[VarianteAvisada, ...]:
        respondidas = {ref for r in self.respuestas for ref in r.variantes}
        return tuple(v for v in self.variantes if v.ref_interna not in respondidas)

    @property
    def esta_pendiente(self) -> bool:
        return bool(self.pendientes)


class Franja(ModeloInmutable):
    """Una bajada acordada. Lo pedido hasta `hora_corte` baja a `hora_bajada`; lo de después, en la siguiente."""

    nombre: CodigoObligatorio
    hora_corte: time
    hora_bajada: time

    @field_validator("hora_corte", "hora_bajada")
    @classmethod
    def _sin_zona_horaria(cls, hora: time) -> time:
        if hora.tzinfo is not None:
            raise ValueError("las horas de una franja van sin zona horaria")
        return hora

    @model_validator(mode="after")
    def _corte_antes_de_bajar(self) -> Self:
        if self.hora_corte >= self.hora_bajada:
            raise ValueError(f"La franja «{self.nombre}» tiene que tener la hora de corte antes de la de bajada")
        return self


class LineaBajada(ModeloInmutable):
    modelo: CodigoObligatorio
    ref_interna: CodigoObligatorio
    talla: CodigoObligatorio
    color: CodigoObligatorio
    cantidad: UnidadesPedidas


class ListaBajada(ModeloInmutable):
    """Lo que el almacén baja a la tienda en una franja de un día. Las peticiones de una misma variante se suman."""

    fecha: date
    franja: CodigoObligatorio
    lineas: tuple[LineaBajada, ...]

    @model_validator(mode="after")
    def _sin_variantes_repetidas(self) -> Self:
        if repetidas := _repetidos(linea.ref_interna for linea in self.lineas):
            raise ValueError(f"La lista de bajada repite variantes: {', '.join(repetidas)}")
        return self
