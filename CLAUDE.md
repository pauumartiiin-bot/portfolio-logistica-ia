# Portfolio de logística con IA sobre Odoo

## Quién soy
- Pau, España. Encargado de stock y segundo de entradas de material en el almacén de una cadena de retail de moto. Uso SAP Business One a diario (pedidos de compra, entradas de mercancía, recuentos, descuadres).
- Máster universitario en IA (LLMs, IA generativa y aplicaciones prácticas).
- Objetivo profesional: consultor junior de ERP (SAP Business One u Odoo) especializado en logística, con IA aplicada.
- Nivel técnico: Python inicial-intermedio (aprendo con este proyecto); Docker y Odoo, primera vez; Git básico; Windows. El proceso real de almacén lo domino.

## Cómo quiero que trabajes conmigo
- En español. Explica lo justo para que aprenda: qué hace cada pieza y por qué. Si uso mal un término, corrígeme con naturalidad.
- En cada paso, indica qué capa es: **lógica**, **IA/prompting**, **integración**, **diseño** o **evaluación**.
- Antes de escribir código en cada fase: plan breve y **espera mi confirmación**.
- Comandos para PowerShell en Windows; la primera vez que uses uno, explica qué hace.
- No instales nada en mi equipo sin preguntarme.
- Si llevamos más de ~1 h atascados con el entorno, para y propón una alternativa.
- Si ves un riesgo o una idea mejor, dímelo aunque no te lo haya pedido.

## Objetivo del repositorio
Una serie de demos de logística con IA sobre un **modelo de datos común**, con **Odoo Community** como ERP de prácticas. Cada demo sigue el mismo esquema: caso real anonimizado → problema → herramienta que avisa o propone → persona que decide.
Doble uso: portfolio y currículum, y prototipo de propuestas de mejora. Siempre con datos ficticios.

## Reglas innegociables
1. **Datos ficticios.** Empresa, proveedores, productos y personas inventados, con nombres que se vean ficticios (p. ej. «MotoDemo S.L.»). Nunca datos de mi empresa, de clientes ni de compañeros, ni marcas reales de proveedores. Nunca el SAP real. Si te cuento un caso real, lo anonimizas.
2. **Separa regla e IA.** Lo que se resuelve con una regla fija (comparar cantidades o códigos) va en código determinista. La IA, solo donde no hay regla fija (leer documentos desordenados, emparejar descripciones distintas). En el código y en la documentación queda claro qué es cada cosa.
3. **Persona en el bucle.** La herramienta avisa y propone; nunca da entrada, corrige stock ni escribe en el ERP. La v1 trabaja contra Odoo en **solo lectura**.
4. **No inventar.** Si la IA no está segura de un dato, devuelve `null` y lo marca como «dudoso». Nunca rellena.
5. **Pensado para varios ERP.** Modelo de datos común + un adaptador por fuente (CSV, Odoo). La lógica no sabe de dónde vienen los datos.
6. **Secretos** (API keys, contraseñas) solo en `.env`, que está en `.gitignore`. Nunca en código, commits, documentación ni en el chat. Mantén un `.env.example` sin valores.
7. **Presupuesto.** Herramientas gratuitas. El LLM por API, con coste mínimo: indícame el coste estimado por ejecución y por evaluación completa.
8. **Honestidad.** En la documentación y en los logros, «probado con Odoo X» solo si es verdad; para el resto, «diseñado para integrarse con…» o «funciona con exportaciones CSV de cualquier ERP».

