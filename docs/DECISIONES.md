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

## D-019 · Demo de la PDA: supuestos pendientes de confirmar con compras · 2026-11-12
- **Estado: superada por D-022 (14 nov).** La demo de la PDA se canceló; estos supuestos ya no aplican. Se conserva como historial.
- **Contexto:** la demo 02 (codificación de material nuevo desde la PDA) empieza sin las respuestas de la persona de compras. Son **supuestos**, no decisiones.
- **Supuestos:**
  1. La mayoría de casos son de tipo A: el artículo existe en el ERP sin código de barras.
  2. La etiqueta trae siempre el EAN impreso, más la referencia del proveedor, la descripción, la talla y el color.
  3. El precio no hace falta para entrar el stock; solo para vender.
- **Qué depende de cada uno:**
  - Del 1, el valor del nivel 2 (escribir solo el código de barras) y el reparto del esfuerzo: si la mayoría fueran de tipo B, lo importante sería el borrador de ficha y el CSV de alta, no asociar el EAN.
  - Del 2, el emparejamiento: sin pedido de compra, la etiqueta es la única pista para proponer el artículo. Si solo trae EAN y referencia, el candidato sale de la referencia del proveedor y poco más.
  - Del 3, el estado 3 («en stock, no a la venta»). Si compras exigiera el precio para codificar, el circuito tendría un paso más.
- **Sin respuesta todavía:** cuántos artículos llegan sin codificar, cuánto tarda la codificación y qué datos necesita compras. Sin esas cifras, las «horas al mes» de la propuesta quedan como `[MÉTRICA?]`.

## D-020 · Demo de la PDA: qué trae Odoo 20 Community para codificar · 2026-11-12
- **Estado:** la demo de la PDA se canceló (D-022). Se conserva como referencia; lo de las API keys sigue vigente.
- **Contexto:** no se construye lo que el ERP ya hace. Comprobado en la instalación local (código del módulo `product` y base de datos de prácticas), sin escribir nada.
- **Lo que ya trae:**
  - Campo «Código de barras» en la variante (`product.product.barcode`), texto libre.
  - **Unicidad:** no es una restricción de la base de datos, sino una comprobación en código (`_check_barcode_uniqueness`) que salta al crear o modificar. Rechaza un código repetido en otra variante, en una plantilla con varias variantes o en un embalaje, dentro de la misma compañía.
  - **No vendible:** casilla «Ventas» de la ficha (`product.template.sale_ok`). Los 8 modelos ficticios ya están con `sale_ok = False`, porque el generador los crea así.
  - El precio de venta (`list_price`) nunca está vacío: Odoo pone 1,0 por defecto. «Sin precio» no existe como tal; lo que marca que no se vende es `sale_ok`.
- **Lo que no trae:**
  - App de códigos de barras para PDA: `stock_barcode` figura como no instalable (es de Enterprise). Solo está `barcodes`, la base de nomenclaturas.
  - Circuito de solicitud y validación de un código desconocido: no existe.
  - Permiso «solo modificar» sobre artículos: el único grupo de serie que escribe en `product.product` es «Productos: Crear», que también crea y borra. Odoo 20 guarda los permisos en `ir.access` (operaciones `r`, `crud`…); falta probar si un grupo propio con solo lectura y modificación funciona.
- **Sin comprobar:** si Odoo valida el dígito de control del EAN al guardarlo. En el modelo de producto no se ve esa validación.
- **Estado de los datos:** las 32 variantes tienen código de barras. La Fase 1 tendrá que crear artículos sin código (tipo A).
- **API keys:** las dos caducan el 3 de diciembre de 2026 a las 00:00. Un usuario normal puede crear claves de hasta 90 días (`api_key_duration` del grupo de usuarios). No se prorrogan: se crea otra y se sustituye en `.env`. Con la clave caducada, el test de equivalencia falla (D-017).
- **Corregido el 22 nov (D-036):** 90 días es el tope del grupo, pero la pantalla solo ofrece «1 día» y «1 mes»; «1 año» queda oculto porque supera el tope.

## D-021 · Demo de la PDA: modelo para leer la foto de la etiqueta · 2026-11-12
- **Estado:** la demo de la PDA se canceló (D-022). Se conserva como referencia por si otra demo lee imágenes.
- **Contexto:** hay que leer imágenes con coste mínimo (regla 7). Disponibilidad y precios comprobados hoy, no dados por hechos.
- **Opciones:**

  | | Claude Haiku 5.5 | Groq `qwen/qwen3.8-27b` |
  |---|---|---|
  | Lee imágenes | Sí (API de modelos: `image_input`) | Sí, hasta 3 por petición |
  | Estado | Disponible | «Preview», solo para evaluación |
  | Precio por millón de tokens (entrada / salida) | 0,10 $ / 0,50 $ | 0,80 $ / 4,00 $ |
  | Salida JSON con esquema | Sí | Por comprobar |

  El otro modelo de visión de Groq (`meta-models/muse-spark-open`) pide solicitar acceso. `openai/gpt-oss-120b`, el que usa la demo 01, no lee imágenes.
- **Elección:** Claude Haiku 5.5 por defecto. Groq, solo como comparación opcional en la evaluación de la Fase 3.
- **Por qué:** es unas ocho veces más barato por token, ya está integrado en `comun/llm.py` y no está en fase de pruebas.
- **Coste estimado, sin medir:** menos de 0,001 $ por etiqueta y menos de 0,10 $ por evaluación completa. Se medirá en la Fase 3.
- **Límite:** igual que en D-014, quien compara es un modelo de Anthropic; la decisión se apoya en precios y disponibilidad publicados, y la calidad se medirá con casos reservados.

## D-022 · Demo 02 de la PDA cancelada: la función ya existe en la PDA; el problema es de adopción · 2026-11-14
- **Contexto:** la demo 02 iba a permitir que el almacén pidiera la codificación de material nuevo desde la PDA. El 13 de noviembre Pau comprobó en el trabajo que **la PDA del ERP ya permite codificar productos**. El problema no era técnico, sino de uso: no se sabía o no se usa.
- **Opciones:** seguir con la demo; cancelarla y tratarlo como una propuesta de proceso.
- **Elección:** cancelada. Irá como propuesta de proceso (dar a conocer la función y acordar quién la usa), no como demo. Decisión de Pau.
- **Por qué:** no se construye lo que el ERP ya trae (mismo criterio que D-006). Una herramienta nueva no arregla un problema de adopción.
- **Qué queda de la Fase 0 del 12 de noviembre:**
  - D-019 (supuestos) queda superada.
  - D-020 y D-021 se conservan como referencia. De D-020 sigue vigente lo de las API keys: caducan el 3 de diciembre y se pueden crear de hasta 90 días.
  - No se escribió código ni se instaló nada.
  - La propuesta de dos niveles de escritura en el ERP decae: la regla 3 sigue sin excepciones.
- **Lección:** la Fase 0 comprobó qué traía Odoo, pero no qué hacía ya la PDA del ERP real, que solo puede mirar Pau. Antes de diseñar una demo, la primera pregunta es si el sistema que se usa de verdad ya lo resuelve.
- **Sustituta:** la demo 02 pasa a ser la conciliación de stock negativo, en `demos/demo_02_conciliacion_negativos/`.

## D-023 · Demo 02: cómo representar el caso en Odoo 20 Community · 2026-11-14
- **Contexto:** la conciliación de stock negativo necesita salidas por canal, traspasos, devoluciones de cliente y stock negativo. Comprobado en la instalación local (código del módulo `stock` y base de prácticas), sin escribir nada. Lo marcado como recomendación está **pendiente de confirmar por Pau**.
- **Comprobado:**
  - **Canales sin instalar nada.** Ventas y Punto de venta no están instalados ni hacen falta: un tipo de operación propio de tipo entrega dentro de Inventario (por ejemplo «Ventas web» y «Ventas tienda») basta para distinguir el canal.
  - **Traspasos.** La ubicación «Tránsito entre almacenes» existe, archivada. Un traspaso en dos pasos (salida del origen a tránsito y recepción en el destino) deja el material «en tránsito» mientras no se recibe. Un traslado interno directo no tiene ese estado intermedio.
  - **Devoluciones de cliente.** Odoo las trae de serie: el botón «Devolver» de una entrega crea una recepción enlazada (`return_id`). Para cargar datos es más ligero un tipo de operación propio «Devoluciones de cliente».
  - **Stock negativo.** El módulo no tiene ningún ajuste que lo bloquee, y el código compensa los negativos al dar entrada. Ya hay uno en la base: `IMP-L-NEG` con −3 en `WH/Stock`, creado con un ajuste de inventario para el caso 16 de la demo 01.
  - **Fechas.** Odoo fecha cada movimiento en el momento de validarlo. Al escribir `date_done` en un albarán ya hecho, el código pasa esa fecha a sus movimientos.
- **Sin comprobar (se prueba en la Fase 1):** validar de verdad una entrega sin stock y ver cómo queda en pantalla; si la fecha llega también a las líneas de movimiento; si el usuario de carga puede crear tipos de operación.
- **Recomendaciones:**
  - **Base de datos aparte para la demo 02**, en los mismos contenedores, restaurada desde la copia limpia. Cargar un año de movimientos en `motodemo` rompería el test de equivalencia de la demo 01, que exige que Odoo y los CSV coincidan.
  - Solo Inventario y Compras. Canales y devoluciones con tipos de operación propios; traspasos en dos pasos por la ubicación de tránsito.
- **Depende de una respuesta de Pau:** si en el ERP real el almacén, la tienda y la zona de devoluciones son almacenes distintos o zonas físicas de un solo almacén. De eso depende dónde vive el negativo y cómo se crean las ubicaciones.
- **API keys:** se crean por base de datos. Con dos bases son cuatro claves (lectura y carga en cada una).

## D-024 · Demo 02: respuestas de Pau y reglas acordadas · 2026-11-14
- **Contexto:** la Fase 0 dejó tres preguntas abiertas (D-023 y los supuestos de `CLAUDE.md`). Pau las respondió el 14 de noviembre.
- **Decisiones de Pau:**
  - **Un solo almacén con tres zonas físicas.** El almacén, la tienda y devoluciones son zonas del mismo almacén del ERP: el stock es una única cifra. La división por zona la hace la persona al contar.
  - **La hoja solo trae el stock actual.** El «stock teórico» fue un error al describirla; no existe.
  - **Punto de partida:** acepta la regla, con el matiz de que partir de 0 solo vale si el primer movimiento del periodo es una entrada. Si es una salida, el artículo pasa a «sin punto de partida fiable».
  - **Plan aprobado**, incluida la base de datos de Odoo aparte para la demo 02.
