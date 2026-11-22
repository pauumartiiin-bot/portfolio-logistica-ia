"""Capa: diseño. Modelo de datos común: lo que la lógica conoce, venga de CSV o de Odoo.

Solo describe los datos; las reglas van en la lógica de cada demo.
Las referencias entre objetos son por código (`ref_interna`, `numero`), nunca por ids de un ERP.
"""

from datetime import date
from collections import Counter
from enum import StrEnum
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, NaiveDatetime, model_validator


class ModeloInmutable(BaseModel):
    model_config = ConfigDict(frozen=True)


class EstadoEntrada(StrEnum):
    BORRADOR = "borrador"
    CONTABILIZADA = "contabilizada"


class Comparacion(StrEnum):
    PEDIDO_ALBARAN = "pedido_albaran"
    ALBARAN_ENTRADA = "albaran_entrada"
    PEDIDO_ENTRADA = "pedido_entrada"
    ENTRADA_STOCK = "entrada_stock"


class Gravedad(StrEnum):
    INFORMATIVA = "informativa"
    AVISO = "aviso"
    GRAVE = "grave"


class OrigenPosible(StrEnum):
    MATERIAL = "material"
    DOCUMENTO = "documento"
    REGISTRO = "registro"
    STOCK_PREVIO = "stock_previo"


class AccionDecision(StrEnum):
    ACEPTAR = "aceptar"
    CORREGIR_ENTRADA = "corregir_entrada"
    APARTAR = "apartar"
    DEVOLVER = "devolver"
    CONSULTAR_PROVEEDOR = "consultar_proveedor"


CodigoObligatorio = Annotated[str, Field(min_length=1)]
"""Un código vacío suele ser una celda en blanco de una exportación: se rechaza al leerla."""
NumeroFinito = Annotated[float, Field(allow_inf_nan=False)]
"""Sin `nan` ni infinitos: un solo `nan` estropearía cualquier suma del historial."""


class TipoMovimiento(StrEnum):
    ENTRADA_COMPRA = "entrada_compra"
    SALIDA_VENTA = "salida_venta"
    TRASPASO_ENTRADA = "traspaso_entrada"
    TRASPASO_SALIDA = "traspaso_salida"
    DEVOLUCION_CLIENTE = "devolucion_cliente"
    DEVOLUCION_PROVEEDOR = "devolucion_proveedor"
    AJUSTE = "ajuste"


TIPOS_QUE_SUMAN = frozenset(
    {TipoMovimiento.ENTRADA_COMPRA, TipoMovimiento.TRASPASO_ENTRADA, TipoMovimiento.DEVOLUCION_CLIENTE}
)
TIPOS_QUE_RESTAN = frozenset({TipoMovimiento.SALIDA_VENTA, TipoMovimiento.TRASPASO_SALIDA, TipoMovimiento.DEVOLUCION_PROVEEDOR})


class Canal(StrEnum):
    """Por dónde sale una venta. Un traspaso no es un canal: es otro tipo de movimiento."""

    WEB = "web"
    TIENDA = "tienda"


class EstadoMovimiento(StrEnum):
    HECHO = "hecho"
    """Ya cuenta en el stock del ERP."""
    PENDIENTE = "pendiente"
    """Documentado pero sin registrar: pedido por entrar, traspaso en tránsito, devolución sin validar."""


class Proveedor(ModeloInmutable):
    codigo: str
    nombre: str


class Articulo(ModeloInmutable):
    ref_interna: str
    ref_proveedor: str | None = None
    descripcion: str
    talla: str
    color: str
    ean: str | None = None
    proveedor: str | None = None
    modelo: str | None = None
    """Agrupa las variantes de un mismo producto; sin él no se distingue «color distinto» de «otra línea»."""
    familia: str | None = None
    """Tipo de producto (cascos, chaquetas…). La demo 03 le asocia un stock mínimo; las demos 01 y 02 no la usan."""


class Ubicacion(ModeloInmutable):
    codigo: str
    almacen: str


class LineaPedido(ModeloInmutable):
    ref_interna: str
    cantidad: float


class PedidoCompra(ModeloInmutable):
    numero: str
    proveedor: str
    almacen: str
    lineas: tuple[LineaPedido, ...]


class LineaAlbaran(ModeloInmutable):
    """Sale de un documento del proveedor: cualquier dato que no se lea con seguridad queda en None."""

    ref_proveedor: str | None = None
    ean: str | None = None
    descripcion: str | None = None
    talla: str | None = None
    color: str | None = None
    cantidad: float | None = None
    campos_dudosos: tuple[str, ...] = ()