## Arquitectura
```
portfolio-logistica-ia/
  CLAUDE.md
  README.md                  # escaparate del repo (lo leerá un reclutador)
  .env.example
  odoo/                      # docker-compose de Odoo + PostgreSQL e instrucciones
  comun/
    modelo.py                # modelo de datos común (pydantic)
    adaptadores/
      csv_adapter.py
      odoo_adapter.py        # API JSON-2 de Odoo
    llm.py                   # proveedor de LLM intercambiable
  datos_ficticios/           # generador: carga en Odoo y exporta CSV
    negativos/               # escenario de la demo 02: movimientos, hojas, recuentos, CSV y carga
    llegadas/                # escenario de la demo 03: historia, semana de llegadas, respuestas, lo esperado, CSV y carga
  demos/
    demo_01_verificacion_entradas/
      logica.py              # reglas (sin IA)
      ia.py                  # extracción y emparejamiento con LLM
      app.py                 # interfaz (Streamlit)
      casos/                 # albaranes de prueba + resultado esperado
      evaluacion.py
      README.md              # ficha de portfolio de la demo
    demo_02_conciliacion_negativos/  # reglas (historial, conciliacion, cruces, recuento, registro), resumen, ia, evaluaciones
    demo_03_aviso_llegadas/  # modelo, disparador, avisos (y contador), bajada (calendario y listas), configuracion, evaluacion
  app_pda/                   # web app que simula una PDA: un módulo por demo (Llegadas; Recuento en enero)
  docs/
    BITACORA.md
    DECISIONES.md
    LOGROS_CV.md
    APRENDIZAJE.md
    PROMPTS.md
  tests/
```
Modelo común mínimo: `Proveedor`, `Articulo` (ref. interna, ref. proveedor, descripción, talla, color, EAN opcional), `PedidoCompra` + `LineaPedido`, `Albaran` + `LineaAlbaran` (documento del proveedor), `Entrada` + `LineaEntrada` (lo que registra la persona: artículo, cantidad, almacén o ubicación, estado borrador o contabilizada, pedido base si lo hay), `StockUbicacion` (artículo, almacén o ubicación, cantidad), `Discrepancia` (comparación que falla, tipo, línea, esperado, recibido, gravedad, origen posible, explicación), `Decision` (acción, nota, fecha). Para la demo 02: `MovimientoStock` (fecha, artículo, almacén, tipo —compra, venta, traspaso, devolución de cliente o a proveedor, ajuste—, cantidad con signo, documento, estado hecho o pendiente, canal si es una venta), `HojaNegativos` + `LineaHojaNegativos` (código, descripción, stock actual) y `Recuento` + `LineaRecuento` (código, zona física, cantidad).

## Stack
- **Odoo Community**: la última versión estable con imagen oficial en Docker Hub (comprueba la etiqueta exacta antes de usarla; a noviembre de 2026 debería ser la 20.0). Módulos: Inventario y Compras. Idioma es_ES, moneda EUR. Base de datos propia **sin** los datos de demostración de Odoo: los cargamos nosotros.
- **Docker Desktop** con WSL2.
- **Python** 3.12 o superior, entorno virtual, `requirements.txt`. Librerías orientativas: pydantic, pandas, httpx, streamlit, pytest, pdfplumber.
- **API de Odoo: JSON-2** (`/json/2/<modelo>/<método>`, con API key en la cabecera `Authorization: bearer`). XML-RPC y JSON-RPC están obsoletos desde Odoo 19. Confírmalo en la documentación oficial de la versión instalada antes de escribir el adaptador.
- **LLM**: una interfaz única con el proveedor intercambiable; salida JSON validada con pydantic; temperatura 0. Empezamos con **Groq** (ya tengo clave; capa gratuita). En la fase 3 valoramos juntos si compensa pasar a la API de Anthropic: compara calidad en la evaluación, coste y latencia, y apúntalo en `DECISIONES.md`. La clave va en `.env` como `GROQ_API_KEY`.

## Vocabulario SAP Business One ↔ Odoo
Mantenlo y amplíalo en `docs/APRENDIZAJE.md`. Verifica cada equivalencia antes de darla por buena.