- **Qué implica:**
  - En Odoo, todo el stock de la demo vive en una sola ubicación del almacén. Las zonas no existen en el ERP: solo aparecen en la hoja de recuento y en lo que la persona introduce.
  - El negativo es del almacén entero. Lo contado en cualquier zona suma al físico total.
  - **Los traspasos son con almacenes de franquicias**, que no son de la tienda. Sí mueven el stock: restan cuando se envía y suman cuando se recibe. Entre zonas no hay traspaso, porque son el mismo almacén. Aclarado por Pau.
  - El caso 5 («material en la tienda sin traspaso registrado») queda como material llegado de una franquicia cuyo traspaso de entrada no se registró: está físicamente, pero el ERP no lo ha sumado. Es la lectura de Claude a partir de la aclaración de Pau.
  - En Odoo hará falta un segundo almacén que haga de franquicia, solo como origen y destino de los traspasos.
- **Propuestas de Claude incluidas en el plan (se pueden ajustar):**
  - Señalar la fecha y el movimiento con los que el acumulado pasa a negativo.
  - Si varias explicaciones cuadran a la vez, enseñarlas todas y no elegir.

## D-025 · Demo 02: ampliación del modelo común · 2026-11-14
- **Contexto:** la conciliación necesita el historial de movimientos, la hoja de negativos y el recuento. La demo 01 usa el mismo modelo y no debe cambiar.
- **Elección:**
  - `MovimientoStock`, con **cantidad con signo** (positiva entra, negativa sale) y un estado: `hecho` (ya cuenta en el ERP) o `pendiente` (documentado pero sin registrar).
  - `HojaNegativos` y `Recuento`, con el código tal como llega y la zona como texto.
  - `DatosErp.movimientos`, vacío por defecto.
- **Por qué:**
  - Con signo, el acumulado es una suma, como en un extracto de movimientos. El modelo rechaza una entrada que reste o una salida que sume.
  - **Un solo concepto para todo lo pendiente.** Un pedido por entrar, un traspaso en tránsito y una devolución sin validar son lo mismo para la conciliación: un movimiento que explicaría el negativo si se registrara.
  - El canal es opcional en las ventas, porque aún no se sabe si la exportación del ERP lo distingue (supuesto 1). Un traspaso no es un canal, sino otro tipo de movimiento.
  - La hoja guarda el código sin comprobarlo: que no exista en el ERP es un caso de evaluación, y lo decide la lógica.
  - La zona es texto libre y no está en el ERP: cada almacén tiene las suyas.
- **Lo que no está en el modelo todavía:** el punto de partida, el veredicto y la acción propuesta. Son resultados de las reglas y se definirán con ellas en la Fase 2.
- **Tras la revisión de código:** el modelo rechaza también cantidades que no son un número (`nan`, infinitos), fechas con zona horaria y códigos vacíos. Un `nan` de una celda en blanco habría estropeado en silencio cualquier acumulado.
- **Límite conocido:** el recuento apunta a su hoja solo por el nombre. Con un almacén basta; con varios almacenes y hojas del mismo nombre habría que añadir el almacén.
- **Comprobado:** 26 tests nuevos; los 210 de la demo 01 siguen pasando (236 en total).

## D-026 · Demo 02: base de datos aparte y pruebas técnicas de la Fase 1 · 2026-11-15
- **Contexto:** D-023 dejó tres cosas sin comprobar porque probarlas habría alterado los datos de la demo 01. Pau confirmó además que la exportación de su ERP distingue el canal de las salidas (web o tienda).
- **Hecho:** base `motodemo02` creada en los mismos contenedores, restaurada desde la copia limpia y con una copia del almacén de archivos. Tras las pruebas se volvió a restaurar: está sin datos ficticios.
- **Probado de verdad en `motodemo02`, con el usuario de carga:**
  - **Entrega sin stock:** se valida sin ningún aviso ni asistente y el stock queda en −7.
  - **Entrada posterior:** al dar entrada a 7, el stock vuelve a 0 en un solo registro; Odoo compensa el negativo.
  - **Fechas:** al escribir `date_done` en un albarán ya validado, la fecha pasa al movimiento y a sus líneas. El historial fechado se puede cargar.
  - **Tránsito:** el usuario de carga puede activar la ubicación «Tránsito entre almacenes».
  - **Tipos de operación:** el usuario de carga **no** puede crearlos; Odoo exige ser administrador porque cada tipo crea una secuencia de numeración.
- **Elección:**
  - Los dos tipos de operación de canal («Ventas web» y «Ventas tienda») los crea Pau a mano como administrador, igual que el almacén de la tienda en la demo 01 (D-008).
  - El resto no necesita tipos propios: se distingue por las ubicaciones. De proveedor a stock es una entrada de compra; de cliente a stock, una devolución; de stock a tránsito, un traspaso de salida; de tránsito a stock, uno de entrada.
  - **No hace falta un segundo almacén para la franquicia.** Solo interesa el extracto de nuestro almacén, y la otra mitad del traspaso es de un tercero.
- **Supuesto confirmado:** el canal de las salidas viene en la exportación del ERP, así que el agrupado por canal no necesita plan alternativo.
- **Queda en el contenedor:** una copia temporal de la copia limpia en `/tmp` de la base de datos (5 MB). No se pudo borrar desde aquí; desaparece al recrear el contenedor.

## D-027 · Demo 01: el planificador de Odoo deshace una línea puesta a cero · 2026-11-15
- **Contexto:** al pasar todos los tests con Odoo en marcha, fallan 2 de equivalencia de la demo 01 (las entradas y el caso 11). Sin Odoo, los 210 siguen pasando.
- **Causa, comprobada en la base:** en la recepción en borrador `ENT-DEMO-003`, el generador deja a 0 la línea de `TEJ-38-NEG`, porque la persona registró la entrada en azul. El 12 de noviembre, al arrancar Odoo por primera vez tras la carga, la tarea diaria «Procurement: run scheduler» volvió a reservar esa línea y la dejó en 12, la cantidad pedida. La modificación consta a nombre de `__system__`.
- **No es un fallo del código:** el test hizo su trabajo y detectó que Odoo ya no coincide con los CSV. Habría pasado igual la primera vez que se arrancara Odoo otro día.
- **Lo que enseña:** refuerza D-015. Odoo no solo no distingue una línea contada de una copiada del pedido: además rellena por su cuenta una línea que la persona dejó a 0 en una recepción sin validar.
- **Opciones (decide Pau; no se ha tocado nada):**
  1. Volver a poner esa línea a 0 con el usuario de carga. Es la misma escritura que hace el generador, pero se deshará la próxima vez que corra la tarea.
  2. Desactivar esa tarea en las dos bases de prácticas, como administrador, y después aplicar la opción 1. En este entorno no hay reglas de reabastecimiento, así que no aporta nada.
  3. Cambiar cómo el generador representa la línea no recibida.
- **Recomendación:** la opción 2.
- **Para la demo 02:** de lo pendiente se leerá la cantidad pedida, no la reservada, para que la tarea no cambie el resultado.
- **Hecho el 15 de noviembre, a petición de Pau:** la opción 1. La línea de `TEJ-38-NEG` vuelve a estar a 0, con el usuario de carga y la misma escritura del generador. Con Odoo en marcha pasan los 356 tests.
- **Cerrado el 15 de noviembre:** Pau desactivó la tarea de planificación en `motodemo` y en `motodemo02`, como administrador. Comprobado en las dos bases; con Odoo en marcha pasan los 356 tests. Si se restaura una base desde la copia limpia, la tarea vuelve a estar activa y hay que desactivarla otra vez.

## D-028 · Demo 02: diseño del generador de datos ficticios · 2026-11-15
- **Contexto:** la Fase 1 pide de 6 a 12 meses de movimientos, 3 hojas de negativos y recuentos, en Odoo y en CSV, con los 12 casos de evaluación. Plan aprobado por Pau.
- **Elección:**
  - **Una sola fuente:** `datos_ficticios/negativos/escenario.py`. De ahí salen los CSV y la carga en Odoo, como en la demo 01.
  - **Azar con semilla fija** para las ventas corrientes: siempre salen los mismos datos y nunca se vende lo que no hay. **Las historias de los casos, a mano:** cada caso usa sus propios artículos, que llegan a cero el 10 de octubre, antes de que empiece su historia.
  - **Tamaño:** 8 meses (marzo a octubre de 2026), 27 variantes de 6 modelos, 98 documentos y 432 movimientos. Tres hojas con 16 líneas, exportadas el 2 de noviembre.
  - **Lo pendiente es un movimiento pendiente:** pedidos por entrar y traspasos en tránsito, sin archivos de pedidos aparte.
  - **`movimientos.csv` solo trae el periodo**, como una exportación real; el stock sí incluye lo anterior. Así existe el caso «sin punto de partida».
  - **El recuento trae una línea por artículo y zona, también a cero:** distingue «contado y no hay» de «no contado».
  - **Un caso más, el 13:** un negativo con dos explicaciones posibles (pedido pendiente y traspaso en tránsito), para probar que la herramienta enseña las dos y no elige.
- **Decidido sin respuesta de Pau:** el caso 4 (devolución sin registrar) no tiene ningún documento en el ERP, como dice su título; solo aparece al contar la zona de devoluciones. Si la oficina conociera la devolución antes de registrarla, se añadiría como movimiento pendiente.
- **Ensayo de la carga en `motodemo02`:** tarda 50 segundos. La verificación coincide en los 27 artículos, los 21 pedidos con su fecha, los 422 movimientos hechos con su fecha, los 10 pendientes y el stock, negativos incluidos. Después se restauró la base: sigue sin datos.
- **Dos hallazgos del ensayo:**
  - Odoo 20 devuelve el prefijo de numeración entero (`WH/OUT/`), no solo `OUT`. La carga reconoce el tipo de operación por el último tramo.
  - En este equipo, cada llamada a `localhost` tarda 2 segundos: Windows prueba antes la dirección IPv6, que Docker no publica, y Odoo cierra la conexión tras cada respuesta. El cliente del generador usa ahora `127.0.0.1`; la carga pasa de más de 20 minutos a 50 segundos.
- **Tras la revisión de código:**
  - **Cada cargador solo admite su base.** Al añadir la segunda base, el cargador de la demo 01 habría podido escribir en la de la demo 02 con solo cambiar una variable. Ahora el de la demo 01 rechaza `motodemo02` y el de la demo 02 rechaza `motodemo`.
  - Si la carga falla a medias, dice en qué documento y avisa de que hay que restaurar la base antes de repetir.
  - Las cantidades se escriben en los CSV sin perder decimales, y las fechas con segundos.
  - La verificación comprueba también el tipo de cada movimiento por sus ubicaciones y la fecha prevista de lo pendiente. El ensayo se repitió con estos cambios y coincide igual.
- **Límites:**
  - El ensayo se hizo con las ventas de los dos canales en el tipo de entrega de serie, porque faltaban los tipos «Ventas web» y «Ventas tienda». **Resuelto el mismo día:** Pau los creó y la carga real se hizo con el canal (ver abajo).
  - El lector de la demo 01 (`odoo_adapter`) sigue usando `localhost`; por eso sus tests con Odoo tardan alrededor de un minuto. No se ha tocado.
  - Los datos son ficticios y generados por nosotros: las historias son las que hemos imaginado, no las de un almacén real.
