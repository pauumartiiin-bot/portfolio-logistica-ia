"""Capa: lógica. Una frase por línea de la hoja para la oficina, con una plantilla y sin IA.

Todo lo que dice ya está en el resultado de las reglas (veredicto, documentos y unidades), así que no hace
falta un modelo de lenguaje: con plantilla es gratis, sale igual cada vez y no puede inventar nada (regla 2).
"""

from demos.demo_02_conciliacion_negativos.conciliacion import (
    ConciliacionArticulo,
    Explicacion,
    Opcion,
    OrigenExplicacion,
    Prevision,
    Veredicto,
)

CODIGO_DESCONOCIDO = "El código no existe en el ERP: compruébalo con la oficina."
SIN_PUNTO = " Sin punto de partida fiable."
MAXIMO_CITAS = 3


def _n(valor: float) -> str:
    return str(int(valor)) if float(valor).is_integer() else f"{valor:g}"


def _plural(cantidad: float, singular: str, plural: str) -> str:
    return singular if abs(cantidad) == 1 else plural


def _opcion(opcion: Opcion) -> str:
    return ", ".join(f"{e.referencia} ({_n(e.unidades)})" for e in opcion)


def _documentos(opciones: tuple[Opcion, ...]) -> str:
    return " o ".join(_opcion(o) for o in opciones)


def _cita(movimiento) -> str:
    signo = "+" if movimiento.cantidad > 0 else ""
    base = f" de {movimiento.documento_base}" if movimiento.documento_base else ""
    return f"{movimiento.documento}{base} ({signo}{_n(movimiento.cantidad)})"


def _citas(movimientos) -> str:
    """Las últimas, para que la frase quepa en una línea de la hoja."""
    ultimas = ", ".join(_cita(m) for m in movimientos[-MAXIMO_CITAS:])
    resto = len(movimientos) - MAXIMO_CITAS
    return f"{ultimas} y {resto} más" if resto > 0 else ultimas


def _explica(opciones) -> str:
    return "explica" if len(opciones) == 1 else "explicaría"


def _antes(r: ConciliacionArticulo) -> str:
    stock = f"{_n(r.stock_erp)} en el ERP"
    if r.prevision == Prevision.YA_RESUELTO:
        tras = f" Desde la exportación: {_citas(r.movimientos_tras_exportar)}." if r.movimientos_tras_exportar else ""
        return f"Ya no está en negativo ({stock}).{tras}"
    if r.prevision == Prevision.EXPLICADO and len(r.opciones_previas) == 1:
        texto = f"{stock}: lo explica {_documentos(r.opciones_previas)}. Comprueba si llegó y falta registrarlo."
    elif r.prevision == Prevision.EXPLICADO:
        texto = f"{stock}: lo explicaría {_documentos(r.opciones_previas)}. Comprueba cuál llegó."
    elif r.prevision == Prevision.PARCIAL:
        explicado = sum(e.unidades for e in r.opciones_previas[0])
        queda = -r.stock_erp - explicado
        texto = f"{stock}: {_documentos(r.opciones_previas)} {_explica(r.opciones_previas)} {_n(explicado)} y {_plural(queda, 'queda', 'quedan')} {_n(queda)} sin documento."
    elif r.prevision == Prevision.POR_CONTAR:
        a_favor = [m for m in r.historial.pendientes if m.cantidad > 0]
        total = sum(m.cantidad for m in a_favor)
        referencias = ", ".join(m.documento_base or m.documento for m in a_favor)
        verbo = _plural(r.fisico_esperado, "debería quedar", "deberían quedar")
        texto = f"{stock}: hay {_n(total)} pendientes ({referencias}). Si llegó todo, {verbo} {_n(r.fisico_esperado)}."
    else:
        texto = f"{stock} y nada pendiente que lo explique: hay que contar."
    return texto + (SIN_PUNTO if r.sin_punto_de_partida else "")


def _patron(explicacion: Explicacion) -> str:
    if explicacion.origen == OrigenExplicacion.VARIANTE_CRUZADA:
        return f"Posible variante cruzada con {explicacion.variante} ({_n(explicacion.unidades)})"
    return f"{_n(explicacion.unidades)} en devoluciones sin devolución registrada"


def _despues(r: ConciliacionArticulo) -> str:
    if r.veredicto == Veredicto.SIN_CONTAR:
        return "Está en la hoja pero no se ha contado."
    if r.veredicto == Veredicto.YA_RESUELTO:
        return f"Contado {_n(r.fisico)}, lo mismo que el ERP: ya cuadra."
    if r.veredicto == Veredicto.RECUENTO_DUDOSO:
        return f"Contado {_n(r.fisico)}, más de lo que ha entrado nunca: repite el recuento."
    diferencia = abs(r.diferencia)
    verbo = _plural(diferencia, "falta", "faltan") if r.diferencia > 0 else "en el ERP " + _plural(diferencia, "sobra", "sobran")
    base = f"Contado {_n(r.fisico)} frente a {_n(r.stock_erp)} en el ERP: {verbo} {_n(diferencia)}"
    if r.veredicto == Veredicto.SIN_EXPLICAR:
        return f"{base} sin ningún documento que lo explique." + (SIN_PUNTO if r.sin_punto_de_partida else "")
    if r.veredicto == Veredicto.EXPLICADO:
        verbo_documento = "Lo explica" if len(r.opciones) == 1 else "Lo explicaría"
        return f"{base}. {verbo_documento} {_documentos(r.opciones)}."
    partes = []
    if r.opciones:
        partes.append(f"{_documentos(r.opciones)} {_explica(r.opciones)} {_n(sum(e.unidades for e in r.opciones[0]))}")
    partes += [_patron(p) for p in r.patrones]
    resto = f" y {_plural(r.sin_explicar, 'queda', 'quedan')} {_n(r.sin_explicar)} sin explicar" if r.sin_explicar else ""
    return f"{base}. {'; '.join(partes)}{resto}." + (SIN_PUNTO if r.sin_punto_de_partida else "")


def resumir(r: ConciliacionArticulo) -> str:
    """Antes del recuento resume la previsión; después, el veredicto."""
    if r.articulo is None:
        return CODIGO_DESCONOCIDO
    return _antes(r) if r.veredicto is None else _despues(r)
