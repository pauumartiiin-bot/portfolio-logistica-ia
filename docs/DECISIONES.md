# Decisiones técnicas

Una entrada por decisión relevante, numeradas y sin borrar las antiguas: si una cambia, se añade otra que la sustituye.

<!-- Plantilla:
## D-NNN · Título · AAAA-MM-DD
- **Contexto:**
- **Opciones:**
- **Elección:**
- **Por qué:**
-->

## D-001 · Imágenes de Odoo y PostgreSQL · 2026-11-03
- **Contexto:** hay que fijar las versiones del entorno. El ejemplo de Docker Hub usa `postgres:15`, y la documentación de Odoo 20 pide PostgreSQL 16 o superior.
- **Opciones:** `odoo:20.0` (cambia con cada publicación) u `odoo:20.0-20261015` (fecha fija); `postgres:15`, `16`, `17` o `18`.
- **Elección:** `odoo:20.0-20261015` y `postgres:16`.
- **Por qué:** la fecha fija hace reproducible el entorno y evita cambios sin avisar. La 16 es la versión mínima soportada; la 15 queda por debajo. Actualizar será una decisión explícita.

## D-002 · Dos usuarios de Odoo y solo lectura · 2026-11-03
- **Contexto:** la herramienta no puede escribir en el ERP (regla 3), pero el generador de la Fase 1 sí necesita cargar datos. Una API key tiene los permisos de su usuario.
- **Opciones:** un solo usuario con la lectura garantizada solo por el código; dos usuarios con los grupos normales de Inventario y Compras, que permiten escribir; dos usuarios, con el de lectura en el grupo nativo «Mostrar funciones de contabilidad: solo lectura».
- **Elección:** dos usuarios. `carga`, con Compra e Inventario como Administrador y Productos como Crear. `lectura`, con el grupo de solo lectura.
- **Por qué:** así es Odoo quien lo impide, no solo nuestro código.
- **Límite conocido:** todo usuario interno puede crear, modificar y borrar en `stock.move.line` y editar su propia ficha, así que no es un bloqueo total. Por eso el adaptador solo usará métodos de lectura. Comprobado: rechazo de `create` en `purchase.order`, `stock.picking` y `stock.quant`. Sin comprobar aún: `write` y `unlink`.

## D-003 · Gestión de secretos del entorno · 2026-11-03
- **Contexto:** PostgreSQL y Odoo necesitan contraseñas, y la regla 6 las limita a `.env`.
- **Opciones:** escribirlas a mano; generarlas aleatorias sin mostrarlas.
- **Elección:** `.env` en la raíz con contraseñas aleatorias generadas sin mostrarse. El `docker-compose` las lee con `--env-file`, y la contraseña maestra entra en `odoo.conf` a través de `configs`.
- **Por qué:** no pasan por el chat ni por el repositorio. Las API keys las crea y las guarda la persona.

## D-004 · Datos, puerto y arranque de los contenedores · 2026-11-03
- **Contexto:** es un entorno de prácticas en un portátil con 15,8 GB de RAM.
- **Opciones:** carpetas del repositorio o volúmenes de Docker; puerto abierto a la red o solo local; arranque automático o manual.
- **Elección:** volúmenes con nombre, puerto solo en `127.0.0.1`, PostgreSQL sin puerto publicado, sin reinicio automático y WSL2 limitado a 6 GB.
- **Por qué:** los datos no se mezclan con el repositorio, Odoo no queda accesible desde la red, y no ocupa memoria cuando no se usa.

## D-005 · Ampliar la demo 01 a verificación en cadena · 2026-11-03
- **Contexto:** comparar solo albarán y pedido no detecta los errores al registrar la entrada, como no cambiar las cantidades copiadas del pedido.
- **Opciones:** mantener albarán contra pedido; cruzar pedido, albarán, entrada y stock.
- **Elección:** verificación en cadena por artículo, talla y color, con control antes y después de contabilizar. Decisión de Pau.
- **Por qué:** cada comparación destapa un error distinto y el control previo permite prevenir. Hitos revisados: fases 0–3 hacia el 19 de noviembre y fases 4–5 hasta el 26.