- **Carga real, el 15 de noviembre:** 47 segundos. La verificación da «todo correcto»: 27 artículos, 21 pedidos, 422 movimientos hechos con su tipo y su fecha, 10 pendientes, 68 ventas en el tipo de operación de su canal y el stock de 22 artículos, negativos incluidos.
  - Los dos tipos de canal se habían creado como recepción, que es lo que Odoo propone por defecto. El prefijo era correcto y el cargador los habría aceptado; ahora rechaza un tipo de canal que no sea una entrega. Se cambiaron a entrega con el usuario de carga, que sí puede modificarlos aunque no pueda crearlos.
  - `motodemo02` usa las mismas claves que `motodemo`, repetidas en `.env` con las variables `..._NEGATIVOS`, porque es una copia. Caducan el 3 de diciembre en las dos bases.

## D-029 · Demo 02: reglas de la conciliación (Fase 2) · 2026-11-17
- **Contexto:** la Fase 2 convierte en código, sin IA, lo que Pau hace a mano con cada hoja de negativos. Plan y veredicto esperado de cada caso aprobados por Pau el 15 de noviembre; construido el 17.
- **Antes de contar (momento 1), cinco previsiones:**
  - **Explicado:** una combinación de documentos pendientes suma exactamente el negativo.
  - **Parcial:** lo pendiente no llega al negativo.
  - **Por contar:** lo pendiente lo supera. Se dice cuánto debería quedar si llegó todo; en el caso 11, 2 unidades.
  - **Sin documentos** y **ya resuelto** (el ERP ya no está en negativo porque se registró algo después de exportar la hoja).
  - Además, **código desconocido**.
- **Después de contar (momento 2):**
  - **Lo que hay que explicar** es lo contado menos el stock del ERP *ahora*, no el de la hoja. Con −7 en el ERP y 0 contados, faltan 7 entradas.
  - **Orden de las explicaciones:**
    1. Documentos pendientes que suman exacto o, si no llegan, lo más posible.
    2. Una variante cruzada: otra talla o color del mismo modelo, contada, con unidades de más en el ERP que no explica ningún documento suyo. Solo se adjudica si no hay duda de a quién pertenecen esas unidades (ver abajo).
    3. Material en la zona de devoluciones: una devolución de cliente sin registrar.
    - Lo que queda es «sin explicar».
  - **Nunca se elige:** si varias combinaciones de documentos explican lo mismo, se enseñan todas (caso 13). Con las variantes cruzadas, igual: si las mismas unidades de más podrían ser de dos artículos, no se adjudican a ninguno y se avisa a los dos para revisarlos juntos. Se adjudica una pareja exacta sin rival, o un reparto que solo se puede hacer de una manera.
  - **Recuento dudoso:** se ha contado más que el punto de partida más todo lo que ha entrado o está por entrar. No se concilia y se pide repetir. Sin punto de partida fiable no hay cota, así que no se marca.
  - **Documento frente a patrón:** «explicado» y «parcial» se apoyan en documentos del ERP. «Patrón conocido» es una hipótesis que sale de los números (la variante cruzada) o de dónde está el material (la zona de devoluciones), y la confirma la persona.
- **Acciones propuestas:** dar entrada, recibir el traspaso, registrar la devolución, revisar la variante, investigar, repetir el recuento, revisar el código o ninguna. Siempre las hace la persona en el ERP: la regla 3 no cambia.
- **Gravedad y orden — propuesta de Claude, validada por Pau el 17 de noviembre (como D-010):**
  - **Grave:** quedan unidades sin explicar, o el recuento es dudoso.
  - **Aviso:** está explicado pero hay algo que hacer en el ERP; o el código no existe; o falta contarlo.
  - **Informativa:** ya está resuelto.
  - Se ordena de lo más grave a lo resuelto y, dentro de cada grupo, por modelo, para que las variantes salgan juntas.
- **Hoja de recuento ciega:** no enseña el stock del ERP, para que la cifra no influya en quien cuenta. Pide los artículos de la hoja y las otras tallas y colores del mismo modelo que el ERP da con stock, porque son las que destapan un cruce. Un código desconocido no se pide.
- **Cambio en el escenario de la Fase 1:** el recuento ficticio cuenta ahora esos artículos de más (6 nuevos, que cuadran con el ERP salvo la talla cruzada del caso 6). Solo cambia `recuentos.csv`; Odoo no guarda recuentos.
- **Registro de recuentos validados:** un archivo local en `registros/`, fuera de Git, con lo contado por zona, el veredicto, la acción decidida y la causa. El último de cada artículo es su punto de partida en la próxima revisión (D-024, regla 1). No se valida un recuento dudoso, lo no contado ni un código desconocido; con varias explicaciones, la persona dice cuál confirmó.
  - **Sin contar dos veces:** el registro guarda los documentos de la explicación confirmada y lo que queda por corregir sin documento. En la siguiente revisión, cuando la persona da entrada a esos documentos o registra el ajuste o la devolución, el historial los enseña como «regularización» y no los suma: ese material ya estaba contado.
- **Tras la revisión de código** (ningún fallo crítico; dos importantes y seis medios, todos reproducidos con datos y corregidos con su test):
  - Una variante con unidades de más que ya explicaba una salida pendiente suya se ofrecía igualmente a otra: las mismas unidades contaban dos veces.
  - Si dos artículos pedían las mismas unidades de más, el primero por orden alfabético se las quedaba. Ahora no se elige (ver arriba).
  - Un pendiente mayor que la diferencia solo se avisaba si no había otra explicación parcial; ahora siempre.
  - La corrección del ERP tras validar un recuento se sumaba dos veces en la siguiente revisión (ver «Sin contar dos veces»).
  - Lo contado de un código que no casa con nada se perdía en silencio: ahora se enseña aparte. La zona de devoluciones se reconoce aunque cambien mayúsculas o espacios. Una hoja con códigos repetidos se rechaza al leerla.
  - Con más de 12 documentos pendientes se combinaban los más antiguos; ahora, los más recientes, que son los más probables.
  - La evaluación comprueba ahora que cada documento citado es de ese mismo artículo y con sus mismas unidades, y que cada variante es del mismo modelo.
- **Resultado:** las 16 líneas de las tres hojas dan exactamente lo esperado, sin ningún documento ni variante inventados. Explicados antes del recuento: 8 de 15; después: 9 de 15. Al estropear a propósito nueve reglas, los tests detectan las nueve.
- **Límites:**
  - Los casos se diseñaron junto con las reglas: la evaluación mide que hacen lo previsto, no su acierto con hojas reales.
  - **Caso 5:** el material de una franquicia sin traspaso no tiene ningún rastro en el ERP, así que la regla lo deja como «sin explicar» con las unidades de la tienda a la vista. La hipótesis la propondrá la IA en la Fase 3.
  - **Caso 4:** se atribuye a una devolución sin registrar lo que hay en la zona de devoluciones, aunque alguna unidad pudiera tener ya su devolución registrada. Por eso es un patrón que confirma la persona y no un «explicado».
  - Un pendiente mayor que la diferencia no se usa (no se sabe qué parte llegó); se avisa.
  - Las regularizaciones de un recuento validado se reconocen por sus documentos o por ser ajustes o devoluciones del mismo signo y hasta lo que quedaba por corregir. Un ajuste no relacionado, del mismo signo y justo después, se tomaría por regularización.

## D-030 · Demo 02: IA para hipótesis y causas, y resumen sin IA (Fase 3) · 2026-11-17
- **Contexto:** `CLAUDE.md` pedía tres usos de la IA: hipótesis para lo «sin explicar», un resumen por artículo para la oficina y la clasificación de la nota libre en una causa. Plan aprobado por Pau el 17 de noviembre.
- **Elección:**
  - **El resumen para la oficina, sin IA:** todo lo que dice ya está en el resultado de las reglas, así que se hace con una plantilla (`resumen.py`). Gratis, igual cada vez y sin riesgo de inventar (regla 2). Propuesta de Claude, aceptada por Pau.
  - **Catálogo cerrado de 8 causas** (`causas.py`), aprobado por Pau: entrada, traspaso o devolución sin registrar; variante cruzada; venta sin salida real; error de recuento; merma; otra.
  - **Hipótesis:** el código arma una ficha del artículo (historial agrupado, lo contado por zona, pendientes, lo que explican las reglas y sus avisos) que termina con la lista de lo único que se puede citar. La IA devuelve hasta 3 hipótesis con causa, confianza y evidencias.
  - **Nota:** una causa del catálogo o «dudosa». Una nota vacía no se envía.
- **Controles por código** (endurecidos tras la revisión de código):
  - Una hipótesis con una evidencia que no está en la ficha, o con una causa fuera del catálogo, se descarta entera. Una respuesta mal formada, también.
  - Una frase que nombra un documento que no está en la ficha, o una cantidad que no es una de las cantidades de la ficha, se borra. Las fechas y los números de documento no valen como cantidades: la primera versión del control los aceptaba y dejaba pasar «faltan 11» porque había un 11 en una fecha.
  - «Alta» exige una evidencia fuerte (un documento, otra variante o una zona donde se contó material); si no, baja a «media» y se cuenta.
  - La IA nunca cambia el veredicto ni las unidades.
- **Modelo:** Claude Haiku 5.5, como en la demo 01 (D-014). Groq `gpt-oss-120b` quedó claramente por debajo: menos aciertos, confianza alta sin base y llamadas rechazadas por no cumplir el esquema (ver PROMPTS.md).
- **Resultados (prompt v3):** en los reservados, la causa real entre las 2 primeras en 12 de 15 pasadas deducibles, ninguna confianza alta en las 9 indeducibles y las 30 notas bien clasificadas. Ninguna cita inventada llegó a la persona: los controles quitaron 1 hipótesis y 1 frase.
- **Coste:** unos 0,0003 $ por llamada. Una hoja con 5 artículos sin explicar y sus notas cuesta menos de 0,004 $. Todas las evaluaciones de hoy, unos 0,18 $.
- **Límites:**
  - Muestra pequeña y ficticia, escrita por Claude.
  - **Casos reservados poco independientes:** de los 8, seis son de la misma familia que los de ajuste, con otros números; solo R7 (venta web anulada) y R8 (movimiento tras la exportación) tienen otra estructura. La medida de los reservados puede sobrestimar.
  - Sesgo hacia «venta sin salida» cuando no hay pistas.
  - El caso 5 no se puede deducir bien con lo que tiene la ficha.
  - Las hipótesis sirven para orientar a quien investiga, no como causa: la causa la confirma la persona.

