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
  demos/
    demo_01_verificacion_entradas/
      logica.py              # reglas (sin IA)
      ia.py                  # extracción y emparejamiento con LLM
      app.py                 # interfaz (Streamlit)
      casos/                 # albaranes de prueba + resultado esperado
      evaluacion.py
      README.md              # ficha de portfolio de la demo
    demo_02_codificacion_pda/  # estructura por definir en su Fase 0
  docs/
    BITACORA.md
    DECISIONES.md
    LOGROS_CV.md
    APRENDIZAJE.md
    PROMPTS.md
  tests/
```
Modelo común mínimo: `Proveedor`, `Articulo` (ref. interna, ref. proveedor, descripción, talla, color, EAN opcional), `PedidoCompra` + `LineaPedido`, `Albaran` + `LineaAlbaran` (documento del proveedor), `Entrada` + `LineaEntrada` (lo que registra la persona: artículo, cantidad, almacén o ubicación, estado borrador o contabilizada, pedido base si lo hay), `StockUbicacion` (artículo, almacén o ubicación, cantidad), `Discrepancia` (comparación que falla, tipo, línea, esperado, recibido, gravedad, origen posible, explicación), `Decision` (acción, nota, fecha).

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

## Demo 02 · Codificación de material nuevo desde la PDA

Vive en `demos/demo_02_codificacion_pda/`, sobre el mismo modelo común. La demo 01 está cerrada: sus tests tienen que seguir pasando en todo momento.

### Caso real (anonimizado)
Llega material nuevo con el EAN impreso en la etiqueta, pero sin codificar en el ERP y normalmente sin pedido de compra. Al pistolearlo con la PDA (que usa el propio ERP), el ERP no lo reconoce y no se puede dar entrada: se aparta, se avisa a la persona de compras para que lo codifique y se espera. Una vez codificado se puede entrar en stock aunque no tenga precio: queda guardado, pero no sale a la venta en tienda ni en web.

**Objetivo:** que el almacén, desde la PDA, genere una **solicitud de codificación completa** al pistolear un EAN desconocido, y que compras la **valide desde una bandeja** sin bajar al almacén. Ni el almacén ni la herramienta crean datos maestros por su cuenta.

### Circuito en cuatro estados
| Estado | Quién actúa |
|---|---|
| 1. Solicitud de codificación (EAN pistoleado, foto de la etiqueta, cantidad y ubicación) | Almacén |
| 2. Codificado (validado o rechazado, con motivo) | Compras |
| 3. En stock, pero no a la venta | Almacén |
| 4. Con precio, a la venta | Oficina (fuera del alcance; solo se muestra el estado) |

Dos situaciones:
- **A. El artículo existe en el ERP sin código de barras:** solo hay que asociar el EAN. Riesgo bajo.
- **B. El artículo no existe:** hay que crear la ficha (datos maestros). Riesgo alto: la herramienta solo prepara un **borrador** para que compras lo complete y lo dé de alta.

### Supuestos pendientes de confirmar con compras
Apuntados como supuestos en `DECISIONES.md`. Si algo depende mucho de ellos, se avisa.
1. La mayoría de casos son de tipo A.
2. La etiqueta trae siempre el EAN impreso, más la referencia del proveedor, la descripción, la talla y el color.
3. El precio no hace falta para entrar el stock; solo para vender.

Sin respuesta todavía: cuántos artículos llegan sin codificar, cuánto tarda la codificación, si suelen existir sin código o hay que crearlos, y qué datos necesita compras.

### Regla, IA y persona
| Pieza | Qué hace |
|---|---|
| Regla (código) | Buscar el EAN en el ERP; validar el dígito de control; detectar un EAN ya asignado a otro artículo (duplicado); llevar el estado de cada solicitud; registrar quién hizo qué y cuándo |
| IA | Leer la foto de la etiqueta (referencia del proveedor, descripción, talla, color, EAN) y proponer el artículo candidato (caso A) o un borrador de ficha (caso B), con nivel de confianza. Reutiliza el emparejamiento y las reglas de control de la demo 01: nada que no aparezca en la etiqueta, y el EAN leído tiene que coincidir con el pistoleado |
| Persona | El almacén confirma la solicitud; compras valida, corrige o rechaza. Segregación de funciones: quien crea los datos maestros no mueve el stock |

### Escritura en el ERP: dos niveles (propuesta, pendiente de decidir)
Si se acepta, se apunta como decisión y la regla 3 se actualiza con esta excepción. Hasta entonces, la regla 3 sigue como está.
- **Nivel 1 (por defecto), sin tocar el ERP:** las solicitudes se guardan fuera del ERP y, al validarlas, se genera un CSV para importar: uno en el formato de importación de Odoo y otro tipo plantilla del Data Transfer Workbench de SAP Business One (verificar el formato real antes de darlo por bueno).
- **Nivel 2 (opcional, para enseñar la integración):** al pulsar «Validar», un usuario de Odoo con permisos mínimos escribe **solo** el código de barras del artículo. Nunca crea artículos ni toca precios ni stock. La pantalla del almacén no escribe nunca.

### Casos de evaluación (mínimo)
1. Tipo A con candidato claro.
2. Tipo A con dos candidatos parecidos (talla o color).
3. Tipo B.
4. EAN duplicado (ya asignado a otro artículo).
5. Dígito de control mal.
6. EAN de la foto distinto del pistoleado.
7. Etiqueta con un dato ilegible: debe salir «dudoso».
8. Foto que no es una etiqueta.
9. Solicitud rechazada por compras.
10. Artículo validado que queda en stock y no a la venta.

Con casos reservados que no se usen para ajustar, igual que en la demo 01.

### Fases (una cada vez, con parada para probar)
- **Fase 0 · Diseño y entorno.** Comprobar qué trae Odoo 20 Community de serie (código de barras del artículo y si exige que sea único, app de códigos de barras, cómo se marca un artículo como no vendible); qué modelo lee imágenes con buena relación de calidad y coste (Claude Haiku 5.5 por defecto; Groq solo si tiene un modelo de visión disponible); el stack de la pantalla de la PDA (la pistola funciona como un teclado: Streamlit o FastAPI con HTML sencillo); la renovación de las API keys de Odoo y si el nivel 2 necesita un usuario nuevo. Estructura de la carpeta y ampliaciones del modelo común (por ejemplo `SolicitudCodificacion`, `EtiquetaLeida`, `BorradorArticulo` y el estado).
- **Fase 1 · Datos ficticios.** En Odoo y en CSV: artículos de tipo A sin código de barras, material de tipo B sin ficha, un EAN ya asignado a otro artículo, un EAN con el dígito de control mal. Fotos de etiquetas ficticias generadas por código (con EAN válidos), algunas torcidas, con poca luz o con un dato ilegible.
- **Fase 2 · Reglas y estados, sin IA.** Búsqueda, validaciones, duplicados, máquina de estados, registro. Con tests.
- **Fase 3 · IA.** Lectura de la etiqueta y propuesta de candidato o borrador. Evaluación con casos y con casos reservados.
- **Fase 4 · Pantallas.** PDA (campo con foco para la pistola, foto, cantidad, ubicación) y bandeja de compras (validar, corregir, rechazar), más la salida del nivel 1 y, si se decide, el nivel 2.
- **Fase 5 · Portfolio.** Ficha de la demo, capturas desde el móvil, guion del vídeo, borrador de propuesta de una página (problema, quién lo sufre, horas al mes, solución de primer nivel, qué necesita, riesgos) y logros.

## Estado actual
- Demo 01 · Fase 0: terminada el 3 nov (Odoo 20 Community en local, JSON-2 comprobado). Alcance ampliado el 3 nov a verificación en cadena (pedido, albarán, entrada y stock).
- Demo 01 · Fase 1: terminada el 4 nov (generador, CSV y verificación contra Odoo; recepción a mano hecha, así que `PC-DEMO-008` ya no coincide con los CSV).
- Demo 01 · Fase 2: terminada el 10 nov (reglas de la cadena con CSV; 16 casos sin discrepancias perdidas ni falsos avisos; gravedades validadas por Pau en `docs/DECISIONES.md`, D-010).
- Demo 01 · Fase 3: terminada el 10 nov (extracción, emparejamiento y redacción con IA y reglas de control; Claude Haiku 5.5 por defecto y Groq como alternativa, decisión D-014).
- Demo 01 · Fase 4: terminada el 11 nov (adaptador de Odoo de solo lectura; mismo resultado desde Odoo que desde CSV en los 16 casos; D-015 a D-017).
- Demo 01 · Fase 5: terminada el 11 nov (pantalla Streamlit, ficha de la demo, capturas, borrador de propuesta y guion del vídeo; D-018).
- Demo 01 · Pendiente: grabar el vídeo y decidir qué se publica en GitHub (`CLAUDE.md`, correo de los commits).
- Demo 02 · Fase 0: empezada el 12 nov (diseño y comprobaciones; sin código todavía). Pendiente: respuestas de compras a los supuestos y decidir los dos niveles de escritura en el ERP (regla 3).
- Las API keys de Odoo caducan el 3 dic.