## D-006 · Qué trae Odoo Community de serie y qué no construimos · 2026-11-04
- **Contexto:** no se construye lo que el ERP ya hace. Comprobado en la instalación (código, base de datos y la recepción a mano de `PC-DEMO-008`), con Inventario y Compras en Odoo 20 Community.
- **Lo que ya trae (no se construye):**
  - Lo pedido frente a lo recibido, por línea: `purchase.order.line.qty_received`.
  - Aviso de entrega parcial al validar, con recepción pendiente para el resto. Pau lo vio al recibir 3 de 5.
  - Estado de recepción del pedido: `receipt_status`, que quedó en `partial`.
  - Stock previsto: `virtual_available`.
  - Control de facturas: `qty_invoiced` e `invoice_status`, que quedó en `to invoice`. Solo leído; no se ha probado facturar.
- **Lo que no trae:**
  - Digitalización de documentos: los módulos `documents` y `account_invoice_extract` no están en la instalación, y `stock_barcode` figura como no instalable.
  - Comparar la entrada con el albarán del proveedor: Odoo no tiene ese documento en la recepción.
  - Aviso cuando la cantidad coincide con la demanda: `_check_backorder` solo compara lo registrado con lo pedido, así que una línea sin tocar pasa sin aviso.
- **Elección:** la herramienta no repite lo anterior. Se centra en cruzar albarán, entrada y stock por variante antes de contabilizar.
- **Por qué:** es el hueco real. En la recepción a mano, `PAN-L-GRI` se validó sin tocar y sin ningún aviso. Si hubieran llegado 4, Odoo habría dado entrada a 5.
- **Límite:** la herramienta tampoco ve el material. Si albarán y entrada dicen lo mismo y lo físico es distinto, solo lo detecta quien cuenta.
- **`picked` no sirve después de validar:** las dos líneas quedaron con `picked = True`, también la no tocada. Antes de validar, las líneas sin tocar tienen la cantidad rellena y `picked = False`. Falta comprobar en la Fase 4 si editar una línea en pantalla lo cambia; hasta entonces no se usa como prueba de conteo.
- **Opinión de Pau tras la recepción:** no echó nada en falta respecto a SAP Business One, y le pareció parecido, más limpio y más intuitivo.

## D-007 · Diseño del generador de datos ficticios · 2026-11-04
- **Contexto:** los mismos datos deben estar en Odoo y en CSV, y `CLAUDE.md` pedía unos 30 artículos.
- **Opciones:** 30 modelos, con más de 200 variantes, u 8 modelos con unas 30 variantes; entradas de los casos solo en CSV o también en Odoo; escribir el modelo común en la Fase 2 o adelantarlo.
- **Elección:** 8 modelos y 32 variantes. `catalogo.py` como fuente única, sin azar. Entradas de los casos también en Odoo. `comun/modelo.py` adelantado, solo con campos. Un pedido por caso, con artículos propios.
- **Por qué:** en Odoo cada variante equivale a una referencia de almacén, y 32 se pueden revisar a mano. Sin las entradas en Odoo, el test de equivalencia de la Fase 4 no tendría qué comparar. Con artículos propios, unos casos no alteran el stock de otros.

## D-008 · El almacén de la tienda lo crea el administrador · 2026-11-04
- **Contexto:** crear el segundo almacén con `carga` falla: activa una función que modifica grupos de permisos.
- **Opciones:** ampliar los permisos de `carga`; usar una clave de administrador; crearlo a mano una vez.
- **Elección:** crearlo a mano como administrador. El generador lo busca por el código `TDA` y se detiene si no existe.
- **Por qué:** `carga` mantiene el mínimo de permisos, y es un paso de un minuto.

## D-009 · Cómo se comprueba el solo lectura · 2026-11-04
- **Contexto:** D-002 dejó `write` y `unlink` sin comprobar. Borrar una recepción contabilizada lo frena una regla de negocio antes de mirar permisos, así que ese intento no demuestra nada.
- **Opciones:** intentar escrituras reales en todos los modelos; preguntar a Odoo con `has_access`, que no tiene efectos.
- **Elección:** las dos cosas: intentos reales solo donde son inofensivos (`write` sobre pedido y recepción, `unlink` sobre pedido confirmado) y `has_access` para 6 modelos.
- **Por qué:** los intentos demuestran que Odoo lo impide de verdad y `has_access` cubre el resto sin riesgo. Resultado: rechazados los tres intentos; solo lectura en 5 modelos; `stock.move.line` confirma la excepción de D-002.