## D-031 · Demo 02: adaptador de Odoo para el historial de movimientos (Fase 4) · 2026-11-17
- **Contexto:** la conciliación tiene que dar lo mismo leyendo de Odoo que de los CSV. Plan aprobado por Pau el 17 de noviembre.
- **Elección:**
  - **`leer_negativos`** en el adaptador común (`comun/adaptadores/odoo_adapter.py`), en solo lectura y con la clave del usuario de lectura de `motodemo02`. Lee artículos, proveedores, el stock del almacén y su historial de movimientos (`stock.move`).
  - **Como una exportación del ERP:** los movimientos hechos, desde una fecha; lo pendiente, siempre, aunque esté previsto antes (un pedido atrasado es justo lo que puede explicar un negativo).
  - **Fuera de Odoo:** la hoja de negativos y el recuento siguen saliendo del CSV, como en la realidad (los pasa la oficina y los teclea la persona).
  - **Traducción:**
    - **Tipo:** sale del uso de las ubicaciones de origen y destino. Una ubicación interna de otro almacén cuenta como tránsito. Entre dos zonas del mismo almacén no se cuenta: el stock del almacén no cambia (así, una recepción en dos pasos cuenta una sola vez).
    - **Canal:** sale del tipo de operación de la venta.
    - **Pendientes:** llevan la cantidad pedida y la fecha prevista.
  - **Nuevo tipo de movimiento: devolución a proveedor.** Resta stock y en el historial sale como un grupo de salidas propio.
  - **Falla cerrada:** la lectura se detiene con un aviso si encuentra algo que no puede traducir sin riesgo de dar una cifra falsa. Por ejemplo, un movimiento de un tipo desconocido (fabricación), una unidad distinta de la del artículo (compras por cajas) o un artículo que la clave no ve.
  - **Consultas acotadas:** solo los movimientos del almacén y del periodo, y solo los albaranes y líneas de pedido que aparecen en ellos.
  - **Lector por `127.0.0.1`:** los 22 tests de Odoo de la demo 01 bajan de unos 65 a unos 14 segundos, sin cambiar ningún resultado. `direccion_directa`, `codigo_corto` y la regla de las ubicaciones viven ahora en el adaptador común, y los usan el cargador y la verificación.
- **Resultado:** contra `motodemo02`, Odoo y los CSV coinciden en proveedores, ubicaciones, artículos (con las variantes agrupadas igual), stock y los 431 movimientos del periodo, campo a campo. Las tres hojas dan el mismo resultado en los dos momentos, y la evaluación de la Fase 2 leyendo de Odoo da «todo lo esperado». Al estropear a propósito tres partes del adaptador, los tests detectan las tres.
- **Tras la revisión de código** (ningún fallo crítico): se corrigieron los pendientes atrasados que se perdían, las devoluciones a proveedor que se descartaban en silencio, las compras en otra unidad que habrían contado mal y las consultas sin acotar. Cada arreglo, con su test.
- **Límites** (documentados, no arreglados):
  - **Fechas en UTC**, tal como las guarda Odoo. Una venta a las 00:30 de Madrid sale el día anterior. El escenario se cargó en UTC y se lee en UTC, así que el test de equivalencia no lo ve.
  - **Una sola compañía.** Con varias, lo que la clave no ve detiene la lectura.
  - **Unidades:** solo artículos que se mueven en su propia unidad; con otra, la lectura se detiene en vez de convertir.
  - **Canal:** una venta con un tipo de operación sin canal configurado sale «sin canal».
  - **Consultas sin paginar:** con cientos de miles de movimientos habría que leer por tramos.

## D-032 · Demo 02: pantalla de oficina, recuento y resultado (Fase 5) · 2026-11-18
- **Contexto:** la Fase 5 pedía una vista de oficina (momento 1), un recuento cómodo desde el móvil (momento 2) y el resultado con la validación de la persona, más la ficha, el guion del vídeo, la propuesta y los logros. Plan aprobado por Pau el 18 de noviembre, con capturas de móvil emuladas en el navegador.
- **Elección:**
  - **Una sola pantalla Streamlit con tres vistas** (`app.py`): 1 · Oficina, 2 · Recuento y 3 · Resultado. La hoja, la vista y el recuento de ejemplo se pueden abrir desde la dirección (`?hoja=Chaquetas&vista=resultado&recuento=ejemplo`), lo que sirve para el vídeo, las capturas y los tests.
  - **Recuento ciego también en pantalla:** la vista 2 no enseña la cifra del ERP, igual que la hoja descargable. Una casilla por zona, vacía hasta que se teclea; un artículo cuenta como contado si tiene algo escrito, y sus zonas vacías valen 0 con un aviso en el resultado.
  - **Hora del recuento:** la del último número tecleado, no la de abrir el resultado. Los movimientos de después no los ha visto quien cuenta.
  - **IA solo bajo demanda:** dos botones con su coste aproximado (hipótesis para lo «sin explicar» y causa del catálogo a partir de la nota). Sin pulsarlos, la pantalla no llama a la IA ni cuesta nada. La causa propuesta aparece elegida en el desplegable y la persona la puede cambiar.
  - **Validación:** la persona elige la acción (propuesta: la primera que se puede decidir), dice cuál de las explicaciones se confirmó si hay varias (la pantalla no preselecciona ninguna), anota la causa y valida. Queda en el registro local de D-029. No se valida un recuento dudoso, lo no contado ni un código desconocido.
  - **«Ya validado»** quiere decir validado en esta revisión (después de exportar la hoja) y con las mismas cifras por zona: si la persona corrige el recuento, lo puede validar de nuevo, y el último es el que cuenta.
  - **Lo validado no cambia la revisión en curso:** `registro.referencias` solo usa los recuentos anteriores a la exportación de la hoja. Lo de hoy es el punto de partida de la próxima.
- **Tras la revisión de código** (ningún fallo crítico; cuatro importantes y cinco medios, corregidos con sus tests):
  - La hora del recuento era la de abrir el resultado.
  - Un recuento corregido seguía como «validado» y no se podía volver a validar.
  - Con varias explicaciones, la pantalla dejaba marcada la primera: un clic en «Validar» la confirmaba sin que la persona eligiera.
  - La causa propuesta por la IA podía no aparecer en el desplegable.
  - Además: la acción propuesta caía en «Investigar» si la primera no se podía decidir; el botón de la causa quedaba desactivado hasta salir del campo de texto; un error al guardar el registro no se avisaba; el registro se leía una vez por artículo; y faltaba el aviso de zonas sin rellenar.
  - Un fallo propio, encontrado al escribir los tests: Streamlit borra el valor de una casilla que no se dibuja, así que al cambiar de vista se perdía lo contado. Se conserva reescribiendo esas claves al principio de cada ejecución.
- **Resultado:** 27 tests de la pantalla sin navegador (AppTest), con los veredictos de las tres hojas iguales a los de la evaluación. 558 tests en total con Odoo en marcha. Probada en el navegador en escritorio y en móvil emulado; capturas en `docs/capturas/demo02_*.png`.
- **Límites:**
  - Sin usuarios ni permisos: quien cuenta podría abrir la vista de oficina y ver la cifra del ERP.
  - El registro es un archivo local; en un uso real iría a una base de datos compartida.
  - Las capturas de móvil se hicieron con Edge sin ventana a 500 px de ancho, el mínimo que admite; no en un móvil real.

## D-033 · Demo 03: qué trae Odoo 20 Community y qué cubre la gestión de alertas de SAP Business One · 2026-11-22
- **Contexto:** no se construye lo que el ERP ya hace. Comprobado en la instalación local (código de los módulos y consultas de solo lectura a las bases) y, para SAP, solo con documentación pública: nunca el SAP real.
- **Odoo 20 Community, lo que ya trae:**
  - **Reglas de automatización** (`base_automation`): disparadores como «el estado pasa a», «al crear» o «al modificar», con acciones como crear una actividad, enviar un correo o llamar a un webhook. Viene en Community pero **no está instalado** en las bases de prácticas.
  - **Actividades** (`mail.activity`): las recepciones y los productos admiten tareas asignadas a una persona, y la barra superior enseña un contador de actividades pendientes.
  - **Reglas de reabastecimiento** (`stock.warehouse.orderpoint`): mínimo por producto y ubicación, pensado para comprar. Equivale al stock mínimo por almacén de SAP (OITW). Hay 0 en las bases.
  - **Lotes de transferencias** (`stock.picking.batch`), dentro del módulo de Inventario.
  - **Categorías de producto**: hoy solo existen las de serie («Bienes», «Servicios», «Expenses»).
- **Odoo, lo que no trae:** un aviso agrupado por modelo; la respuesta de la tienda con cantidades («lo pido», «ya lo tengo», «no lo quiero»); la lista de bajada por franja. Una regla de automatización avisaría por recepción, no por modelo, y escribiría en Odoo.
- **SAP Business One, según la documentación pública:**
  - La alerta predefinida de **desviación del stock mínimo** salta al dar **salida** por debajo del mínimo: el momento contrario al de esta demo.
  - Las **alertas de usuario** son una consulta guardada con una frecuencia (minutos, horas, días…) y unos destinatarios, que tienen que ser usuarios de SAP (mensaje interno, correo o SMS). Saltan si la consulta devuelve filas. Una consulta sobre las entradas de mercancía (OPDN y PDN1) cruzada con el diario de almacén (OINM) cubriría el disparador.
  - **No cubre:** el estado de cada aviso (la alerta se repite mientras la consulta devuelva filas; hay que acotarla por fechas), la respuesta de la tienda, el contador de pendientes ni la lista de bajada. La tienda necesitaría usuario de SAP.
- **Elección:** en la propuesta, el **primer nivel** es configurar una alerta de usuario en SAP (o una regla de automatización en Odoo). La herramienta aporta lo que viene después del aviso: agrupar, responder, contar y planificar la bajada.
- **Sin comprobar:** el comportamiento de las alertas en la versión de SAP de la empresa; que la regla de automatización de Odoo salte una sola vez al validar una recepción (el estado es calculado).

## D-034 · Demo 03: tecnología de la web app, base de datos y reglas acordadas · 2026-11-22
- **Contexto:** la demo 03 es el primer módulo de una web app que simula una PDA. Pau aprobó el plan de la Fase 0 el 22 de noviembre; las propuestas de Claude quedan como reglas por defecto, ajustables.
- **Tecnología (opciones):** Streamlit, Flask + Jinja2 + HTMX, FastAPI + Jinja2 + HTMX, o una SPA con React o Vue.
- **Elección: FastAPI + Jinja2 + HTMX, con SQLite de la librería estándar.**
  - **Por qué:** FastAPI valida con pydantic, como el modelo común; las rutas y los formularios se ven, así que se aprende cómo funciona una web de verdad (petición, ruta, plantilla, respuesta); los tests de interfaz van sin navegador con `TestClient`; HTMX es un solo archivo y evita casi todo el JavaScript. Funciones normales, sin `async`, para no añadir conceptos.
  - **Descartadas:** Streamlit (reejecuta el script entero, no controla el HTML ni las direcciones y cuesta tener a la tienda y al almacén a la vez); Flask (válida, pero la validación con pydantic sería a mano); React o Vue (otro lenguaje y un paso de compilación).
  - **SQLite sin ORM:** para aprender SQL y no añadir dependencias.
  - **Por instalar en la Fase 3**, con el OK de Pau: `fastapi`, `uvicorn`, `jinja2`, `python-multipart` y el archivo de HTMX en `app_pda/estaticos/` (sin CDN).
