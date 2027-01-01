# Demo 02 · Estado y diseño

> Movido desde `CLAUDE.md` el 21 dic de 2026, sin resumir, para aligerarlo. Aquí vive el diseño de la demo y su estado.

## Demo 02 · Conciliación de stock negativo

Vive en `demos/demo_02_conciliacion_negativos/`, sobre el mismo modelo común. La demo 01 está cerrada: sus tests tienen que seguir pasando en todo momento. Sustituye a la demo de codificación desde la PDA, cancelada el 14 nov (D-022): la PDA del ERP ya permite codificar y el problema era de adopción.

### Caso real (anonimizado)
Desde la oficina me pasan una **hoja de negativos**: artículos con stock negativo en el ERP, agrupados por tipo de producto (por ejemplo, 10 cascos o 10 chaquetas). Cada hoja trae entre 5 y 10 artículos con: código, descripción y stock actual (el negativo que marca el ERP). En el ERP, el almacén, la tienda y la zona de devoluciones son **zonas físicas de un solo almacén**: el stock es una única cifra, y la división por zona solo existe al contar. Los **traspasos** sí mueven el stock: son transferencias con almacenes de franquicias, que no son nuestros; restan cuando enviamos y suman cuando nos envían. Yo cuento lo que hay en el **almacén**, en la **tienda** y en la zona de **devoluciones**, sumo el total, lo comparo con lo que marca el ERP y con los pedidos, y resuelvo cada caso. Tardo **entre 1 y 2 horas por hoja**. No hay inventarios ni recuentos periódicos: solo nos basamos en entradas y pedidos.

**Objetivo:** que cada artículo llegue con su **historial ya preparado y una conciliación previa**, para que yo solo tenga que contar y confirmar, y que la oficina vea el resultado ordenado. Ya no partimos de «faltan 7, descubre qué ha pasado», sino de «faltan 7 y probablemente es esto; confírmalo».

### Cómo funciona: dos momentos
**Momento 1 · Antes del recuento (oficina).** Se carga la hoja de negativos y, por artículo:
- **Historial de movimientos** desde el punto de partida: las entradas, línea a línea; las salidas, **agrupadas por canal** (web, tienda y traspasos a almacenes de franquicias), con el detalle desplegable; y las devoluciones.
- **Conciliación previa:** pedidos con cantidad pendiente de entrar, traspasos en tránsito y devoluciones de cliente sin registrar, y si eso explica el negativo. Ejemplo: stock −7 y el pedido PC-118 tiene 7 pendientes de entrar → «Explicado: −7 coincide con las 7 pendientes de PC-118; comprueba si llegaron y falta darles entrada».
- **Hoja de recuento** para el almacén, por ubicación (almacén, tienda, devoluciones).

**Momento 2 · Después del recuento (almacén).** Introduzco lo que encuentro por ubicación y se concilia: físico total frente al ERP y frente a lo pendiente. Sale un **veredicto** por artículo:
- **Explicado** (por pedido pendiente, traspaso, devolución sin registrar…).
- **Parcialmente explicado** (con la parte que queda sin explicar).
- **Patrón conocido** (por ejemplo, talla cruzada: −7 en M y +7 en L del mismo modelo, que en una hoja agrupada por tipo de producto se ve bien).
- **Sin explicar:** el que de verdad necesita investigación.

Con una **acción propuesta** (dar entrada a lo pendiente, registrar la devolución, revisar la talla, ajuste), que decido yo. La herramienta **nunca escribe en el ERP**: la regla 3 se mantiene sin excepciones.

Mi recuento queda guardado como **punto de partida validado** del artículo y su causa alimenta el registro de descuadres: así la herramienta crea los recuentos de referencia que hoy no existen.

### Punto de partida (regla aceptada el 14 nov, D-024)
Sin inventarios periódicos, sumar 12 meses de movimientos no cuadra si no se parte de un stock conocido.
1. Si existe un recuento validado del artículo (de una revisión anterior), se parte de él.
2. Si no, y el primer movimiento del artículo está dentro del periodo **y es una entrada**, se parte de 0 antes de ella (en una tienda de saldos, muchos artículos tienen una vida corta). Si el primer movimiento es una salida, el artículo ya tenía stock antes y pasa a la regla 3.
3. Si no, el artículo se marca como «sin punto de partida fiable» y manda el recuento físico.

### Regla, IA y persona
| Pieza | Qué hace |
|---|---|
| Regla (casi todo) | Cargar la hoja de negativos; reunir los movimientos; agruparlos por canal; calcular el acumulado desde el punto de partida; cruzar con pedidos pendientes, traspasos y devoluciones; detectar tallas cruzadas dentro de la hoja; dar el veredicto y la acción propuesta; ordenar por gravedad |
| IA (poco y acotado) | Proponer hipótesis ordenadas para los «sin explicar»; resumir cada artículo en una frase para la oficina; clasificar mi nota libre en una causa raíz. Mismo control que en la demo 01: solo puede citar movimientos que existan y las cifras las pone el código |
| Persona | Contar por ubicación, confirmar el veredicto, decidir la acción y anotar la causa |

Que la IA ocupe poco es deliberado: lo que tiene regla fija va en código. Debe quedar explicado así en la ficha de la demo.

### Supuestos pendientes de confirmar
1. El negativo aparece sobre todo porque una salida se registra antes de que se dé entrada al material.

Confirmado por Pau: la hoja solo trae el stock actual (no hay «stock teórico») y las tres zonas pertenecen a un solo almacén del ERP (14 nov, D-024); la exportación del ERP distingue el canal de las salidas, web o tienda (15 nov, D-026).