## D-010 · Gravedad de cada discrepancia · 2026-11-10
- **Contexto:** la herramienta clasifica cada discrepancia como grave, aviso o informativa. «Informativa» se muestra, pero no se considera un error. Quien conoce el proceso es Pau.
- **Opciones:** la propuesta inicial de Claude, o la que ajustara Pau tras revisar los 16 casos.
- **Elección:** la propuesta, con un cambio de Pau. Está en `REGLAS`, dentro de `demos/demo_01_verificacion_entradas/logica.py`:

  | Comparación | Grave | Aviso | Informativa |
  |---|---|---|---|
  | Pedido ↔ albarán | Color, talla o variante distintos; línea que no está en el pedido; albarán sin pedido | Cantidad de más; **cantidad de menos (cambio de Pau)**; falta una línea; dato dudoso; línea sin emparejar; albarán de otro pedido | — |
  | Albarán ↔ entrada | Todo: cantidad, variante y líneas que faltan o sobran | — | — |
  | Pedido ↔ entrada | Variante distinta; línea ajena al pedido; entrada sin pedido | Cantidad de más; pedido de la entrada no encontrado | Cantidad de menos; falta una línea |
  | Entrada ↔ stock | Almacén equivocado; stock previo negativo; stock real distinto del esperado | — | — |

- **Por qué:** lo que delata material o registro equivocados es grave. Lo que pide revisar sin ser necesariamente un error es aviso. Una entrega parcial bien registrada es informativa.
- **Cambio de Pau:** que el albarán traiga menos de lo pedido es aviso, no informativa, porque merece atención aunque no sea un error. Por eso el caso 15 da un aviso en el albarán y la entrada sigue siendo informativa. Se ajustó la frase del caso 15 en `CLAUDE.md`.
- **Decididas por Claude, sin objeción de Pau:**
  - Línea de entrada ajena al pedido: grave, igual que en el albarán.
  - Albarán de otro pedido y pedido de la entrada no encontrado: aviso. Se añadieron tras la revisión de código, para no callar cuando falta el pedido.

## D-011 · Albaranes estructurados a mano en la Fase 2 · 2026-11-10
- **Contexto:** dos de las cuatro comparaciones necesitan el albarán, que no llega hasta la extracción con IA de la Fase 3.
- **Opciones:** esperar a la Fase 3, o escribir ya cada albarán tal como debería extraerlo la IA.
- **Elección:** un `caso.json` por caso en `casos/caso_NN/`, con el albarán estructurado y el resultado esperado.
- **Por qué:** las reglas se prueban sin depender de la IA. En la Fase 3, la extracción se medirá contra estos mismos albaranes.
- **Límite:** los 16 casos se diseñaron a la vez que las reglas, así que demuestran cobertura, no precisión. Para comprobar que los tests sí detectan fallos, se estropearon las reglas a propósito, y todos los cambios se detectaron.

## D-012 · Ajustes del modelo y de la carpeta para las reglas · 2026-11-10
- **Contexto:** las reglas necesitaban saber qué variantes son del mismo producto y a qué almacén pertenece cada ubicación, y había que poder importar la demo desde los tests.
- **Elección:**
  - Carpeta renombrada a `demos/demo_01_verificacion_entradas`, porque Python no importa módulos que empiezan por número.
  - Campo `modelo` en `Articulo`.
  - `Ubicacion`, con su almacén.
  - `DatosErp`, lo que entrega cualquier adaptador.
  - Una cantidad dudosa se guarda como `None`: sigue sirviendo para detectar cambios de variante, pero nunca se compara.
  - El stock se compara **por almacén**, sumando sus ubicaciones.
- **Por qué:** sin `modelo`, «color distinto» se confundiría con «sobra una línea y falta otra». Comparar por almacén sigue lo que pide `CLAUDE.md` y evita falsos avisos cuando Odoo guarda el material en un estante dentro del almacén.