| Concepto | SAP Business One | Odoo |
|---|---|---|
| Artículo | Artículo (OITM) | `product.template` / `product.product` (variantes de talla y color) |
| Proveedor | Interlocutor comercial (OCRD) | `res.partner` |
| Pedido de compra | Pedido (OPOR) | `purchase.order` / `purchase.order.line` |
| Entrada de mercancía | Entrada de mercancías (OPDN) | `stock.picking` de tipo recepción + `stock.move` |
| Factura de proveedor | Factura de proveedores (OPCH) | `account.move` (tipo `in_invoice`) |
| Almacén / ubicación | Almacén (OWHS) | `stock.warehouse` / `stock.location` |
| Stock por almacén | Datos de almacén del artículo (OITW) | `stock.quant` |
| Entrada sin confirmar | Documento en borrador (ODRF) | Recepción sin validar (`stock.picking` en estado «Listo») |

## Seguimiento para currículum y portfolio (obligatorio)
Al final de cada sesión, o cuando diga «cerramos»:
1. **docs/BITACORA.md**: entrada nueva con fecha, fase, qué hicimos, decisiones, errores y cómo se resolvieron, qué he aprendido, **tiempo invertido (pregúntamelo, no lo inventes)** y siguiente paso.
2. **docs/DECISIONES.md**: una entrada por decisión técnica relevante: contexto, opciones, elección y por qué.
3. **docs/PROMPTS.md**: los prompts del LLM que funcionaron, con su versión y su resultado en la evaluación.
4. **docs/LOGROS_CV.md**: solo cuando haya un logro real. Fórmula: verbo de acción + qué + con qué + resultado. Sin cifra, escribe `[MÉTRICA?]`. Palabras clave reales (Odoo, Inventario, Compras, recepción de mercancía, exactitud de inventario, Python, API, Docker, LLM, evaluación). Nada inflado.
5. **docs/APRENDIZAJE.md**: cada concepto nuevo en 2–3 líneas, con su equivalencia en SAP Business One cuando la haya.
6. Commit pequeño con mensaje en español.
Si una sesión termina sin este cierre, recuérdamelo.

## Demo 01 · Verificación de entradas contra el pedido

### Caso real (anonimizado)
Dos entradas de tejanos de moto. El pedido de compra decía «negro» y llegó «azul».
- Caso A: el error estaba en el envío del proveedor. Se volvió a paletizar y se devolvió sin tocar el stock.
- Caso B: el error estaba en el documento: el pedido real era azul. El material era correcto, se dio entrada y se guardó.
**Lección:** la misma discrepancia puede venir del material o del papel. La herramienta avisa de que no cuadra; solo una persona que pregunta sabe cuál de los dos está mal. Una entrada sin documento base (sin pedido enlazado) es por donde se cuelan estos errores.

### Qué hace la herramienta: verificación en cadena (ampliada el 3 nov)
Una sola pantalla pone en paralelo, línea a línea (artículo, talla y color), cuatro fuentes:
1. **Pedido de compra** (lo que pedimos), en Odoo.
2. **Albarán del proveedor** (lo que dice que manda): PDF o texto de correo; la foto de la etiqueta queda para más adelante.
3. **Entrada** (lo que la persona ha contado y registra), en Odoo, hecha a mano por mí como haría en SAP.
4. **Stock** del artículo en ese almacén: el de antes y el que quedará tras la entrada.

Cada comparación destapa un error distinto:

| Comparación | Qué pregunta responde | Error típico que destapa |
|---|---|---|
| Pedido ↔ albarán | ¿El proveedor manda lo que pedimos? | Material equivocado o documento mal hecho (los tejanos) |
| Albarán ↔ entrada | ¿Lo que registro es lo que dice el papel? | Error al contar o al teclear; falta o sobra material |
| Pedido ↔ entrada | ¿Lo que entra es lo pedido? | Entrega parcial: el pedido queda abierto (normal, no es un error) |
| Entrada ↔ stock | ¿El stock queda como debería? | Entrada en la variante o el almacén equivocados, o stock que ya estaba descuadrado |

**Dos momentos de control:**
- **Antes de contabilizar (el principal).** Con la entrada en borrador (recepción sin validar en Odoo), la pantalla enseña cómo quedará el stock si se confirma. Prevenir mejor que corregir.
- **Después de contabilizar (control).** Stock esperado (el de antes + la entrada) frente al stock real del sistema. Si no coincide, hubo otro movimiento a la vez o la entrada fue a otro sitio.

