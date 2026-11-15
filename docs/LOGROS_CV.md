# Logros para el currículum

Solo logros reales. Fórmula: verbo de acción + qué + con qué + resultado. Sin cifra, se escribe `[MÉTRICA?]`. Nada inflado.

«Probado con Odoo X» solo si es verdad; para el resto, «diseñado para integrarse con…» o «funciona con exportaciones CSV de cualquier ERP».

<!-- Plantilla:
- AAAA-MM-DD · Demo NN: Verbo + qué + con qué + resultado.
-->

- 2026-11-03 · Demo 01: Monté un entorno local de Odoo 20 Community (Inventario y Compras) con PostgreSQL y Docker, y conecté Python por API JSON-2 con un usuario de lectura: leyó los 10 modelos previstos de compras, recepción de mercancía y stock, y Odoo rechazó sus intentos de creación en los 3 modelos probados.
- 2026-11-04 · Demo 01: Desarrollé en Python un generador de datos ficticios que carga por API en Odoo 20 Community (Inventario y Compras) 3 proveedores, 32 variantes, 8 pedidos de compra y 8 entradas, incluidos errores típicos de recepción de mercancía, y lo exporta a CSV; una verificación automática confirmó que Odoo coincidía con la definición en todas las comprobaciones, con 30 tests.
- 2026-11-04 · Demo 01: Analicé qué cubre Odoo Community de serie en la recepción de mercancía mediante una recepción real en la interfaz, y delimité el hueco que debe cubrir la herramienta: una línea validada sin tocar no genera ningún aviso.
- 2026-11-10 · Demo 01: Implementé en Python, sin IA, las reglas de una verificación en cadena de la recepción de mercancía: pedido, albarán, entrada y stock por almacén, con dos momentos de control. Detectaron las 19 discrepancias esperadas en 16 casos de evaluación, sin falsos avisos, con 74 tests; los casos se diseñaron junto con las reglas.
- 2026-11-10 · Demo 01: Integré un LLM para leer albaranes de proveedor en texto y PDF (extracción a JSON con esquema, emparejamiento de descripciones y redacción de avisos), rodeado de reglas que anulan cualquier dato que no aparezca en el documento. En 84 albaranes de evaluación, 4 de ellos reservados y no usados para ajustar, no perdió ninguna discrepancia ni inventó ningún dato, a menos de 0,001 $ por albarán.
- 2026-11-10 · Demo 01: Comparé con datos medidos dos proveedores de LLM (Groq `gpt-oss-120b` y Claude Haiku 5.5) en calidad, falsos avisos, latencia y coste, y documenté la elección y sus límites.
- 2026-11-11 · Demo 01: Desarrollé un adaptador de solo lectura para Odoo 20 Community por API JSON-2 que lee pedidos de compra, recepciones de mercancía (sin validar y validadas) y stock por ubicación, y reconstruye el stock previo con el historial de movimientos; un test de equivalencia demostró que la verificación da los mismos resultados leyendo de Odoo que de CSV en los 16 casos.
- 2026-11-11 · Demo 01: Diseñé y construí en Python con Streamlit una pantalla de control de recepción de mercancía que cruza por variante pedido de compra, albarán leído con IA, entrada de Odoo y stock por almacén, con semáforo, avisos explicados y registro de la decisión de la persona; probada con 23 tests automáticos de interfaz y sin escribir nunca en el ERP.
- 2026-11-15 · Demo 02: Diseñé en Python un escenario ficticio de stock negativo (8 meses, 27 variantes y 432 movimientos de inventario con ventas por canal, pedidos de compra pendientes, traspasos y devoluciones) y lo cargué por API JSON-2 en una base propia de Odoo 20 Community con sus fechas reales; una verificación automática de solo lectura confirmó que Odoo coincidía con la definición en las 6 comprobaciones, con 125 tests.
- 2026-11-15 · Demo 02: Diagnostiqué por qué la carga de datos en Odoo por API iba a tardar más de 20 minutos (2 segundos por llamada al resolver `localhost` en Windows) y la dejé en 47 segundos usando la dirección directa.