## D-013 · Cómo se vigila a la IA · 2026-11-10
- **Contexto:** la IA lee albaranes desordenados, empareja descripciones y redacta textos. La regla 4 prohíbe que invente.
- **Opciones:** confiar en el prompt, o rodear cada salida de reglas deterministas.
- **Elección:** reglas alrededor de cada paso.
  - **Extracción:** salida forzada a un esquema JSON; toda referencia, EAN, número o cantidad debe aparecer literalmente en el albarán, y si no, se anula y se marca como dudosa; un EAN con el dígito de control mal se anula.
  - **Emparejamiento:** solo para las líneas que la regla de referencia o EAN no reconoce, solo con referencias del catálogo y con una confianza mínima de 0,8. Sale siempre como aviso «emparejado por IA», para que lo confirme una persona.
  - **Redacción:** la IA solo describe qué no cuadra. Los orígenes posibles los escribe el código, y un texto con cifras ajenas se descarta.
- **Medición:** 15 casos para ajustar y **4 reservados que no se usaron para ajustar**, en texto y PDF, con varias pasadas.
- **Límites:** la comprobación de la cantidad mira el albarán entero, no línea a línea; los albaranes son ficticios y generados por nosotros; no hay PDF escaneados.

## D-014 · Proveedor de LLM: Claude Haiku 5.5, con Groq como alternativa · 2026-11-10
- **Contexto:** `CLAUDE.md` pedía empezar con Groq y valorar en esta fase si compensa la API de Anthropic, comparando calidad, coste y latencia.
- **Opciones:** Groq `openai/gpt-oss-120b`, porque los modelos Llama de Groq dejaron de funcionar el 16 de agosto de 2026; Claude Haiku 5.5. Sonnet 5.5, Opus 5.5 y Fable 5.1 se descartaron por precio: de 20 a 170 veces más caros por albarán.
- **Comparación medida** con los mismos casos, prompts y reglas:

  | | Groq `gpt-oss-120b` | Claude Haiku 5.5 |
  |---|---|---|
  | 15 casos (60 albaranes) | Perfecto | Perfecto |
  | 4 reservados: perdidas / falsos avisos | 0 / 3 | 0 / 0 |
  | 4 reservados: campos acertados | 100 % | 95,3 % (color sin separar en un caso) |
  | Tiempo por albarán | ~11 s | ~3,6 s |
  | Coste por albarán | ~0,0008 $ | ~0,00046 $ |
  | Temperatura 0 | Sí | No la admite |

- **Elección:** Claude Haiku 5.5 por defecto (`--proveedor anthropic`) y Groq como alternativa (`--proveedor groq`). Decisión de Pau.
- **Por qué:** con la misma seguridad (ninguna discrepancia perdida ni dato inventado), en los reservados dio menos falsos avisos, fue más rápido y salió más barato. Además, lee imágenes y PDF escaneados, lo que servirá si se lee la foto de la etiqueta.
- **Límites:** la diferencia sale de un solo caso reservado, así que la muestra no basta para generalizar. Haiku no admite temperatura 0, así que sus respuestas son menos repetibles. El asistente que hizo la comparación es un modelo de Anthropic; por eso se ciñó a lo medido y la decisión la tomó Pau.
- **Coste de la comparación:** unos 0,04 $ con Haiku y 0,08 $ con Groq.

## D-015 · Qué recepción de Odoo cuenta como «entrada» · 2026-11-11
- **Contexto:** en Odoo hay recepciones sin validar que nadie ha tocado, como el resto de una entrega parcial o la recepción que Odoo crea al confirmar un pedido. La idea era distinguirlas con `picked`, que marca una línea como recogida.
- **Comprobación:** Pau cambió en pantalla una cantidad de 2 a 1 sin validar, y la línea siguió con `picked = False`. Odoo no distingue una recepción contada de una que solo trae la cantidad copiada del pedido.
- **Opciones:** usar `picked`, que no sirve por lo anterior; usar «cantidad distinta de la demanda», que no detectaría una entrada bien contada que coincide con lo pedido; o tratar todas como entradas y que la persona elija cuál revisar.
- **Elección:** toda recepción sin validar o validada es una entrada; la persona elige en la pantalla cuál revisar (Fase 5).
- **Por qué:** es lo único fiable con lo que guarda Odoo. Además confirma el valor de la demo: el riesgo de «copiar del pedido» no lo detecta el propio ERP.

