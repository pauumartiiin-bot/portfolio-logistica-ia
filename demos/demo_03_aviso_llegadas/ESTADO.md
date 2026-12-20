# Demo 03 · Estado y diseño

> Movido desde `CLAUDE.md` el 21 dic de 2026, sin resumir, para aligerarlo. Aquí vive el diseño de la demo y su estado.

## Demo 03 · Aviso de llegadas para tienda

Vive en `demos/demo_03_aviso_llegadas/`, sobre el mismo modelo común, y es el **primer módulo de la web app de la PDA** (sección siguiente). Las demos 01 y 02 están cerradas: sus tests tienen que seguir pasando en todo momento.

### Caso real (anonimizado)
La tienda no se entera a tiempo del material nuevo que llega al almacén:
- Antes avisaba la oficina, pero lleva meses sin hacerlo. El almacén, con tanta entrada, tampoco suele comentarlo.
- La tienda se entera por los clientes: alguien enseña en el móvil un producto de la web que no está en la tienda.
- Entonces la tienda pide al almacén, a media mañana o a primera hora de la tarde, que baje «3 por talla y color» de ese modelo, justo cuando el almacén está hasta arriba. Una o dos personas tienen que dejar lo que hacen.
- En la tienda hay que quitar bolsas, poner alarmas y colocar, sin haberlo previsto.

**Dos dolores:** la información (la tienda no sabe lo que llega) y la organización (las bajadas llegan sueltas y en el peor momento).

**Por qué pasa (D-038):** la tienda ya hace una lista de bajada al día por familia, generada por un algoritmo que parece reponer lo vendido. Un artículo nuevo no tiene ventas en la tienda, así que **nunca aparece en la lista**: Pau lo confirma por experiencia. Falta confirmar la lógica del algoritmo.

**Fuera del alcance, a propósito:** el stock del almacén y el de la tienda están **unificados** en el ERP, que no sabe qué hay en la tienda. Dividir ese stock no se propone en esta demo.

### Qué hace la herramienta
| Pieza | Qué hace | Capa |
|---|---|---|
| Disparador | Al validarse una entrada: artículo **nuevo** (su primera entrada) o **reposición** de una variante cuyo stock total antes de la entrada era 0 o menor que el mínimo (5 por defecto, ajustable por familia de producto) | Regla |
| Aviso | Uno por **modelo**, no por variante, con las tallas y colores afectados desplegados. Si llegan dos entradas del mismo modelo, se actualiza el aviso, no se duplica | Regla |
| Número en rojo | En la pantalla de inicio de la PDA, cuenta los modelos pendientes de revisar | Interfaz |
| Respuesta de la tienda | «Lo pido» (con cantidades por talla y color), «ya lo tengo» o «no lo quiero». El número baja. Como el ERP no sabe qué hay en la tienda, esta respuesta completa lo que el sistema no sabe | Persona |
| Lista de bajada | Las peticiones se suman a la lista del día de su familia, la que ya hace la tienda, en lugar de llegar sueltas. La lista se cierra a las 20:00 y se baja a la mañana siguiente de apertura (10:00–12:00); si el sábado se abre, la del viernes se cierra a las 18:00 y se prepara esa tarde; los festivos se cierra. Lo pedido después del cierre va a la siguiente lista (D-038) | Regla |
| Resumen del día (opcional) | Una frase para la tienda: «Han llegado 3 modelos nuevos de chaqueta y reposición de 2 cascos» | IA, opcional |

La IA aquí es secundaria y opcional: el aviso es una regla. Debe quedar explicado así en la ficha de la demo.

**Regla 3 intacta:** nada se escribe en el ERP. El estado de los avisos y las peticiones vive fuera del ERP (SQLite local, fuera de Git) y la lista de bajada se puede imprimir o exportar.

### Regla, IA y persona
| Pieza | Qué hace |
|---|---|
| Regla (todo) | Detectar entradas validadas; decidir si es «nuevo», «variante nueva» o «reposición» con el stock de antes y el mínimo de la familia; agrupar por modelo; actualizar el aviso sin duplicarlo; contar los pendientes; repartir las peticiones en la lista del día de su familia; escribir el resumen del día con una plantilla |
| IA (descartada, D-042) | El resumen del día era opcional con IA; se hace con una plantilla porque todos sus datos los tienen las reglas |
| Persona | La tienda responde a cada aviso y pide cantidades; el almacén prepara la lista de bajada y la marca como bajada |

### Casos de evaluación (mínimo)
1. Artículo nuevo (primera entrada): aviso de tipo «nuevo».
2. Reposición de una variante que estaba a 0.
3. Reposición de una variante que estaba en 3 (por debajo del mínimo de 5).
4. Entrada de una variante que ya tenía 8: sin aviso.
5. Un modelo en 6 tallas y 3 colores: un solo aviso, con las variantes desplegadas.
6. Dos entradas del mismo modelo el mismo día: el aviso se actualiza, no se duplica.
7. Familia con un mínimo distinto (por ejemplo, cascos con mínimo 2).
8. La tienda responde «ya lo tengo»: el número baja y no va a la lista de bajada.
9. La tienda responde «lo pido» con cantidades: aparece en la lista de bajada de su franja.
10. Petición después del cierre de la lista (20:00): pasa a la del siguiente día de apertura; la del viernes, al lunes, salvo que el sábado se abra.
11. Entrada que no es de proveedor (por ejemplo, una devolución de cliente): no es «nuevo»; si avisa, lo decide Pau.
12. Día sin entradas que cumplan el disparador: número a 0 y sin avisos inventados.