- **Base de datos `motodemo03`**, creada el 22 de noviembre desde la copia limpia. Cargar entradas en `motodemo` o `motodemo02` rompería sus tests de equivalencia (en la 02 se comparan 431 movimientos campo a campo). Trae activa la tarea «Procurement: run scheduler» (D-027) y las claves de la copia limpia, que caducan el 3 de diciembre.
- **Reglas por defecto:**
  - **Variante nueva:** una talla o color que entra por primera vez de un modelo que ya existía es «variante nueva», dentro del aviso del modelo.
  - **Origen de la entrada (caso 11):** las compras a proveedor y los traspasos que llegan de franquicias pueden avisar; las devoluciones de cliente no, porque necesitan revisión antes de volver a la venta.
  - **Aviso ya respondido:** una entrada nueva del mismo modelo lo reabre solo con las variantes que no se habían respondido; el número vuelve a subir.
  - **Franjas:** cada una con hora de corte y hora de bajada. Ejemplo hasta saber las reales: pedidos hasta las 9:30 bajan a las 10:00, y hasta las 15:30 bajan a las 16:00. Lo pedido después del último corte va a la primera franja del día siguiente.
  - **Mínimo:** 5 por defecto, configurable por familia en la demo, no en el ERP.
- **Exposición en la red:** solo la web app escucha en la red local, para probarla desde el móvil; Odoo sigue en `127.0.0.1`. Sin usuarios ni contraseñas y con datos ficticios: aceptable en la Wi-Fi de casa, nunca fuera. La primera vez, Windows preguntará si permite Python en redes privadas: lo decide Pau.
- **Hitos orientativos:** fases 0–2 hacia el 29 de noviembre; la 3, hacia el 6 de diciembre; la 4 y la 5, a mediados de diciembre.

## D-035 · Demo 03: ampliación del modelo · 2026-11-22
- **Contexto:** la demo necesita la familia de cada artículo, y la web app tiene que guardar avisos, respuestas y listas de bajada.
- **Elección:**
  - **Modelo común:** solo `Articulo.familia`, opcional. Es lo único que entrega un adaptador; las demos 01 y 02 no cambian.
  - **Modelo de la demo** (`demos/demo_03_aviso_llegadas/modelo.py`): `Aviso` (uno por modelo, con sus `VarianteAvisada` y sus respuestas), `RespuestaTienda` (con `LineaPeticion` si es «lo pido»), `Franja` y `ListaBajada`. No van en el común porque no los entrega ningún adaptador: los producen las reglas y los guarda la web app, igual que los veredictos de la demo 02 (D-025).
  - **Sin modelo propio para «entrada validada»:** el disparador usa `MovimientoStock`, que ya tiene fecha, tipo, documento y cantidad. El stock de antes de una entrada es el stock actual menos los movimientos hechos desde ella, incluida; no necesita punto de partida, a diferencia de la demo 02.
  - **Inmutable:** responder crea un aviso nuevo con la respuesta añadida.
- **Qué rechaza el modelo:** un aviso sin variantes o con variantes repetidas; actualizado antes de crearse; respuestas a variantes que no están, repetidas o anteriores al aviso; «lo pido» sin cantidades y «ya lo tengo» con ellas; cantidades no enteras o no positivas; una franja que corta después de bajar; una lista de bajada con variantes repetidas (la regla las suma).
- **Tras la revisión de código** (ningún fallo crítico; dos altos y varios medios, corregidos con sus tests):
  - «Lo pido» podía responder a dos variantes y dar cantidad solo a una: la otra quedaba respondida sin cantidad y desaparecía de las pendientes. Ahora cada variante de un «lo pido» necesita su cantidad; si la tienda quiere una y no otra, son dos respuestas.
  - Responder con `model_copy` no volvía a comprobar el aviso. Ahora se responde con `Aviso.con_respuesta`, que lo comprueba entero.
  - Las cantidades aceptan «3», que es lo que envía un formulario, y rechazan 2,5 y `True` (pydantic convertía `True` en 1).
  - Una respuesta no repite variantes; talla y color no pueden ir vacíos; una franja tiene que cortar antes de bajar (no a la misma hora) y sus horas van sin zona horaria.
  - **Sin cambiar, a propósito:** `pendientes` es una propiedad y no sale al convertir el aviso a JSON; si la web app lo necesita, se cambia en la Fase 3. Los códigos aceptan espacios en blanco, porque cambiarlo tocaría el modelo común de las demos 01 y 02. Las unidades recibidas siguen siendo decimales, como el resto de cantidades del ERP.
- **Comprobado:** 48 tests nuevos; los 558 anteriores siguen pasando con Odoo en marcha (606 en total).

## D-036 · Claves de Odoo renovadas: una pareja por base · 2026-11-22
- **Contexto:** las claves del 3 nov caducaban el 3 de diciembre. `motodemo02` y `motodemo03` salieron de la copia limpia y compartían esas mismas claves con `motodemo`.
- **Hecho:** Pau creó dos claves (lectura y carga) en cada base, borró las viejas y desactivó el planificador en `motodemo03`. Ahora cada clave funciona solo en su base. Se comprobó sin ver los valores: cada una se probó contra las tres bases y se preguntó a Odoo, sin escribir nada, si podía crear una recepción (lectura no, carga sí).
- **Duración (opciones):** «1 mes», lo que ofrece la pantalla con el tope de 90 días del grupo de usuario interno, o subir ese tope a 365 días en cada base para que aparezca «1 año».
- **Elección:** «1 mes». Las nuevas caducan el 22 de diciembre de 2026, en plena Fase 4–5 de la demo 03.
- **Por qué:** no cambia la configuración de seguridad de Odoo. Subir el tope sería razonable en un entorno local con datos ficticios, pero en una empresa real convienen claves cortas.
- **Corrige D-020:** decía «hasta 90 días». Es el tope, pero la pantalla no lo ofrece.

## D-037 · Demo 03: diseño del generador de datos ficticios (Fase 1) · 2026-11-22
- **Contexto:** la Fase 1 pide un catálogo con familias, stock previo variado, artículos nuevos y entradas en varios días, en CSV y en Odoo, con los 12 casos de evaluación. Plan aprobado por Pau el 22 de noviembre.
- **Elección:**
  - **Una sola fuente:** `datos_ficticios/llegadas/escenario.py`, como en la demo 02 (D-028). De ahí salen los CSV y la carga en `motodemo03`.
  - **Todo a mano, sin azar:** una compra inicial por modelo a primeros de septiembre y ventas repartidas hasta el 14 de noviembre, que dejan cada variante en el nivel de su caso (0, −2, 3, 5, 8…). La semana de evaluación va del lunes 16 al viernes 20 de noviembre.
  - **Tamaño:** 8 modelos y 43 variantes en cuatro familias (cascos con mínimo 2; chaquetas, pantalones y guantes con 5), 26 documentos y 156 movimientos.
  - **Lo esperado también va a mano:** los 7 avisos con sus variantes, tipo, stock de antes, unidades y documentos; las 6 listas de bajada; el contador en seis momentos. Es el examen de las reglas de la Fase 2, así que no se calcula con ellas. Los tests comprueban que el examen cuadra con los datos (stock de antes, unidades, tipos y contador).
  - **Dos casos más:** el 13 (traspaso de una franquicia que repone una variante a 0) y el 14 (un aviso respondido que se reabre solo con un color nuevo), para probar las reglas de D-034.
  - **Casos que distinguen una regla mal hecha** (tras la revisión de código): una venta posterior hace que «stock actual menos la entrada» dé 4 en el pantalón L, que tenía 6, así que una regla que no mire los movimientos de después daría un aviso falso; una petición justo a las 15:30, la hora de corte.
  - **Sin pedidos de compra:** la demo solo necesita saber qué entró, cuándo y de dónde. Compras, devoluciones de cliente, traspasos y ventas usan los tipos de operación de serie y se distinguen por sus ubicaciones, como en la demo 02.
  - **Familias = categorías de producto de Odoo**, creadas por el usuario de carga (comprobado con `has_access` antes de cargar). El mínimo no va a Odoo: es configuración de la herramienta.
  - **CSV:** lo del ERP con el mismo formato que la demo 02, más la columna `familia`; aparte, mínimos, franjas, respuestas de la tienda, avisos y listas esperados, contador esperado y casos. El adaptador CSV común lee la familia como columna opcional (`leer_articulos`) y tiene `leer_llegadas`.
  - **Reutilización:** la carga y la verificación usan funciones de las demos 01 y 02, también algunas privadas (`_cerrar`, `_transito`, `_ubicacion`, `_albaranes`…), sin moverlas. Moverlas tocaría el código de demos cerradas; si cambian, los tests de la demo 03 lo detectan.
- **Resultado:** carga real en `motodemo03` en 16 segundos. La verificación con la clave de lectura da «todo correcto»: 3 proveedores, 43 artículos con su familia, 156 movimientos con su tipo y su fecha, ningún albarán sin validar ni cancelado, y el stock de 42 artículos (uno queda a cero). Una segunda carga se detiene sin escribir nada. 59 tests nuevos; 665 en total con Odoo en marcha.
- **Tras la revisión de código** (ningún fallo crítico ni alto; el revisor recalculó a mano los avisos, las listas y el contador, y cuadran): se añadieron los dos casos que distinguen una regla mal hecha, el contador esperado en CSV, la verificación de los proveedores y de los albaranes en borrador o cancelados, y se corrigió el nombre de un test que prometía más de lo que probaba.
- **Pendiente de decidir en la Fase 2:**
  - Qué pasa con lo pedido el viernes por la tarde o el sábado: «el día siguiente» ¿es el siguiente día de bajada?
  - Si una entrada de una variante que ya está en un aviso pendiente suma sus unidades aunque por sí sola no avisara. El escenario no lo usa, para no dar por buena una regla sin hablarla.
  - El orden de las líneas en la lista de bajada (el examen sigue el de la entrada).
- **Límites:**
  - **Fechas en UTC**, como en la demo 02 (D-031): en la pantalla de Odoo se ven con una hora más. Las franjas y el contador dependen de la hora, así que la Fase 4 tendrá que tratarlo.
  - Si la carga se interrumpe con Ctrl+C, no avisa de que hay que restaurar la base.
  - Datos ficticios escritos por nosotros: las historias son las imaginadas, no las de una tienda real.

## D-038 · Demo 03: cómo se hacen hoy las listas de bajada (explicado por Pau) · 2026-11-22
- **Contexto:** D-034 suponía dos bajadas al día (primera hora y después de comer). Pau explicó el 22 de noviembre cómo funciona de verdad. Sustituye a las franjas de ejemplo de D-034 y a las tres preguntas abiertas de D-037.
- **Cómo funciona hoy:**
  - La tienda abre de lunes a viernes, el primer sábado de cada mes y algunos sábados más en Navidad.
  - **Una lista al día:** la tienda la hace por la tarde, al cerrar, y el almacén la prepara y la baja a la mañana siguiente de apertura. La del viernes por la tarde se baja el lunes por la mañana.
  - **Si el sábado se abre:** la lista del jueves por la tarde se prepara el viernes por la mañana, y el viernes por la tarde se preparan las listas para el sábado.
  - **Una lista por sección de la tienda**, es decir, por familia (cascos, chaquetas…).
  - Las listas las genera un algoritmo cuya lógica Pau no conoce todavía; lo va a preguntar.
  - Los pedidos web siguen otro circuito (lo del viernes por la tarde y del sábado se prepara el lunes) y no entran en esta demo.