## D-016 · El stock de antes de una entrada ya contabilizada · 2026-11-11
- **Contexto:** el control posterior compara el stock de antes más la entrada con el stock real. En Odoo, una vez validada la entrada, el stock de antes ya no se ve.
- **Opciones:** reconstruirlo con el historial de movimientos, o guardar una foto del stock al revisar la entrada.
- **Elección:** reconstruirlo con las líneas de movimiento hechas antes de la fecha de validación. Cada línea suma en su destino y resta en su origen, contando solo ubicaciones internas.
- **Por qué:** no necesita guardar nada y es lo que haría un informe de auditoría de stock en SAP Business One. Comprobado: coincide con el stock inicial del CSV en las dos entradas contabilizadas.
- **Límite:** si otro movimiento ocurre en el mismo segundo que la validación, quedaría fuera; con los datos de prácticas no pasa.

## D-017 · Adaptador de Odoo: solo lectura y equivalencia · 2026-11-11
- **Elección:**
  - El adaptador tiene su propio lector, que solo deja pasar métodos de lectura (`search_read`, `read`, `search_count`, `fields_get`, `has_access`). Cualquier otro se rechaza antes de llegar a Odoo, además de usar la clave del usuario de lectura.
  - La clave de modelo de un artículo es la plantilla de Odoo; en el CSV, el prefijo. El test de equivalencia comprueba que los grupos de variantes son los mismos, no que la clave coincida.
- **Resultado:** con los datos recién cargados, Odoo y los CSV coinciden en proveedores, artículos, ubicaciones, pedidos, entradas, stock actual y stock de antes. Los 16 casos dan el mismo resultado. Odoo tiene además las 2 recepciones pendientes que el CSV no recoge, y el test exige que sean exactamente esas.
- **Preparado para un Odoo real** tras la revisión de código. Ninguno de estos casos aparecía con los datos de prácticas:
  - Lee también lo archivado, como artículos o ubicaciones que ya no se usan pero siguen en pedidos o en el historial. Solo lista como ubicación lo que está activo.
  - Ignora las líneas de sección y de nota de los pedidos.
  - Toma la referencia de proveedor de la variante o, si no tiene, de la plantilla, eligiendo por secuencia.
  - Si una recepción tiene líneas de varios pedidos, el pedido base es al que pertenecen más.
  - Para el stock de antes, excluye la propia recepción en lugar de depender de la hora exacta, y lee el historial una sola vez.
  - El test de equivalencia solo se salta si Odoo está apagado o sin configurar; una clave caducada es un fallo.
- **Límites (adaptador):**
  - Las cantidades de las entradas se leen en la unidad del documento, y el stock en la del producto. Con todo en unidades, como aquí, coinciden; con compras por cajas habría que convertirlas.
  - Varias compañías no se han probado.

## D-018 · Cuándo se pregunta al proveedor · 2026-11-11
- **Contexto:** al revisar en la pantalla los casos 11 (entrada en azul) y 13 (100 en lugar de 10), la herramienta proponía preguntar al proveedor por un albarán que ya coincidía con el pedido. El error era de nuestra entrada, y la pregunta habría hecho perder tiempo a los dos.
- **Opciones:** preguntar siempre que el material pueda ser el origen; o preguntar solo cuando los documentos del proveedor no cuadran con lo pedido, y en el resto proponer antes un paso interno.
- **Elección:** solo se pregunta al proveedor en pedido ↔ albarán. En albarán ↔ entrada, pedido ↔ entrada y entrada ↔ stock, las reglas añaden un primer paso concreto: revisar el material y la entrada, el almacén o los movimientos anteriores.
- **Por qué:** es como se trabaja en almacén: el material ya está aquí y se comprueba antes de molestar fuera. Responde a la duda que Pau dejó abierta en la Fase 3. La propuso Claude tras la revisión de Pau, y se puede ajustar.