### Casos de evaluación (mínimo)
1. Explicado por pedido pendiente (el −7 con 7 pendientes).
2. Parcialmente explicado (−7 con 4 pendientes).
3. Explicado por traspaso en tránsito.
4. Devolución de cliente física pero sin registrar (aparece en la zona de devoluciones).
5. Material en la tienda sin traspaso registrado: llegó de un almacén de franquicia y el traspaso de entrada no se registró, así que está físicamente pero el ERP no lo ha sumado.
6. Talla cruzada dentro de la misma hoja (−7 en M, +7 en L).
7. Negativo que ya se resolvió solo (la entrada se dio después de la exportación).
8. Sin explicar (faltan unidades sin ningún movimiento que lo justifique): debe salir «sin explicar», nunca una causa inventada.
9. Sin punto de partida fiable (movimientos anteriores al periodo).
10. Código de la hoja que no existe en el ERP.
11. Recuento con un número absurdo (posible error al teclear): aviso, no conciliación.
12. Varios artículos del mismo modelo con negativos en la misma hoja.

Métricas: cuántos artículos quedan explicados antes del recuento y después; cero causas o movimientos inventados; tiempo por hoja frente a las 1–2 h de hoy; coste de la IA por hoja.

### Fases (una cada vez, con parada para probar)
- **Fase 0 · Cierre de la PDA, diseño y comprobaciones.** Cerrar la demo de la PDA (D-022). Comprobar cómo representar en Odoo 20 Community, sin instalar más de lo necesario, las salidas por canal (tipos de operación propios dentro de Inventario, o Ventas y Punto de venta), los traspasos entre almacenes, las devoluciones de cliente y las ubicaciones de almacén, tienda y devoluciones; si Odoo permite stock negativo al validar una salida sin stock y cómo se ve; qué se reutiliza tal cual de la demo 01 (modelo común, adaptadores, `llm.py`, controles de la IA, componentes de la pantalla) y qué hay que ampliar. Renovar las API keys de Odoo, que caducan el 3 dic (hasta 90 días, según D-020).
- **Fase 1 · Datos ficticios.** De 6 a 12 meses de movimientos de unos 20–30 artículos (cascos, chaquetas, pantalones) con salidas por canal, pedidos con pendientes, traspasos y devoluciones; 3 hojas de negativos agrupadas por tipo de producto; recuentos físicos ficticios por ubicación. En Odoo y en CSV.
- **Fase 2 · Reglas, sin IA.** Historial agrupado, punto de partida, conciliación, veredictos, hoja de recuento. Con tests.
- **Fase 3 · IA.** Hipótesis, resumen y clasificación de la causa, con casos reservados que no se usen para ajustar.
- **Fase 4 · Adaptador de Odoo.** Mismo resultado que con el CSV (test de equivalencia).
- **Fase 5 · Pantalla y portfolio.** Vista de oficina (momento 1), recuento cómodo desde el móvil (momento 2), resultado y registro; ficha de la demo, capturas, guion del vídeo, propuesta de una página y logros.

Hitos orientativos: fases 0–3 hacia el 26 de noviembre de 2026, antes de la temporada alta; fases 4–5 en diciembre, al ritmo que permita.

## Estado actual
- Demo 02 · Conciliación de stock negativo · Fase 0: terminada el 14 nov (comprobaciones en Odoo, D-023; decisiones de Pau, D-024; modelo común ampliado y carpeta de la demo, D-025). Sin instalar nada.
- Demo 02 · Fase 1: terminada el 15 nov (D-026 y D-028). Escenario de 8 meses con los 12 casos y uno más, CSV en `datos_ficticios/negativos/csv/` y carga real en `motodemo02`: 47 s, y la verificación coincide en todo (artículos, pedidos, 422 movimientos con su tipo y su fecha, pendientes, 68 ventas por canal y stock). `motodemo02` usa de momento las mismas claves que `motodemo`.
- Demo 02 · Fase 2: terminada el 17 nov (D-029). Reglas de la conciliación con CSV, sin IA: previsión antes de contar, veredicto después, variantes cruzadas sin elegir, recuento dudoso, hoja de recuento ciega y registro de recuentos validados. Las 16 líneas de las tres hojas dan lo esperado, sin citas inventadas; explicados 8 de 15 antes del recuento y 9 después. Gravedades validadas por Pau.
- Demo 02 · Fase 3: terminada el 17 nov (D-030). Resumen por plantilla, sin IA; IA solo para hipótesis de lo «sin explicar» y para clasificar la nota, con controles. Claude Haiku 5.5: en los reservados, causa real entre las 2 primeras en 12 de 15, sin confianza alta en 9 de 9 indeducibles y 30 de 30 notas; ninguna cita inventada. Groq, claramente peor.
- Demo 02 · Fase 4: terminada el 17 nov (D-031). `leer_negativos` en el adaptador común, en solo lectura: mismo resultado desde Odoo que desde los CSV (431 movimientos campo a campo y las tres hojas en los dos momentos). Falla cerrada ante lo que no puede traducir sin riesgo. El lector va por 127.0.0.1: los tests de Odoo bajan de 65 a 14 s.
- Demo 02 · Fase 5: terminada el 18 nov (D-032). Pantalla Streamlit con tres vistas (oficina, recuento desde el móvil y resultado con validación), IA solo bajo demanda, 27 tests de pantalla, capturas en `docs/capturas/demo02_*.png`, ficha de la demo, guion del vídeo (`docs/guion_video_demo02.md`) y propuesta (`docs/propuesta_mejora_demo02.md`). 558 tests con Odoo en marcha.
- Demo 02 · Recuento en la PDA: hecho el 27 dic (D-052). Módulo «Recuento» en `app_pda/`, con las mismas reglas: las tres hojas dan el mismo veredicto que en la demo. Solo desde CSV. El mismo día, la pantalla de oficina carga sola el recuento terminado en la PDA (D-053).