- **Acordado:**
  - Una entrada de una variante que ya está en un aviso pendiente **suma sus unidades** al aviso, aunque por sí sola no avisara. Si esa variante ya estaba respondida, no lo reabre.
  - **Orden dentro de cada lista** (que ya es de una familia): modelo por orden alfabético de la descripción, color y talla en su orden natural (XS, S, M, L, XL, XXL; 40, 42, 44). Lo ideal sería ordenar por ubicación del almacén, pero aquí el stock está en una sola ubicación.
- **Qué cambia en la demo:** lo que pide la tienda desde la PDA se suma a la lista del día de su familia, en vez de crear bajadas sueltas. Las franjas del modelo de la Fase 0 (corte y bajada el mismo día) no sirven: se sustituyen en la Fase 2 por un calendario de listas (hora de cierre, bajada a la mañana siguiente de apertura y sábados abiertos). Los datos de Odoo no cambian; solo las respuestas de la tienda y lo esperado del escenario, que no están en Odoo.
- **Hipótesis de Claude, que la experiencia de Pau respalda:** si el algoritmo repone lo que se vende en la tienda (quizá con algún extra), un artículo nuevo nunca entra en la lista, porque allí no tiene ventas. Pau lo confirma por experiencia: los productos nuevos nunca aparecen en las listas. Eso explica por qué la tienda se entera por los clientes, y es justo el hueco que cubre el aviso. Falta confirmar la lógica del algoritmo.
- **Horario (respuestas de Pau, 22 nov):**
  - La lista de la tarde se cierra a las **20:00**, la hora de cierre de la tienda. Lo pedido después va a la lista del siguiente día de apertura.
  - La bajada se hace a la mañana siguiente de apertura, **entre las 10:00 y las 12:00**.
  - **Si el sábado se abre,** la lista del viernes se cierra hacia las **18:00** y se prepara esa misma tarde. La lista del sábado se cierra a las 20:00 y se baja el lunes.
  - **Los festivos se cierra siempre:** cuentan como un domingo.
- **Pendiente de Pau:** la lógica del algoritmo que hace las listas.

## D-039 · Demo 03: reglas del aviso, del contador y de las listas de bajada (Fase 2) · 2026-11-22
- **Contexto:** la Fase 2 pide las reglas sin IA: disparador, agrupación por modelo, estados del aviso, contador y listas de bajada, con tests. Plan aprobado por Pau el 22 de noviembre, con el horario real de las listas (D-038).
- **Decisión de Pau:** una variante que la tienda ya respondió y que vuelve a cumplir el disparador **abre un aviso nuevo del modelo**: la respuesta anterior era sobre la llegada anterior. El aviso anterior queda como histórico.
- **Elección:**
  - **Funciones puras, sin estado guardado:** con los datos del ERP, las respuestas de la tienda y un momento, devuelven los avisos, el contador y las listas de ese momento. La web app de la Fase 3 solo tendrá que guardar las respuestas; los avisos se recalculan, así que lo guardado y lo que dice el ERP no pueden desincronizarse.
  - **`disparador.py`:** cada entrada de compra o de traspaso de franquicia, por variante, con su stock de antes (stock actual menos lo hecho desde ella, D-035) y su tipo, o sin tipo si no avisa. Una devolución de cliente no cuenta. Lo del mismo segundo se ordena como llega en los datos.
  - **`avisos.py`:** un aviso por modelo, con actualización, suma de unidades de una variante pendiente (D-038), reapertura con variantes nuevas (D-034) y aviso nuevo si una variante respondida vuelve a avisar. Una respuesta a algo que no está pendiente detiene el cálculo en vez de ignorarse. El contador cuenta modelos, no avisos.
  - **Puesta en marcha:** solo avisan las llegadas desde que la herramienta empieza a funcionar. Lo anterior sirve para saber si algo es nuevo; sin esta fecha, las compras de septiembre del escenario salían como avisos «nuevos» que nadie iba a revisar. Lo descubrió la evaluación.
  - **`bajada.py`:** el calendario de D-038 (cierre a las 20:00 incluidas, a las 18:00 la víspera de un sábado abierto con bajada esa tarde, festivos y sábados cerrados al siguiente día de apertura) y una lista por día y familia, ordenada por modelo, color y talla en su orden natural.
  - **Modelo:** las franjas de la Fase 0 se sustituyen por un `Calendario`; la lista de bajada es por día y familia; cada variante avisada guarda la hora de su llegada, y el aviso comprueba que nadie responde antes de que llegue.
  - **`configuracion.py`:** lee de CSV lo que no es del ERP (mínimos, calendario, puesta en marcha y respuestas).
  - **`evaluacion.py`:** lee solo CSV y compara variante a variante con el examen escrito a mano, más el contador y las listas en su orden.
- **Resultado:** 30 de 30 variantes avisadas iguales (ninguna perdida ni falsa), el contador bien en los 6 momentos, las 15 líneas de las listas iguales y en su orden, y los 14 casos bien. Al estropear a propósito el mínimo de los cascos o quitar una respuesta, la evaluación lo detecta y señala el caso. 91 tests nuevos; 756 en total con Odoo en marcha. Coste: 0 €.
- **Tras la revisión de código** (ningún fallo crítico; dos altos, corregidos con sus tests):
  - El disparador era cuadrático: con 20.000 movimientos tardaba más de un minuto y medio. Ahora hace una sola pasada con sumas acumuladas por variante.
  - Dos entradas de la misma variante en el mismo segundo salían las dos como «primera». Ahora se ordenan como llegan.
  - Además: tallas raras que rompían el orden; dos modelos con la misma descripción que se mezclaban en la lista; un fallo solo de orden en las listas que no marcaba ningún caso; coincidencias de referencias por prefijo que daban falsos fallos; la familia, que no se comparaba.
- **Límites:**
  - **Sin la historia completa no se sabe si algo es nuevo:** el disparador necesita las entradas desde el alta del artículo. Con una exportación de un periodo corto, un artículo antiguo saldría como «nuevo».
  - **Mismo segundo:** el orden lo da el ERP o el CSV; si dos movimientos de una variante se registran en el mismo segundo y en otro orden, el stock de antes podría cambiar.
  - **Los avisos pendientes no caducan.** Se verá en la Fase 3.
  - **Una petición sin aviso** solo se rechaza al calcular los avisos; la web app tendrá que validarla antes de guardarla.
  - **Fechas en UTC** al leer de Odoo (D-031, D-037): pendiente de la Fase 4.
  - El examen lo escribimos nosotros junto con las reglas: mide que hacen lo acordado, no su acierto con datos reales.

## D-040 · Demo 03: la web app de la PDA (Fase 3) · 2026-11-22
- **Contexto:** la Fase 3 pide la web app que simula una PDA, con la sección «Llegadas» y su número en rojo, la respuesta de la tienda y la vista del almacén, preparada para recibir el recuento de la demo 02 en enero. Plan aprobado por Pau el 22 de noviembre, con la instalación y la descarga.
- **Instalado (con permiso de Pau):** fastapi 0.165.0, python-multipart 0.0.34 y su dependencia annotated-doc 0.0.7. Antes, una instalación simulada (`pip --dry-run`) confirmó que no cambiaba ningún paquete existente (Streamlit sigue igual). `uvicorn` 0.54.0 y `jinja2` 3.1.6 ya estaban. **HTMX 2.0.11** descargado a `app_pda/estaticos/`; se comprobó que es idéntico al del paquete oficial de npm (huella sha512 del registro).
- **Elección:**
  - **Andén, «prototipo de PDA»:** nombre y aspecto propios (cartelería de almacén: papel claro, tinta negra, ámbar de señalización, botones de 56 px o más). No imita a SAP ni a ninguna empresa.
  - **Secciones:** «Llegadas» (número en rojo que se actualiza solo cada minuto con HTMX), «Bajadas» (las listas por día y familia, con imprimir, CSV y «marcar como bajada») y «Recuento», desactivada hasta enero. Cada sección es un módulo (`app_pda/modulos/`).
  - **Capas:** las rutas no calculan nada; `servicio.py` llama a las reglas de la Fase 2; `registro.py` guarda en SQLite solo las respuestas, las bajadas marcadas y la hora de la demo (con SQL escrito a mano y consultas con parámetros); `fuente.py` lee el CSV (Odoo en la Fase 4).
  - **POST-redirect-GET** al responder y **validación en el servidor:** cantidades enteras hasta 9.999, solo variantes pendientes y las reglas aceptando la respuesta antes de guardarla.
  - **«Pedir lo marcado»** pide solo lo que tiene cantidad; lo demás sigue pendiente. «Ya lo tengo» y «No lo quiero» valen para todo lo pendiente.
  - **Modo demo:** un reloj simulado para recorrer la semana del escenario («siguiente llegada», ir a una hora, empezar de cero). Se desactiva con `PDA_MODO_DEMO=0`.
- **Resultado:** 53 tests de la app sin navegador y 7 del registro; uno teclea desde la PDA todas las respuestas de la semana y comprueba que las listas y el contador son los del examen. 809 tests en total con Odoo en marcha. Probada en el navegador con tamaño de móvil (375 px): el flujo de la tienda, el error al pedir sin cantidad y las bajadas.
- **Fallos encontrados al probar en el navegador** (los tests no los veían, ahora tienen su test): un choque de nombres pintaba la lista de avisos en lugar del número en la pantalla de llegadas; la cabecera no cabía con «miércoles»; recargar tras un error daba 405.
- **Tras la revisión de código** (ningún fallo crítico; tres altos, corregidos con sus tests):
  - **Dos móviles respondiendo a la vez** al mismo aviso podían guardar las dos respuestas, y desde entonces todas las pantallas daban error. Ahora comprobar y guardar va bajo un cerrojo.
  - **Una hora con zona horaria** en el panel de demo, o **una cantidad gigantesca**, daban error 500. Ahora se rechazan con un mensaje.
  - Además: los POST que vienen de otra web se rechazan (CSRF, comprobando `Origin` o `Referer`); cabeceras de seguridad con una política (CSP) que no deja código ni estilos sueltos; sin `/docs` ni `/openapi.json`; errores en HTML y no en JSON; el CSV antepone un apóstrofo a lo que Excel tomaría por fórmula; el estado se calcula una vez por petición; un segundo toque no reenvía el formulario; un solo título principal por pantalla y el contador anunciado a los lectores de pantalla.