**Dónde está el valor (y dónde no).** El cálculo del stock es trivial y el ERP ya lo hace. Lo que aporta la pantalla es cruzar las cuatro fuentes por variante antes de confirmar. Cubre un riesgo real: crear la entrada «copiando del pedido» y no cambiar las cantidades, de modo que la entrada refleja lo pedido y no lo que ha llegado (pasa en SAP Business One y en Odoo, que rellena la cantidad con la demanda).

Antes de construir, comprueba qué hace ya Odoo Community de forma nativa (lo pedido frente a lo recibido en la recepción, el aviso de entrega parcial, el stock previsto, el control de facturas, la digitalización de documentos) y apúntalo en `DECISIONES.md`. No construimos lo que el ERP ya trae: un consultor tiene que saberlo.

### Regla, IA y persona
| Pieza | Qué hace |
|---|---|
| Regla (código) | Las cuatro comparaciones: emparejar por referencia o EAN exactos; comparar cantidad, talla y color; detectar líneas que faltan o sobran; detectar albarán o entrada sin pedido; stock de antes + entrada = stock esperado, por variante y almacén; asignar gravedad |
| IA | Pasar el albarán desordenado a JSON estructurado; emparejar descripciones distintas cuando no hay referencia exacta (con nivel de confianza); redactar la explicación y la pregunta para el proveedor |
| Persona | Hacer la entrada; decidir: aceptar, corregir la entrada, apartar, devolver o consultar al proveedor, y anotar la causa. Cada decisión queda registrada. La herramienta nunca escribe en Odoo |

### Casos de evaluación (mínimo)
1. Todo cuadra.
2. Color distinto, error en el material (caso A).
3. Color distinto, error en el documento (caso B): la herramienta debe avisar igual y plantear los dos orígenes; no puede saber cuál es.
4. Cantidad de menos (entrega parcial).
5. Cantidad de más.
6. Talla distinta.
7. Línea que no está en el pedido.
8. Mismo producto con descripción y referencia del proveedor distintas a las nuestras (emparejamiento con IA).
9. Albarán sin pedido asociado.
10. Albarán con un dato ilegible o ambiguo: debe salir «dudoso», nunca inventado.

11. Entrada en la variante equivocada (talla o color): el total cuadra, pero el stock sube en otra variante.
12. Entrada en el almacén o la ubicación equivocados.
13. Cantidad mal tecleada en la entrada (100 en lugar de 10).
14. Entrada sin pedido base.
15. Entrega parcial correcta: el pedido queda abierto y la entrada **no** debe dar aviso de error. Que el albarán traiga menos de lo pedido sí da aviso (decisión de Pau, 10 nov).
16. Stock de antes ya descuadrado (negativo o distinto del esperado).

Métricas: discrepancias detectadas frente a esperadas (lo más importante es no dejar pasar ninguna), falsos avisos, precisión de la extracción por campo, tiempo por albarán y coste por albarán.