class Albaran(ModeloInmutable):
    numero: str | None = None
    proveedor: str | None = None
    pedido_base: str | None = None
    lineas: tuple[LineaAlbaran, ...]
    campos_dudosos: tuple[str, ...] = ()


class LineaEntrada(ModeloInmutable):
    ref_interna: str
    cantidad: float
    ubicacion: str


class Entrada(ModeloInmutable):
    numero: str
    estado: EstadoEntrada
    pedido_base: str | None = None
    lineas: tuple[LineaEntrada, ...]


class StockUbicacion(ModeloInmutable):
    ref_interna: str
    ubicacion: str
    cantidad: float


class MovimientoStock(ModeloInmutable):
    """Una línea del historial de un artículo en un almacén del ERP.

    `cantidad` lleva signo: positiva si entra en el almacén y negativa si sale, para poder sumar el historial.
    Las fechas van sin zona horaria, y el modelo rechaza las que la traen: mezclarlas falla al ordenar.
    """

    fecha: NaiveDatetime
    ref_interna: CodigoObligatorio
    almacen: CodigoObligatorio
    tipo: TipoMovimiento
    cantidad: NumeroFinito
    documento: CodigoObligatorio
    estado: EstadoMovimiento = EstadoMovimiento.HECHO
    canal: Canal | None = None
    documento_base: str | None = None

    @model_validator(mode="after")
    def _comprobar_coherencia(self) -> Self:
        if self.cantidad == 0:
            raise ValueError("un movimiento no puede ser de cero unidades")
        if self.tipo in TIPOS_QUE_SUMAN and self.cantidad < 0:
            raise ValueError(f"un movimiento de tipo «{self.tipo}» tiene que sumar")
        if self.tipo in TIPOS_QUE_RESTAN and self.cantidad > 0:
            raise ValueError(f"un movimiento de tipo «{self.tipo}» tiene que restar")
        if self.canal is not None and self.tipo != TipoMovimiento.SALIDA_VENTA:
            raise ValueError("solo una venta tiene canal")
        return self


class LineaHojaNegativos(ModeloInmutable):
    """`codigo` es lo que trae la hoja: puede no existir en el ERP, y eso lo decide la lógica."""

    codigo: CodigoObligatorio
    descripcion: str
    stock_actual: NumeroFinito


class HojaNegativos(ModeloInmutable):
    """Lo que pasa la oficina: artículos con stock negativo de un almacén, agrupados por tipo de producto."""

    nombre: str
    almacen: str
    fecha_exportacion: NaiveDatetime
    lineas: tuple[LineaHojaNegativos, ...]

    @model_validator(mode="after")
    def _sin_codigos_repetidos(self) -> Self:
        veces = Counter(linea.codigo for linea in self.lineas)
        repetidos = sorted(codigo for codigo, n in veces.items() if n > 1)
        if repetidos:
            raise ValueError(f"La hoja «{self.nombre}» repite códigos: {', '.join(repetidos)}")
        return self


class LineaRecuento(ModeloInmutable):
    """`zona` es física (almacén, tienda, devoluciones): el ERP no la conoce, solo ve el total del almacén."""

    codigo: CodigoObligatorio
    zona: CodigoObligatorio
    cantidad: NumeroFinito = Field(ge=0)


class Recuento(ModeloInmutable):
    """Lo que la persona ha contado para una hoja de negativos."""

    hoja: str
    fecha: NaiveDatetime
    lineas: tuple[LineaRecuento, ...]


class Discrepancia(ModeloInmutable):
    comparacion: Comparacion
    tipo: str
    linea: str
    esperado: str | None = None
    recibido: str | None = None
    gravedad: Gravedad
    origen_posible: tuple[OrigenPosible, ...] = ()
    explicacion: str = ""
    pregunta_proveedor: str = ""


class Decision(ModeloInmutable):
    accion: AccionDecision
    nota: str = ""
    fecha: date


class DatosErp(ModeloInmutable):
    """Lo que un adaptador entrega a la lógica, venga de CSV o de Odoo. `stock` es el stock actual.

    `movimientos` es el historial y lo pendiente; la demo 01 no lo usa y queda vacío.
    """

    proveedores: tuple[Proveedor, ...]
    articulos: tuple[Articulo, ...]
    ubicaciones: tuple[Ubicacion, ...]
    pedidos: tuple[PedidoCompra, ...]
    entradas: tuple[Entrada, ...]
    stock: tuple[StockUbicacion, ...]
    movimientos: tuple[MovimientoStock, ...] = ()