- **Límites:**
  - **Sin usuarios ni contraseñas:** quien esté en la Wi-Fi puede abrirla. Prototipo con datos ficticios, solo para la red de casa.
  - **Un solo proceso:** el cerrojo sirve con un servidor; con varios haría falta bloquear en la base de datos.
  - **Los avisos no caducan;** los de más de 7 días se marcan como «antiguo».
  - **Una familia con «/» en el nombre** no funcionaría en las direcciones de las bajadas; las del escenario no lo tienen.
  - Probada solo en el móvil de Pau y en el navegador del ordenador; falta probarla en otros navegadores.
- **Prueba en el móvil de Pau (22 nov):** funciona en la Wi-Fi de casa y Pau la valida («va bien»). Para que cargara hicieron falta dos cosas de su lado: poner la red de Windows como privada y permitir Python en el firewall solo para redes privadas (había una regla antigua que lo permitía solo en públicas; ahora las públicas están desactivadas). La IP que se pone en el móvil es la del ordenador, no la del propio móvil.

## D-041 · Demo 03: lectura de Odoo en la hora de la tienda (Fase 4) · 2026-11-24
- **Contexto:** la Fase 4 pide leer de Odoo, en solo lectura, las entradas validadas y el stock de antes por variante, con el mismo resultado que desde los CSV. Plan aprobado por Pau el 24 de noviembre, con las opciones B (horas) y 1 (código de modelo).
- **Las horas: Odoo guarda en UTC.** Odoo guarda todas las fechas en UTC y las enseña en la hora del usuario: en noviembre, Madrid va una hora por delante; en septiembre, dos (horario de verano). La primera carga de `motodemo03` (D-037) escribió las horas de la tienda como si fueran UTC: en la pantalla de Odoo, la entrada de las 8:30 salía a las 9:30. En la demo 02 quedó como límite (D-031); aquí importa más, porque hay horas que mandan (el cierre de la lista a las 20:00 y que la tienda no responda antes de que llegue el material).
- **Opciones de horas:** A) no convertir y documentarlo, como en la demo 02; B) convertir de UTC a la hora de la tienda al leer y corregir los datos de `motodemo03`. **Elegida B.**
- **Elección:**
  - **`hora_local` y `hora_utc`** en el adaptador común, con `zoneinfo` y la zona `Europe/Madrid` (horario de verano incluido). Rechazan una fecha que ya traiga zona.
  - **`leer_llegadas`** en el adaptador común: reutiliza la lectura de la demo 02 desde la primera entrada y sin canales, y cambia tres cosas: las fechas a hora de la tienda, la **familia** (la ruta completa de la categoría de producto) y el **código de modelo**. Las demos 01 y 02 no cambian.
  - **Código de modelo (opción 1):** la referencia sin sus dos últimos tramos, talla y color (`CHU-M-NEG` → `CHU`), igual en todas las variantes de la plantilla. Si no sale, o si dos plantillas darían el mismo código, se usa el número de la plantilla. Las respuestas de la tienda se guardan por modelo, así que el código tiene que ser el mismo leyendo de Odoo que del CSV.
  - **Corrección de `motodemo03`:** `datos_ficticios/llegadas/corregir_fechas.py` reescribe con la clave de carga la fecha de validación de los 26 albaranes en UTC; Odoo la pasa a los movimientos y a sus líneas (comprobado con una consulta a la base). Tiene modo prueba, solo admite `motodemo03` y repetido no cambia nada. Aplicado el 24 de noviembre: 26 albaranes, 2 horas los de antes del 25 de octubre y 1 hora los de después. La carga escribe ya en UTC.
  - **La PDA puede leer de Odoo** con `PDA_FUENTE=odoo`: guarda lo leído un minuto, lee bajo un cerrojo y, si Odoo deja de responder, sigue con lo último que leyó y lo avisa en la pantalla; si no tiene nada, enseña una pantalla propia (503) en vez de fallar. Los mínimos, el calendario y la puesta en marcha siguen en su CSV: son configuración de la herramienta.
  - **El reloj real de la PDA usa la hora de Madrid**, aunque el ordenador esté en otra zona.
  - **`--fuente odoo`** en la evaluación, como en la demo 02.
- **Resultado:** desde Odoo y desde los CSV coinciden los proveedores, la ubicación, los 43 artículos (con familia y código de modelo), el stock, los 156 movimientos campo a campo en hora de la tienda y todas las llegadas del disparador. La evaluación de los 14 casos leyendo de Odoo da «todo lo esperado» (30 de 30 variantes, contador 6 de 6, 15 de 15 líneas) y la PDA enseña lo mismo con las dos fuentes. En la pantalla de Odoo, la entrada del lunes sale a las 8:30. 42 tests nuevos; 851 en total, 38 de ellos contra Odoo.
- **Tras la revisión de código** (ningún fallo crítico; dos altos, corregidos con sus tests):
  - Dos plantillas con el mismo código de modelo se habrían mezclado (avisos, respuestas y stock de antes cruzados). Ahora se quedan con su número de plantilla.
  - Si Odoo dejaba de responder, la PDA daba error en todas las pantallas; además, leía Odoo a la vez desde varias pantallas. Ahora: cerrojo, lo último leído con aviso y espera de 10 s antes de reintentar sin datos.
  - Además: familia con la ruta completa de la categoría; reloj real en la hora de Madrid; el script de corrección dice qué base toca; un `PDA_FUENTE` desconocido se dice al arrancar; un solo lector de Odoo para toda la app.
- **Límites:**
  - **La hora repetida del cambio de octubre** (de 2:00 a 3:00) sale igual dos veces en hora local; el orden se fija antes, con la hora UTC. Una hora inexistente de marzo se toma como de invierno.
  - **El código de modelo depende de cómo se nombran las referencias** (modelo-talla-color). Si un modelo cambia de formato, pasa a su número de plantilla y no casa con las respuestas guardadas.
  - **La demo 02 sigue sin convertir horas** (D-031): sus datos se cargaron igual que los de la primera carga de esta demo.
  - **Un minuto de retraso** como mucho entre que se valida una entrada en Odoo y que sale en la PDA.

## D-042 · Demo 03: resumen del día sin IA y portfolio (Fase 5) · 2026-11-24
- **Contexto:** la Fase 5 dejaba como opción un resumen del día con IA («Han llegado 3 modelos nuevos de chaqueta y reposición de 2 cascos»), más la ficha, las capturas desde el móvil, el guion del vídeo, la propuesta y los logros. Plan aprobado por Pau el 24 de noviembre, con las opciones recomendadas.
- **Opciones para el resumen:** A) plantilla, sin IA; B) IA (Claude Haiku) que redacta la frase con las cifras del código, a unos 0,0003 $ por resumen.
- **Elección: A, sin IA.** Todos los datos de la frase (cuántos modelos, de qué familia y de qué tipo) ya los tienen las reglas, así que una plantilla la escribe siempre bien, gratis y sin poder inventar. La IA no aportaría nada y añadiría un riesgo. Es lo mismo que el resumen de la demo 02 (D-030) y lo que pide la regla 2. **La demo 03 no usa IA:** saber cuándo no hace falta también es parte del trabajo.
- **El resumen** (`resumen.py`): lo llegado hoy hasta la hora, por tipo (nuevo, tallas o colores nuevos, reposición) y familia, y cuántos modelos quedan por revisar. Sale arriba en la pantalla de inicio de la PDA. 7 tests con el escenario.
- **Portfolio:** ficha de la demo (`demos/demo_03_aviso_llegadas/README.md`), propuesta de una página (`docs/propuesta_mejora_demo03.md`), con la alerta de usuario de SAP Business One como primer nivel (D-033), guion del vídeo (`docs/guion_video_demo03.md`) y la demo 03 en el README del repositorio. También el icono de la PDA, que daba 404.
- **Capturas:** cuatro desde el móvil de Pau (un iPhone, más creíbles que las simuladas de la demo 02, que no bajaban de 500 px) y una de Odoo desde el ordenador, en `docs/capturas/demo03_*`. Revisadas: no sale nada personal (la IP es la interna de casa). Destaparon un fallo que el navegador del ordenador no enseñaba: Safari pintaba de azul los botones − y +; corregido en el CSS.
- **Horas al mes de la propuesta:** [MÉTRICA?]; se medirían en dos semanas apuntando cada bajada suelta.

## D-043 · Repositorio: correo *noreply* de GitHub en todo el historial · 2026-12-20
- **Contexto:** antes de publicar el repositorio en GitHub, los 42 commits llevaban el correo personal de Pau como autor y committer. Al publicarlo, ese correo quedaría visible para cualquiera. El repositorio no tenía remoto, así que reescribir el historial no afectaba a nadie más.
- **Opciones:** A) `git filter-repo` con un mailmap sobre el propio repositorio (necesita `--force`); B) lo mismo sobre un clon nuevo y sustituir la carpeta; C) `git filter-branch` (obsoleto y lento; la propia documentación de Git lo desaconseja); D) no reescribir y cambiar el correo solo para los commits nuevos (el antiguo seguiría en los 42 publicados).
- **Elección: A.** Con una copia de seguridad comprobada (bundle y carpeta), sin remoto y sin cambios sin commit, `--force` no añade riesgo, y el clon nuevo (B) no traería `.env`, `.venv` ni el worktree con la presentación. Comprobado después: mismo número de commits y mismo árbol por rama, ningún correo antiguo y `git fsck` limpio.
- **Worktree:** se dejó como estaba (opción menos destructiva). Su rama, ya fusionada, se reescribió con las demás y sigue limpia porque el contenido es idéntico.
- **Herramienta:** `git-filter-repo` se instaló en el `.venv` del proyecto, no en el Python global ni en `requirements.txt`: es de un solo uso y la demo no la necesita.
- **Para los commits nuevos:** `user.email` del repositorio apunta al noreply.


## D-044 · Repositorio: CLAUDE.md aligerado antes de publicar · 2026-12-21
- **Contexto:** CLAUDE.md había crecido hasta unos 40.000 caracteres con el diseño y el historial de las tres demos. Se carga en cada sesión y se iba a publicar; Pau pidió dejarlo por debajo de 12.000 sin perder nada.
- **Opciones:** A) resumir las secciones de las demos; B) moverlas tal cual a un archivo por demo y dejar en CLAUDE.md solo lo que vale para todas; C) un solo archivo de historial para todo.
- **Elección: B.** Nada se resume ni se pierde, y cada demo tiene su diseño, sus casos, sus fases y su estado juntos en `demos/<demo>/ESTADO.md`. Lo que no es de una sola demo va a `docs/ESTADO_GENERAL.md`. Un script comprobó línea a línea, contra la versión anterior, que no falta ninguna (183 líneas, 0 perdidas). CLAUDE.md queda en 11.860 caracteres, con un «Estado» corto que dice dónde mirar.
- **Para adelante:** el estado de cada demo se actualiza en su `ESTADO.md`, no en CLAUDE.md (apuntado en «Seguimiento»).

