"""Capa: lógica. Une las reglas de la demo 03 con el registro y el reloj: lo que necesitan las pantallas.

Las rutas no calculan nada: preguntan aquí. Aquí tampoco se decide ninguna regla: se llaman las de la Fase 2.
Una respuesta se comprueba entera (cantidades, variantes pendientes y reglas) antes de guardarse; si algo no
cuadra, no se guarda nada y la pantalla dice por qué. Comprobar y guardar va bajo un cerrojo: si dos móviles
responden a la vez al mismo aviso, el segundo ve la respuesta del primero y se rechaza.
"""

import threading
from datetime import date, datetime

from app_pda.fuente import DatosDeLaPda, FuenteCsv, FuenteOdoo
from app_pda.registro import Registro
from app_pda.reloj import Reloj
from comun.modelo import ModeloInmutable
from demos.demo_03_aviso_llegadas import avisos, bajada, resumen
from demos.demo_03_aviso_llegadas.bajada import Bajada
from demos.demo_03_aviso_llegadas.modelo import Aviso, LineaPeticion, ListaBajada, Respuesta, RespuestaTienda

PREFIJO_CANTIDAD = "cantidad_"
CANTIDAD_MAXIMA = 9999
"""Una tienda no pide 10.000 unidades de una talla: más es un error al teclear (y protege de números gigantes)."""


class ErrorDeRespuesta(ValueError):
    """La respuesta no se puede guardar; el mensaje es para la persona que la ha tecleado."""


class SinAviso(LookupError):
    """El modelo no tiene ningún aviso hasta ahora."""


class Estado(ModeloInmutable):
    ahora: datetime
    avisos: tuple[Aviso, ...]
    pendientes: int


def leer_cantidad(ref: str, texto: str) -> int:
    texto = texto.strip()
    if not texto:
        return 0
    if not texto.isascii() or not texto.isdecimal():
        raise ErrorDeRespuesta(f"La cantidad de {ref} tiene que ser un número entero, no «{texto[:12]}».")
    if len(texto) > len(str(CANTIDAD_MAXIMA)) or int(texto) > CANTIDAD_MAXIMA:
        raise ErrorDeRespuesta(f"La cantidad de {ref} es demasiado grande (como mucho, {CANTIDAD_MAXIMA}).")
    return int(texto)


