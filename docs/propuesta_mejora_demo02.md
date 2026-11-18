# Propuesta de mejora · Conciliación de stock negativo

> Borrador de una página para un almacén ficticio (MotoDemo S.L.). Todas las cifras son orientativas y no proceden de ninguna empresa real.

## Problema
El ERP deja vender o traspasar material al que todavía no se le ha dado entrada, y el stock queda en negativo. La oficina lo detecta y pasa al almacén una hoja de negativos, pero el ERP solo dice **cuánto** falta, no **por qué**. Para cada artículo hay que contar en varias zonas, revisar los pedidos, los traspasos y las devoluciones, y reconstruir qué ha pasado. Sin recuentos periódicos no hay un stock de partida fiable, así que cada revisión empieza de cero.

## Quién lo sufre
- **Encargado de stock:** entre 1 y 2 horas por hoja, contando y buscando documentos.
- **Oficina:** recibe respuestas sueltas, sin causa clara ni una acción que se pueda seguir.
- **Compras y recepción:** entradas sin registrar que no aparecen hasta que alguien cuenta.
- **Tienda y web:** venden material que el sistema no tiene o no encuentra.

## Horas al mes
[MÉTRICA?] hojas al mes × 1–2 h por hoja = [MÉTRICA?] horas al mes. Estimación orientativa, pendiente de validar.

## Solución de primer nivel
Una pantalla con dos momentos:
- **Antes de contar:** cada artículo llega con su historial (salidas por canal) y una conciliación previa. Por ejemplo: «−7: lo explica el pedido PC-118 con 7 pendientes». Además, una hoja de recuento ciega por zona.
- **Después de contar, desde el móvil:** veredicto por artículo (explicado, parcial, patrón conocido, sin explicar o recuento dudoso) y una acción propuesta.
- **La persona valida,** y su recuento queda como punto de partida de la próxima revisión.
- **Casi todo son reglas.** La IA solo propone hipótesis para lo que queda sin explicar, y solo si se le pide.
- **Nunca escribe en el ERP.**

Prototipo funcionando con Odoo 20 Community, en solo lectura, y con exportaciones CSV de cualquier ERP. En tres hojas de prueba, las 16 líneas dieron el veredicto esperado sin inventar documentos. Antes de contar quedan explicados 8 de 15 artículos.

## Qué necesita
- **Acceso de solo lectura al ERP,** por API o con una exportación CSV de movimientos (con el canal de cada venta), pedidos con pendientes, traspasos y stock.
- **La hoja de negativos en formato digital:** código, descripción y stock.
- **Un móvil o una tableta** en el almacén para teclear el recuento.
- **Una clave de IA, opcional:** unos 0,0003 $ por consulta, menos de 0,004 $ por hoja aunque se consulte todo.
- **Un piloto de 4 semanas** con las hojas reales de un tipo de producto, midiendo el tiempo por hoja y cuántos artículos llegan explicados al recuento.

## Riesgos
- **Exportación incompleta:** sin el canal de las ventas o sin los pendientes, la conciliación previa explica menos. Hay que comprobarlo con la primera exportación.
- **Material sin rastro en el ERP** (un traspaso de franquicia sin registrar): queda «sin explicar». La herramienta lo dice, pero no lo puede resolver.
- **Uso:** si no se valida cada recuento, no se crean los puntos de partida y la siguiente revisión vuelve a empezar de cero.
- **Datos:** si se usa la IA, la ficha del artículo (códigos, cantidades y fechas, sin datos personales) va a un proveedor externo. Hay que revisar sus condiciones de privacidad.
- **Acceso:** en un uso real, quien cuenta no debería ver la cifra del ERP. Hacen falta usuarios y permisos, que el prototipo no tiene.