Métricas: avisos que llegan antes de que pregunte un cliente; peticiones sueltas frente a bajadas planificadas; tiempo desde la entrada hasta que el material está en la tienda.

### Fases (una cada vez, con parada para probar)
- **Fase 0 · Diseño y comprobaciones.** Qué trae Odoo 20 Community de serie (actividades, avisos, reglas de automatización) y qué no; qué se sabe, por documentación pública, de la gestión de alertas de SAP Business One y qué no cubre; qué base de Odoo usar y cómo detectar en solo lectura las entradas validadas y el stock de antes; tecnología de la web app; carpetas `demos/demo_03_aviso_llegadas/` y `app_pda/`; ampliaciones del modelo común (por ejemplo `Aviso`, `PeticionTienda`, `ListaBajada`). Recordar las API keys, que caducan el 3 dic.
- **Fase 1 · Datos ficticios.** Catálogo con familias (cascos, chaquetas, pantalones, guantes), stock previo variado (0, por debajo del mínimo y por encima), artículos nuevos y entradas repartidas en varios días. En CSV y en Odoo.
- **Fase 2 · Reglas, sin IA.** Disparador, agrupación por modelo, estados del aviso, contador y lista de bajada por franja. Con tests.
- **Fase 3 · Web app de la PDA.** Inicio con el número en rojo, lista de avisos, detalle por modelo, respuesta de la tienda y vista del almacén. Con tests de interfaz y probada en el móvil de Pau.
- **Fase 4 · Adaptador de Odoo.** Detectar entradas validadas y stock previo por variante en solo lectura; mismo resultado que con el CSV (test de equivalencia).
- **Fase 5 · Resumen opcional con IA y portfolio.** Ficha de la demo, capturas desde el móvil, guion del vídeo, propuesta de una página (si la gestión de alertas de SAP sirve, el primer nivel es configurarla) y logros.

Hitos orientativos (D-034, revisados el 24 nov): las fases 0–3 se terminaron el 22 de noviembre y la 4 el 24, antes de lo previsto. La 5 sigue con tope a mediados de diciembre, y antes del 22 de diciembre, cuando caducan las API keys de Odoo.

## Estado actual
- Demo 03 · Aviso de llegadas para tienda · Fase 0: terminada el 22 nov (D-033 a D-035). Es también el primer módulo de la web app de la PDA (`app_pda/`): FastAPI + Jinja2 + HTMX y SQLite, instalados en la Fase 3. Base `motodemo03` creada desde la copia limpia, con «Procurement: run scheduler» desactivado. Modelo de la demo en `demos/demo_03_aviso_llegadas/modelo.py` y `Articulo.familia` en el común; 606 tests con Odoo en marcha.
- Demo 03 · Fase 1: terminada el 22 nov (D-037). Escenario a mano de 43 variantes en 4 familias, historia desde septiembre y semana de llegadas del 16 al 20 nov, con los 12 casos y dos más (traspaso de franquicia y reapertura). Lo esperado (7 avisos, 6 listas de bajada y el contador) va escrito a mano como examen de la Fase 2. CSV en `datos_ficticios/llegadas/csv/` y carga real en `motodemo03` (16 s; verificación «todo correcto»). 665 tests con Odoo en marcha.
- Demo 03 · Fase 2: terminada el 22 nov (D-039). Reglas sin IA y sin estado guardado: disparador (con stock de antes y tipo), avisos por modelo con contador, y listas de bajada por día y familia con el calendario real de la tienda (D-038). Una variante respondida que vuelve a avisar abre un aviso nuevo (decisión de Pau). Solo avisa desde la puesta en marcha. Evaluación desde CSV: 30 de 30 variantes, contador 6 de 6, 15 de 15 líneas y los 14 casos bien. 756 tests con Odoo en marcha.
- Demo 03 · Fase 3: terminada el 22 nov (D-040), probada en el móvil de Pau en la Wi-Fi de casa («va bien»). Web app «Andén · prototipo de PDA» en `app_pda/` (FastAPI 0.165 + Jinja2 + HTMX 2.0.11 + SQLite): Llegadas con número en rojo, detalle por modelo con − / +, respuesta de la tienda, Bajadas por día y familia (imprimir, CSV, marcar) y Recuento desactivado; modo demo con reloj simulado. Seguridad mínima: CSRF por origen, CSP y sin `/docs`. 809 tests con Odoo en marcha.
- Demo 03 · Fase 4: terminada el 24 nov (D-041). `leer_llegadas` en el adaptador común, en solo lectura, con las horas de Odoo (UTC) pasadas a la de la tienda (Madrid, con horario de verano), familia por categoría y código de modelo por la referencia sin talla ni color. Fechas de `motodemo03` corregidas a UTC (`corregir_fechas.py`; la carga ya escribe en UTC). Mismo resultado desde Odoo que desde CSV (156 movimientos campo a campo y los 14 casos) y la PDA puede leer de Odoo (`PDA_FUENTE=odoo`). 851 tests, 38 contra Odoo.
- Demo 03 · Fase 5: terminada el 24 nov (D-042), con cinco capturas en `docs/capturas/demo03_*` (cuatro del móvil de Pau y una de Odoo). Resumen del día por plantilla, sin IA, en la pantalla de inicio; ficha de la demo, propuesta (primer nivel: alerta de usuario de SAP Business One), guion del vídeo, README del repositorio e icono de la PDA.
- Demo 03 · Pendiente: grabar el vídeo. Pau preguntará la lógica del algoritmo que hace las listas de la tienda (D-038); los sábados abiertos y festivos del escenario son de ejemplo.