### Fases (una cada vez, con parada para probar)
- **Fase 0 · Entorno.** Requisitos, carpeta, Git, Docker, Odoo levantado con Inventario y Compras, usuario y API key, script de Python que se conecta por JSON-2 y lista algo. Terminada cuando Odoo abre en `localhost:8069` y el script responde.
- **Fase 1 · Datos ficticios.** Generador que carga en Odoo proveedores, unos 30 artículos con variantes de talla y color, stock inicial por almacén y 5–8 pedidos de compra confirmados, y exporta lo mismo a CSV (incluidas entradas de ejemplo, unas bien hechas y otras con los errores de los casos 11–16). Además, hago yo una recepción a mano en la interfaz de Odoo para aprender el circuito de compras.
- **Fase 2 · Reglas de la cadena con CSV.** Las cuatro comparaciones y el stock esperado. Sin IA ni API. Con tests.
- **Fase 3 · IA.** Albaranes ficticios (PDF y texto) para los casos, extracción, emparejamiento y evaluación con Groq. Al final, decisión documentada: seguir con Groq o pasar a la API de Anthropic.
- **Fase 4 · Adaptador de Odoo.** Lee pedidos, recepciones (en borrador y validadas) y stock por ubicación. La demo da el mismo resultado leyendo de Odoo que leyendo el CSV (test de equivalencia).
- **Fase 5 · Interfaz y portfolio.** Streamlit con la pantalla de la cadena (subir albarán → elegir o detectar el pedido → leer la entrada → tabla con las cuatro fuentes, el stock antes y después y un semáforo → decisión de la persona → registro), con los dos momentos de control, README de la demo, capturas, vídeo corto y borrador de propuesta de una página (problema, quién lo sufre, horas al mes, solución de primer nivel, qué necesita, riesgos), con datos ficticios.

Hitos orientativos (revisados el 3 nov por la ampliación): fases 0–3 hacia el 19 de noviembre de 2026; fases 4–5 hasta el 26 de noviembre.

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

## Web app de la PDA

Una web app que simula una PDA y reúne los módulos de las demos. Vive en `app_pda/`. Nace con la demo 03 y en enero recibe el recuento de la demo 02 como segundo módulo, así que tiene que nacer preparada para varias secciones.
- **Diseño propio**, para una pantalla de PDA o móvil (unos 360–480 px de ancho), con botones grandes y legibles con guantes. Es un «prototipo de PDA» con nombre y aspecto ficticios: **no imita la aplicación de SAP ni la imagen de ninguna empresa real**.
- **Pantalla de inicio con secciones:** «Llegadas», con su número en rojo; un hueco preparado para «Recuento» (demo 02); y una vista para el almacén con la lista de bajada.
- **Tecnología (decidida, D-034 y D-040):** FastAPI 0.165 + Jinja2 + HTMX 2.0.11 (en `app_pda/estaticos/`, sin CDN) + SQLite de la librería estándar, en Python para reutilizar el modelo común y los adaptadores. Se eligió frente a Streamlit, Flask y React o Vue porque enseña cómo funciona una web app de verdad. Nombre y aspecto ficticios: «Andén · prototipo de PDA».
- **Estado:** módulos «Llegadas» y «Bajadas» hechos (demo 03); «Recuento» desactivado hasta enero (demo 02). La app solo guarda las respuestas de la tienda, las bajadas marcadas y la hora de la demo; los avisos se recalculan con las reglas. Cómo arrancarla: `app_pda/README.md`.
- **Desde el móvil:** se abre desde el móvil de Pau en la misma red Wi-Fi para probarla, en `http://192.168.1.89:8000` (la IP del ordenador; puede cambiar). Hace falta que la red de Windows sea privada y que el firewall permita Python solo en redes privadas (hecho el 22 nov). Solo la web app queda visible en la red local; Odoo sigue escuchando solo en `127.0.0.1`. Sin datos reales, sin usuarios y nunca expuesta fuera de casa. Seguridad mínima: CSRF por origen, CSP y sin `/docs`.
- **Misma regla 3:** la web app nunca escribe en el ERP. Su estado propio (avisos, respuestas, peticiones) va en un archivo local fuera de Git.

