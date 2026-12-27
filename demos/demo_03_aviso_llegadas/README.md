# Demo 03 · Aviso de llegadas para tienda

> **Estado:** terminada como prototipo. Reglas sin IA, lectura desde Odoo 20 Community (solo lectura) y una web app que simula una PDA, evaluadas con datos ficticios y probada en un móvil real. Todos los datos son ficticios.

**La demo en 30 segundos** ([descargar el vídeo en alta calidad y con sonido](https://github.com/pauumartiiin-bot/portfolio-logistica-ia/raw/main/docs/videos/demo_03_30s.mp4)):

![Vídeo de la demo 03: Aviso de llegadas para tienda](../../docs/videos/demo_03_30s.webp)

[Versión vertical, 16 s](https://github.com/pauumartiiin-bot/portfolio-logistica-ia/raw/main/docs/videos/demo_03_vertical_16s.mp4) (descarga, con sonido).

| Inicio de la PDA | Llegadas pendientes |
|---|---|
| ![Pantalla de inicio: resumen del día y número en rojo](../../docs/capturas/demo03_inicio.jpg) | ![Lista de avisos por modelo, del más antiguo al más nuevo](../../docs/capturas/demo03_llegadas.jpg) |

*Capturas hechas en un móvil real, con la demo en el lunes 16 a las 9:00 y el miércoles 18 a las 8:30.*

## Caso real (anonimizado)

La tienda no se entera a tiempo del material nuevo que llega al almacén:

- Antes avisaba la oficina, pero lleva meses sin hacerlo, y el almacén, con tanta entrada, tampoco suele comentarlo.
- La tienda se entera **por los clientes**: alguien enseña en el móvil un producto de la web que no está en la tienda.
- Entonces la tienda pide al almacén, a media mañana o a primera hora de la tarde, que baje «3 por talla y color» de ese modelo, justo cuando el almacén está hasta arriba. Una o dos personas dejan lo que hacen.

## Por qué pasa

La tienda ya hace **una lista de bajada al día por familia**, generada por un algoritmo que **repone lo vendido**. Un artículo nuevo no tiene ventas en la tienda, así que **nunca aparece en la lista**. El encargado lo confirma por experiencia: los productos nuevos nunca están en las listas. El problema no es que falte un aviso cualquiera, sino que el circuito que ya existe no puede ver lo nuevo.

**Fuera del alcance, a propósito:** el stock del almacén y el de la tienda están unificados en el ERP, que no sabe qué hay en la tienda. Dividirlo no se propone aquí.

## Qué hace la herramienta

| Pieza | Qué hace |
|---|---|
| **Aviso** | Al validarse una entrada de compra o un traspaso de una franquicia, avisa si el artículo es **nuevo** (primera entrada del modelo), una **talla o color nuevos** de un modelo que ya estaba, o una **reposición** de una variante que tenía menos del mínimo de su familia (cascos 2, el resto 5). Una devolución de cliente no avisa: necesita revisión |
| **Uno por modelo** | Con las tallas y colores desplegados. Otra entrada del mismo modelo lo actualiza; si ya estaba respondido, se reabre solo con lo nuevo |
| **Número en rojo** | En la pantalla de inicio de la PDA: modelos pendientes de revisar. Debajo, el resumen del día en una frase |
| **Respuesta de la tienda** | «Lo pido» (con cantidades por talla y color), «ya lo tengo» o «no lo quiero». Completa lo que el ERP no sabe: qué hay en la tienda |
| **Lista de bajada** | Lo pedido se suma a **la lista del día de su familia**, la que ya hace la tienda, en vez de llegar suelto: cierra a las 20:00 y se baja a la mañana siguiente de apertura (la víspera de un sábado abierto, a las 18:00 y esa tarde; los festivos se cierra). Se imprime o se descarga en CSV |

La PDA es una web app propia, **«Andén · prototipo de PDA»**, con nombre y aspecto ficticios: botones grandes para usar con guantes, pensada para el móvil y preparada para recibir otros módulos (el recuento de la demo 02, en enero).

| Respuesta de la tienda | Lista de bajada para el almacén |
|---|---|
| ![Detalle de un modelo: lo que ha llegado por talla y color, con − y + para pedir](../../docs/capturas/demo03_detalle.jpg) | ![Lista de pantalones del miércoles, que se baja el jueves por la mañana](../../docs/capturas/demo03_bajadas.jpg) |

La entrada en Odoo, leída en solo lectura y en la hora de la tienda (9:00):

![Recepción ENT/00008 en Odoo 20 Community, validada el 16 de noviembre a las 9:00](../../docs/capturas/demo03_odoo_entrada.png)

## Regla, IA y persona

| Pieza | Qué hace |
|---|---|
| **Regla (todo)** | Detecta las entradas, calcula el stock de antes (stock actual menos lo hecho desde la entrada), decide el tipo, agrupa por modelo, cuenta los pendientes, reparte las peticiones por lista y escribe el resumen del día con una plantilla |
| **IA (nada, a propósito)** | El plan dejaba el resumen del día como opción con IA. Todos sus datos los tienen ya las reglas, así que una plantilla lo escribe siempre bien, gratis y sin poder inventar. Usar IA aquí no aportaría nada y añadiría un riesgo (D-042) |
| **Persona** | La tienda responde a cada aviso y pide cantidades; el almacén prepara la lista y la marca como bajada. **La herramienta nunca escribe en el ERP** |

## Resultados de la evaluación

Una semana ficticia (16–20 de noviembre de 2026) con 43 variantes en 4 familias, que cubre los 12 casos de diseño y dos más (un traspaso de franquicia y la reapertura de un aviso respondido). Lo esperado se escribió a mano antes que las reglas:

- **Variantes avisadas:** 30 de 30, sin ningún aviso perdido ni falso. Incluye una venta posterior que haría dar un aviso falso a una regla que restara la entrada al stock actual.
- **Número en rojo:** correcto en los 6 momentos comprobados, también el viernes, a 0.
- **Listas de bajada:** las 15 líneas iguales y en su orden, con una petición justo a las 20:00 y otra después del cierre.
- **Los 14 casos, bien.** Al estropear a propósito el mínimo de los cascos o quitar una respuesta, la evaluación lo detecta y dice qué caso falla.
- **Odoo:** el resultado es el mismo leyendo de **Odoo 20 Community** (base `motodemo03`, solo lectura) que de los CSV: 156 movimientos campo a campo, con las horas pasadas de UTC a la hora de la tienda (D-041).
- **La PDA:** probada a mano en un móvil real, en la Wi-Fi de casa. Además, un test automático teclea desde ella todas las respuestas de la semana, y las listas y el número salen como en el examen.
- **Coste:** 0 € (sin IA).
- **Avisos que llegan antes de que pregunte un cliente, peticiones sueltas frente a bajadas planificadas y tiempo hasta que el material está en la tienda:** [MÉTRICA?]. Se medirían en un piloto.

## Límites

- **Los casos se diseñaron junto con las reglas:** la evaluación mide que hacen lo acordado, no su acierto en una tienda real.
- **El stock unificado deja zonas sin aviso:** una variante con 8 en el ERP puede tener 0 en la tienda y no avisa. Lo cubre en parte la respuesta de la tienda.
- **Hace falta la historia completa** de cada artículo para saber si es nuevo, y una fecha de puesta en marcha desde la que avisar.
- **El código de modelo sale de la referencia** (modelo-talla-color). Con otra forma de nombrar, se usa el número de la plantilla de Odoo.
- **La PDA no tiene usuarios ni contraseñas:** es un prototipo para una red de confianza, con seguridad mínima (CSRF, CSP). Un solo servidor; los avisos pendientes no caducan.
- **Los sábados abiertos y los festivos del escenario son de ejemplo;** falta conocer la lógica exacta del algoritmo de las listas.

## Cómo ejecutarla

Desde la raíz del repositorio, con los CSV y sin claves. La PDA, en `http://localhost:8000` (para abrirla desde el móvil, ver `app_pda/README.md`):

```powershell
.venv\Scripts\python -m uvicorn app_pda.main:crear_app_desde_entorno --factory --port 8000
```

Arranca en modo demo, el lunes 16 a las 8:45; el botón «Demo» mueve la hora por la semana. Para leer de Odoo: `$env:PDA_FUENTE = "odoo"` antes de arrancarla, con Odoo en marcha y las variables `..._LLEGADAS` de `.env`.

La evaluación, que termina con «Resultado: todo lo esperado»:

```powershell
.venv\Scripts\python -m demos.demo_03_aviso_llegadas.evaluacion
.venv\Scripts\python -m demos.demo_03_aviso_llegadas.evaluacion --fuente odoo
```

## Estructura

| Archivo | Capa | Qué hace |
|---|---|---|
| `modelo.py` | Diseño | Aviso por modelo, respuesta de la tienda, calendario y lista de bajada |
| `disparador.py` | Lógica | Qué entrada avisa y de qué tipo, con el stock de antes; una sola pasada |
| `avisos.py` | Lógica | Avisos por modelo, actualización, reapertura y número en rojo; se recalculan, no se guardan |
| `bajada.py` | Lógica | Calendario de las listas y listas por día y familia |
| `resumen.py` | Lógica | Resumen del día, con plantilla y sin IA |
| `configuracion.py` | Integración | Mínimos, calendario, puesta en marcha y respuestas, desde CSV |
| `evaluacion.py` | Evaluación | Los 14 casos contra lo esperado, desde CSV u Odoo |

La PDA está en `app_pda/` (FastAPI, Jinja2, HTMX y SQLite). La lectura de Odoo, en `comun/adaptadores/odoo_adapter.py` (`leer_llegadas`). Los datos ficticios, en `datos_ficticios/llegadas/`. Las decisiones están en `docs/DECISIONES.md` (D-033 a D-042).
