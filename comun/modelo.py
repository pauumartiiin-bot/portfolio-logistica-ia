"""Capa: diseño. Modelo de datos común: lo que la lógica conoce, venga de CSV o de Odoo.

Solo describe los datos; las reglas van en la lógica de cada demo.
Las referencias entre objetos son por código (`ref_interna`, `numero`), nunca por ids de un ERP.
"""

from datetime import date
from enum import StrEnum

from pydantic import BaseModel, ConfigDict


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
    """Lo que un adaptador entrega a la lógica, venga de CSV o de Odoo. `stock` es el stock actual."""

    proveedores: tuple[Proveedor, ...]
    articulos: tuple[Articulo, ...]
    ubicaciones: tuple[Ubicacion, ...]
    pedidos: tuple[PedidoCompra, ...]
    entradas: tuple[Entrada, ...]
    stock: tuple[StockUbicacion, ...]