## Estado actual
- Demo 01 · Fase 0: terminada el 3 nov (Odoo 20 Community en local, JSON-2 comprobado). Alcance ampliado el 3 nov a verificación en cadena (pedido, albarán, entrada y stock).
- Demo 01 · Fase 1: terminada el 4 nov (generador, CSV y verificación contra Odoo; recepción a mano hecha, así que `PC-DEMO-008` ya no coincide con los CSV).
- Demo 01 · Fase 2: terminada el 10 nov (reglas de la cadena con CSV; 16 casos sin discrepancias perdidas ni falsos avisos; gravedades validadas por Pau en `docs/DECISIONES.md`, D-010).
- Demo 01 · Fase 3: terminada el 10 nov (extracción, emparejamiento y redacción con IA y reglas de control; Claude Haiku 5.5 por defecto y Groq como alternativa, decisión D-014).
- Demo 01 · Fase 4: terminada el 11 nov (adaptador de Odoo de solo lectura; mismo resultado desde Odoo que desde CSV en los 16 casos; D-015 a D-017).
- Demo 01 · Fase 5: terminada el 11 nov (pantalla Streamlit, ficha de la demo, capturas, borrador de propuesta y guion del vídeo; D-018).
- Demo 01 · Pendiente: grabar el vídeo y decidir qué se publica en GitHub (`CLAUDE.md`). El correo de los commits ya está resuelto: el 21 dic se cambió en todo el historial por el *noreply* de GitHub (D-043).
- Demo de la PDA (codificación de material nuevo): cancelada el 14 nov (D-022). La PDA del ERP ya permite codificar; el problema es de adopción y va como propuesta de proceso. Solo hubo diseño y comprobaciones el 12 nov (D-019 a D-021); sin código. La regla 3 no cambia.
- Demo 02 · Conciliación de stock negativo · Fase 0: terminada el 14 nov (comprobaciones en Odoo, D-023; decisiones de Pau, D-024; modelo común ampliado y carpeta de la demo, D-025). Sin instalar nada.
- Demo 02 · Fase 1: terminada el 15 nov (D-026 y D-028). Escenario de 8 meses con los 12 casos y uno más, CSV en `datos_ficticios/negativos/csv/` y carga real en `motodemo02`: 47 s, y la verificación coincide en todo (artículos, pedidos, 422 movimientos con su tipo y su fecha, pendientes, 68 ventas por canal y stock). `motodemo02` usa de momento las mismas claves que `motodemo`.
- Demo 01 · Aviso resuelto el 15 nov (D-027): el planificador diario de Odoo rellenaba una línea que el generador deja a 0 y fallaban 2 tests de equivalencia. La línea se volvió a poner a 0 y Pau desactivó la tarea «Procurement: run scheduler» en las dos bases. Al restaurar una base desde la copia limpia, la tarea vuelve a estar activa.
- Demo 02 · Fase 2: terminada el 17 nov (D-029). Reglas de la conciliación con CSV, sin IA: previsión antes de contar, veredicto después, variantes cruzadas sin elegir, recuento dudoso, hoja de recuento ciega y registro de recuentos validados. Las 16 líneas de las tres hojas dan lo esperado, sin citas inventadas; explicados 8 de 15 antes del recuento y 9 después. Gravedades validadas por Pau.
- Demo 02 · Fase 3: terminada el 17 nov (D-030). Resumen por plantilla, sin IA; IA solo para hipótesis de lo «sin explicar» y para clasificar la nota, con controles. Claude Haiku 5.5: en los reservados, causa real entre las 2 primeras en 12 de 15, sin confianza alta en 9 de 9 indeducibles y 30 de 30 notas; ninguna cita inventada. Groq, claramente peor.
- Demo 02 · Fase 4: terminada el 17 nov (D-031). `leer_negativos` en el adaptador común, en solo lectura: mismo resultado desde Odoo que desde los CSV (431 movimientos campo a campo y las tres hojas en los dos momentos). Falla cerrada ante lo que no puede traducir sin riesgo. El lector va por 127.0.0.1: los tests de Odoo bajan de 65 a 14 s.
- Demo 02 · Fase 5: terminada el 18 nov (D-032). Pantalla Streamlit con tres vistas (oficina, recuento desde el móvil y resultado con validación), IA solo bajo demanda, 27 tests de pantalla, capturas en `docs/capturas/demo02_*.png`, ficha de la demo, guion del vídeo (`docs/guion_video_demo02.md`) y propuesta (`docs/propuesta_mejora_demo02.md`). 558 tests con Odoo en marcha.
- Pendiente: grabar los vídeos de las dos demos; medir el tiempo por hoja con hojas reales; decidir qué se publica en GitHub. Sigue abierto el caso 4: si la oficina conoce una devolución antes de registrarla.
- Demo 03 · Aviso de llegadas para tienda · Fase 0: terminada el 22 nov (D-033 a D-035). Es también el primer módulo de la web app de la PDA (`app_pda/`): FastAPI + Jinja2 + HTMX y SQLite, instalados en la Fase 3. Base `motodemo03` creada desde la copia limpia, con «Procurement: run scheduler» desactivado. Modelo de la demo en `demos/demo_03_aviso_llegadas/modelo.py` y `Articulo.familia` en el común; 606 tests con Odoo en marcha.
- Demo 03 · Fase 1: terminada el 22 nov (D-037). Escenario a mano de 43 variantes en 4 familias, historia desde septiembre y semana de llegadas del 16 al 20 nov, con los 12 casos y dos más (traspaso de franquicia y reapertura). Lo esperado (7 avisos, 6 listas de bajada y el contador) va escrito a mano como examen de la Fase 2. CSV en `datos_ficticios/llegadas/csv/` y carga real en `motodemo03` (16 s; verificación «todo correcto»). 665 tests con Odoo en marcha.
- Demo 03 · Fase 2: terminada el 22 nov (D-039). Reglas sin IA y sin estado guardado: disparador (con stock de antes y tipo), avisos por modelo con contador, y listas de bajada por día y familia con el calendario real de la tienda (D-038). Una variante respondida que vuelve a avisar abre un aviso nuevo (decisión de Pau). Solo avisa desde la puesta en marcha. Evaluación desde CSV: 30 de 30 variantes, contador 6 de 6, 15 de 15 líneas y los 14 casos bien. 756 tests con Odoo en marcha.
- Demo 03 · Fase 3: terminada el 22 nov (D-040), probada en el móvil de Pau en la Wi-Fi de casa («va bien»). Web app «Andén · prototipo de PDA» en `app_pda/` (FastAPI 0.165 + Jinja2 + HTMX 2.0.11 + SQLite): Llegadas con número en rojo, detalle por modelo con − / +, respuesta de la tienda, Bajadas por día y familia (imprimir, CSV, marcar) y Recuento desactivado; modo demo con reloj simulado. Seguridad mínima: CSRF por origen, CSP y sin `/docs`. 809 tests con Odoo en marcha.
- Demo 03 · Fase 4: terminada el 24 nov (D-041). `leer_llegadas` en el adaptador común, en solo lectura, con las horas de Odoo (UTC) pasadas a la de la tienda (Madrid, con horario de verano), familia por categoría y código de modelo por la referencia sin talla ni color. Fechas de `motodemo03` corregidas a UTC (`corregir_fechas.py`; la carga ya escribe en UTC). Mismo resultado desde Odoo que desde CSV (156 movimientos campo a campo y los 14 casos) y la PDA puede leer de Odoo (`PDA_FUENTE=odoo`). 851 tests, 38 contra Odoo.
- Demo 03 · Fase 5: terminada el 24 nov (D-042), con cinco capturas en `docs/capturas/demo03_*` (cuatro del móvil de Pau y una de Odoo). Resumen del día por plantilla, sin IA, en la pantalla de inicio; ficha de la demo, propuesta (primer nivel: alerta de usuario de SAP Business One), guion del vídeo, README del repositorio e icono de la PDA.
- Demo 03 · Pendiente: grabar el vídeo. Pau preguntará la lógica del algoritmo que hace las listas de la tienda (D-038); los sábados abiertos y festivos del escenario son de ejemplo.
- API keys de Odoo renovadas el 22 nov (D-036): una pareja (lectura y carga) por base, en `.env` sin sufijo (`motodemo`), con `_NEGATIVOS` (`motodemo02`) y con `_LLEGADAS` (`motodemo03`). Caducan el **22 dic**; la pantalla solo ofrece «1 día» o «1 mes».