## D-045 · Repositorio: privacidad y licencia antes de publicar · 2026-12-21
- **Contexto:** revisión de solo lectura de los archivos publicables y de todo el historial: empresa, compañeros, correo, rutas, teléfonos, claves y metadatos de imágenes y PDF. Solo salieron dos rastros menores: una palabra corriente que coincide con el nombre de la empresa y una ruta con el usuario de Windows en la bitácora.
- **Opciones:** A) arreglar los archivos actuales; B) además, reescribir el historial con `git filter-repo --replace-text` para que no quede en commits antiguos; C) no tocar nada.
- **Elección: A, por ahora** (aprobado por Pau). El riesgo es bajo: esa palabra suelta es corriente y la ruta solo enseña el usuario de Windows. B sigue abierta y es barata mientras no haya remoto, pero cambia otra vez todos los hashes. **Actualización:** B se hizo el mismo día (D-046).
- **Licencia:** sin archivo LICENSE; una sección en el README: el código se publica para consulta, todos los derechos reservados. Sin licencia, nadie puede reutilizar el código, que es lo que se quiere para un portfolio.
- **Rama `claude/demos-rol-presentation-7e6553`:** fusionada y sin nada que no esté en main; su worktree solo tiene archivos ignorados. Se deja como está hasta que Pau decida. Subiendo solo `main`, no se publica. **Actualización:** quitados el 21 dic, ya publicado el repositorio (rama con `git branch -d`, que solo borra lo fusionado).

## D-046 · Repositorio: historial sin los dos rastros de la revisión de privacidad · 2026-12-21
- **Contexto:** tras D-045, la palabra que coincide con el nombre de la empresa seguía en 31 versiones antiguas de CLAUDE.md y del `ESTADO.md` de la demo 02, la ruta con el usuario de Windows en 4 versiones de la bitácora, y la palabra en el mensaje de un commit. Pau pidió quitarlos antes del primer push.
- **Opciones:** A) `git filter-repo --replace-text` y `--replace-message` con pares literales; B) con expresiones regulares; C) dejarlo como en D-045.
- **Elección: A.** Con pares literales se controla el texto exacto que queda, y se eligieron para que coincidiera con el de los archivos actuales: así el árbol final de `main` no cambia (comprobado: `7542a77…` antes y después) y nada de hoy se toca. Sin remoto, reescribir no afecta a nadie; copia previa en un bundle verificado.
- **Resultado:** cero coincidencias en los 48 commits y en los mensajes; `git fsck` sin errores. El commit que había arreglado los archivos actuales quedó vacío y `filter-repo` lo quitó.
- **Worktree:** su rama se reescribió (solo cambia la línea de CLAUDE.md) y su carpeta se alineó con `git reset --hard`, sin cambios propios que perder; los archivos ignorados no se tocaron.

## D-047 · Repositorio: publicación en GitHub · 2026-12-21
- **Contexto:** con el repositorio revisado (D-044 a D-046), tocaba publicarlo. `gh` (GitHub CLI) no está instalado; Git trae Git Credential Manager.
- **Opciones:** A) Pau crea el repositorio vacío en la web y Claude añade el remoto y sube; B) Claude lo crea en el navegador de la app; C) instalar `gh` y crearlo desde la terminal.
- **Elección: A**, elegida por Pau: no instala nada y la cuenta la maneja solo Pau. Público, porque es un portfolio, con el nombre de la carpeta, en la cuenta del *noreply* (`pauumartiiin-bot`), para que los commits se enlacen con ella.
- **Qué se sube:** solo `main` (`git push -u origin main`). La rama del worktree, ya fusionada, se queda en local.

## D-048 · Claves de Odoo por un año: tope del grupo a 365 días · 2026-12-21
- **Contexto:** las claves del 22 de noviembre (D-036) caducaban el 22 de diciembre a las 00:00 UTC, la 1:00 en España. Con «1 mes» habría que renovar seis claves cada mes.
- **Opciones:** A) otra vez «1 mes»; B) subir el tope a 365 días y elegir «1 año».
- **Elección: B** (decisión de Pau; cambia lo elegido en D-036). Odoo solo escucha en `127.0.0.1` y los datos son ficticios, así que una clave larga añade poco riesgo. En una empresa real convienen claves cortas.
- **Cómo:** como administrador y con el modo desarrollador, Ajustes → Usuarios y compañías → Grupos → «Role / User» → pestaña Ajustes, casilla de días de las claves API. Odoo aplica el tope más alto de los grupos del usuario; el de 90 está en «Is regular user» y no se ha tocado.
- **El tope se mira solo al crear la clave:** la caducidad queda guardada en ella. Por eso se recomienda devolverlo a 0 después; las claves creadas conservan su año.
- **Límite:** al restaurar una base desde la copia limpia se pierden el tope y las claves nuevas.
- **Para más adelante:** el código público de Odoo 20 ya tiene claves de solo lectura, que la versión instalada no trae. Encajarían con la regla 3 y con el límite de D-009; se probarán si se actualiza la imagen.

## D-049 · Repositorio: vídeos de 30 segundos hechos con HTML · 2026-12-22
- **Contexto:** faltaban los vídeos de las tres demos. Los guiones eran para grabar la pantalla con voz, de 2 minutos o más.
- **Opciones para hacerlos:** A) grabar la pantalla con Clipchamp; B) generarlos con HyperFrames, a partir de HTML y capturas reales.
- **Elección: B** para los cortos. Los tres salen con el mismo aspecto, se corrigen cambiando texto y se vuelven a generar en menos de un minuto. A sigue abierta para los largos con la voz de Pau.
- **Cómo se ven en GitHub:** el MP4 del repositorio no se reproduce en la página. Opciones: enlazar a un servicio externo, subirlo desde el editor web de GitHub o usar una imagen animada. Se eligió un **WebP animado** en cada ficha (960×540, 1–1,4 MB, sin sonido), que no depende de nadie más, con enlace para descargar el MP4 con sonido.
- **Qué no se sube:** los proyectos editables (`docs/videos/*_proyecto/`, en `.gitignore`). Llevan efectos de sonido sueltos de Pixabay; su licencia permite usarlos dentro de un vídeo, y no está claro que permita redistribuirlos como archivos.
- **Honestidad:** cada cifra lleva «de prueba» y sale de la ficha de su demo.

## D-050 · Proyectos personales: repositorio nuevo en vez de reescribir el historial · 2026-12-25
- **Contexto:** la documentación de un repositorio público personal tenía datos reales, también en versiones antiguas.
- **Opciones:** A) limpiar solo la versión actual; B) reescribir el historial y forzar la subida; C) pasar el repositorio a privado y crear uno público nuevo con la versión limpia.
- **Elección: C.** Con A, los datos siguen en el historial. Con B, siguen en las copias que GitHub guarda de cada *pull request*, que solo puede quitar su soporte. C los retira del todo y conserva el historial en privado.
- **Coste:** el repositorio público pierde sus unos 200 commits a la vista (el README lo explica) y la app dejó de abrirse unos minutos. La dirección no cambió.
- **Regla que queda:** en documentos, pruebas y commits, datos inventados. En los resultados de una evaluación los importes se **omiten**, no se inventan, para no publicar un resultado falso.

## D-051 · Widget del iPhone: leer la hoja con un conector, no con la clave de la app · 2026-12-25
- **Contexto:** el widget necesita los hitos y las tareas de una hoja de cálculo privada.
- **Opciones:** A) llamar al servidor de la app «Ruta» con su clave; B) copiar los datos en el widget; C) leer la hoja con el conector de Google Drive de Claude.
- **Elección: C.** Con A, la clave quedaría escrita dentro del widget. Con B, los datos se quedan viejos. C no guarda ninguna clave, solo lee y se renueva cada dos horas, más o menos.
- **Límite:** depende de los títulos y del formato de fecha de la hoja; si cambian, el widget deja de cargar en vez de enseñar un dato equivocado.

## D-052 · PDA: el módulo «Recuento» · 2026-12-27
- **Contexto:** la demo 02 ya tenía recuento desde el móvil en Streamlit. Faltaba llevarlo a la PDA, previsto para enero; Pau decidió adelantarlo.
- **Elección:**
  - **Sin reglas nuevas:** la hoja ciega sale de `hoja_de_recuento` y el veredicto de `conciliar_hoja`, las funciones de la demo 02. La PDA solo decide qué falta por contar y cuándo se cierra.
  - **Ciego hasta terminar:** ninguna pantalla enseña la cifra del ERP con el recuento abierto. El resultado y el CSV solo existen después.
  - **Vacío no es 0:** una zona sin escribir no tiene fila en la base. Si el artículo tiene otra zona contada, la vacía vale 0 y se avisa, como en la demo 02.
  - **Terminado, no se cambia**, salvo lo dudoso y lo que quedó sin contar. Sin esa excepción, la propuesta «Repetir el recuento» no se podría cumplir.
  - **Dos personas a la vez:** cada pantalla recuerda las cifras que vio al abrirse. Si al guardar son otras, se rechaza y se enseñan las nuevas.
  - **La hoja se identifica por nombre y exportación:** la de «Cascos» del mes siguiente empieza de cero.
- **Descartado por ahora:** validar la acción y la causa en la PDA (sigue en la oficina), cargar el recuento en la pantalla de la demo 02 (hecho después, D-053) y leer los negativos de Odoo, que están en otra base.
- **Resultado:** las tres hojas dan en la PDA el mismo veredicto que en la demo 02, artículo a artículo. 24 tests nuevos. Recorrido en el navegador a 390 px de ancho; probado por Pau en su móvil el mismo día.
- **Límite:** sin usuarios, no queda registrado quién contó. Quien tenga acceso a la pantalla de oficina sigue pudiendo ver la cifra.

## D-053 · Demo 02: la oficina carga sola el recuento de la PDA · 2026-12-27
- **Contexto:** con D-052, lo contado en la PDA se podía descargar en CSV, pero había que teclearlo otra vez en la pantalla de oficina para validarlo.
- **Opciones:** A) subir el CSV a mano en la pantalla; B) leer la base local de la PDA.
- **Elección: B** (plan aprobado por Pau). Con A habría que descargar y subir un archivo por hoja. A cambio, la PDA y la oficina tienen que estar en el mismo ordenador; en un uso real compartirían una base de datos en un servidor.
- **Cómo:**
  - **Solo lectura:** SQLite se abre con `mode=ro`; la oficina ni crea ni cambia la base de la PDA.
  - **Solo recuentos terminados:** uno a medias no aparece, para que nadie valide algo sin acabar.
  - **Nunca pisa lo escrito:** se carga solo si la hoja está vacía, y una vez por sesión, para que «Vaciar» vacíe de verdad. Si lo de la PDA es distinto de lo que hay, avisa y la persona pulsa el botón.
  - **Una zona vacía en la PDA sigue vacía** y conserva su aviso.
- **Límite:** la oficina conoce los nombres de dos tablas de la PDA. Si cambian, los tests que van de una a otra fallan.
- **Resultado:** las tres hojas contadas en la PDA dan en la oficina el mismo veredicto y en el mismo orden. 10 tests nuevos, y recorrido en el navegador.