class Servicio:
    def __init__(self, fuente: FuenteCsv | FuenteOdoo, registro: Registro, reloj: Reloj) -> None:
        self.fuente = fuente
        self.registro = registro
        self.reloj = reloj
        self._cerrojo = threading.Lock()
        self._ultimo_estado: tuple[tuple, Estado] | None = None

    def _datos(self) -> DatosDeLaPda:
        return self.fuente.leer()

    def _avisos(self, momento: datetime, respuestas: tuple[tuple[str, RespuestaTienda], ...]) -> tuple[Aviso, ...]:
        datos = self._datos()
        return avisos.avisos_en(
            momento, datos.llegadas, respuestas, datos.articulos, desde=datos.configuracion.puesta_en_marcha
        )

    def estado(self) -> Estado:
        """Se recalcula solo si cambian los datos, la hora o las respuestas: una pantalla lo pide varias veces."""
        ahora = self.reloj.ahora()
        respuestas = self.registro.respuestas()
        clave = (id(self._datos()), ahora, respuestas)
        if self._ultimo_estado is None or self._ultimo_estado[0] != clave:
            lista = self._avisos(ahora, respuestas)
            self._ultimo_estado = (clave, Estado(ahora=ahora, avisos=lista, pendientes=avisos.pendientes_de_revisar(lista)))
        return self._ultimo_estado[1]

    def resumen_del_dia(self) -> str:
        """La frase de la pantalla de inicio: por plantilla, sin IA (D-042)."""
        estado = self.estado()
        return resumen.del_dia(estado.avisos, estado.ahora)

    def avisos_del_modelo(self, modelo: str) -> tuple[Aviso, ...]:
        delmodelo = tuple(a for a in self.estado().avisos if a.modelo == modelo)
        if not delmodelo:
            raise SinAviso(modelo)
        return delmodelo

    def _peticion(self, aviso: Aviso, cantidades: dict[str, str]) -> tuple[tuple[str, ...], tuple[LineaPeticion, ...]]:
        pendientes = {v.ref_interna for v in aviso.pendientes}
        pedidas = {ref: leer_cantidad(ref, texto) for ref, texto in cantidades.items()}
        if ajenas := sorted(ref for ref, n in pedidas.items() if n and ref not in pendientes):
            raise ErrorDeRespuesta(f"No se puede pedir lo que no está pendiente: {', '.join(ajenas)}.")
        lineas = tuple(
            LineaPeticion(ref_interna=v.ref_interna, cantidad=pedidas[v.ref_interna])
            for v in aviso.pendientes
            if pedidas.get(v.ref_interna)
        )
        if not lineas:
            raise ErrorDeRespuesta("Para pedir, marca al menos una cantidad.")
        return tuple(l.ref_interna for l in lineas), lineas

    def responder(self, modelo: str, accion: str, cantidades: dict[str, str]) -> RespuestaTienda:
        """Guarda la respuesta al aviso pendiente más reciente del modelo. `cantidades` va por referencia, en texto."""
        with self._cerrojo:
            return self._responder(modelo, accion, cantidades)

    def _responder(self, modelo: str, accion: str, cantidades: dict[str, str]) -> RespuestaTienda:
        try:
            tipo = Respuesta(accion)
        except ValueError as error:
            raise ErrorDeRespuesta(f"Acción desconocida: «{accion}».") from error
        pendientes = [a for a in self.avisos_del_modelo(modelo) if a.esta_pendiente]
        if not pendientes:
            raise ErrorDeRespuesta("Este modelo ya no tiene nada pendiente.")
        aviso = pendientes[-1]
        if tipo == Respuesta.LO_PIDO:
            variantes, lineas = self._peticion(aviso, cantidades)
        else:
            variantes, lineas = tuple(v.ref_interna for v in aviso.pendientes), ()
        ahora = self.reloj.ahora()
        anteriores = self.registro.respuestas()
        try:
            respuesta = RespuestaTienda(respuesta=tipo, fecha=ahora, variantes=variantes, lineas=lineas)
            self._avisos(ahora, (*anteriores, (modelo, respuesta)))  # las reglas la aceptan antes de guardarla
        except ValueError as error:
            raise ErrorDeRespuesta(f"La respuesta no cuadra con el aviso: {error}") from error
        self.registro.guardar_respuesta(modelo, respuesta)
        return respuesta

    def listas(self) -> tuple[ListaBajada, ...]:
        datos = self._datos()
        respuestas = (r for _, r in self.registro.respuestas())
        return bajada.listas_de_bajada(respuestas, datos.articulos, datos.configuracion.calendario)

    def lista(self, dia: date, familia: str) -> ListaBajada | None:
        return next((l for l in self.listas() if l.dia == dia and l.familia == familia), None)

    def bajada_de(self, dia: date) -> Bajada:
        return bajada.bajada_de(dia, self._datos().configuracion.calendario)

    def donde_entraria(self) -> tuple[date, Bajada]:
        """Lista en la que entraría una petición hecha ahora y cuándo se bajaría."""
        dia = bajada.lista_de(self.reloj.ahora(), self._datos().configuracion.calendario)
        return dia, self.bajada_de(dia)

    def marcar_bajada(self, dia: date, familia: str) -> None:
        self.registro.marcar_bajada(dia, familia, self.reloj.ahora())

    def siguiente_llegada(self) -> datetime | None:
        ahora = self.reloj.ahora()
        return min((l.fecha for l in self._datos().llegadas if l.fecha > ahora), default=None)
