# Propuesta de mejora · Verificación de entradas en cadena

> Borrador de una página para un almacén ficticio (MotoDemo S.L.). Todas las cifras son orientativas y no proceden de ninguna empresa real.

## Problema
Al recibir mercancía, el ERP compara lo registrado con lo pedido, pero no con lo que dice el albarán ni con lo que llega. Si la entrada se crea copiando el pedido y no se corrigen las cantidades, el ERP da entrada a lo pedido aunque haya llegado otra cosa: otro color, otra talla, menos unidades o a otro almacén. El error se descubre en el recuento, cuando falta stock en tienda o cuando el proveedor factura.

## Quién lo sufre
- **Recepción de mercancía:** busca después el error en albaranes y movimientos.
- **Encargado de stock:** cuadra descuadres de inventario.
- **Compras:** reclama al proveedor tarde y sin pruebas claras.
- **Tienda:** vende sin stock o no encuentra la variante que el sistema dice tener.

## Horas al mes
[MÉTRICA?] horas al mes buscando y corrigiendo errores de entrada, con [MÉTRICA?] incidencias al mes. Estimación orientativa, pendiente de validar.

## Solución de primer nivel
Una pantalla de control antes de contabilizar la entrada:
- Lee el albarán con IA, sea texto o PDF.
- Lo cruza por variante con el pedido, la entrada en borrador y el stock del almacén.
- Avisa con gravedad, orígenes posibles y una pregunta lista para el proveedor.
- Nunca escribe en el ERP: la persona decide y su decisión queda registrada.

Prototipo funcionando con Odoo 20 Community, en solo lectura, y con exportaciones CSV de cualquier ERP. En 84 albaranes de prueba no perdió ninguna discrepancia ni inventó datos.

## Qué necesita
- **Acceso de solo lectura al ERP**, por API o con una exportación CSV de pedidos, recepciones y stock.
- **Los albaranes en formato digital**, en PDF con texto o en correo. Los escaneados requieren una fase posterior.
- **Una clave de IA:** unos 0,0005 $ por albarán con Claude Haiku 5.5, es decir, unos 0,50 $ por cada 1.000 albaranes.
- **Un piloto de 2 a 4 semanas** con un proveedor y un almacén, midiendo los errores detectados antes de contabilizar.

## Riesgos
- **Formatos de albarán muy distintos o escaneados:** la extracción puede fallar. Mitigación: los datos dudosos nunca se rellenan y se avisa de ellos.
- **Falsos avisos que cansan:** hay que medirlos en el piloto y ajustar las gravedades con el equipo.
- **Uso:** si la pantalla no se consulta antes de contabilizar, no previene. Debe formar parte del procedimiento de recepción.
- **Datos:** los albaranes se envían a un proveedor de IA externo. Hay que revisar las condiciones de privacidad del proveedor y, si hace falta, usar uno sin retención de datos.
