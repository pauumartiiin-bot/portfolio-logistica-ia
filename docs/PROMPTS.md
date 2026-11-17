# Prompts del LLM

Los prompts que funcionaron, con su versión y su resultado en la evaluación.

<!-- Plantilla:
## P-NNN · Tarea (extracción, emparejamiento, explicación) · vN · AAAA-MM-DD
- **Proveedor y modelo:**
- **Temperatura:**
- **Prompt:**
- **Resultado en la evaluación:**
- **Coste por ejecución y por evaluación completa:**
- **Qué cambió respecto a la versión anterior:**
-->

El texto vigente de cada prompt está en `demos/demo_01_verificacion_entradas/ia.py` (`PROMPT_EXTRACCION`, `PROMPT_EMPAREJAMIENTO`, `PROMPT_REDACCION`). Aquí queda su historia y sus resultados. Los resultados completos están en `demos/demo_01_verificacion_entradas/resultados/`.

Todas las salidas van forzadas a un esquema JSON y pasan después por reglas: los datos que no aparecen literalmente en el albarán se anulan y se marcan como dudosos; un EAN con el dígito de control mal se anula; un emparejamiento solo vale si la referencia existe y la confianza es de al menos 0,8; un texto con cifras que no están en los datos se descarta.

## P-001 · Extracción del albarán · v1 · 2026-11-10
- **Proveedor y modelo:** Groq, `openai/gpt-oss-120b`.
- **Temperatura:** 0.
- **Prompt:** copiar cada dato tal cual; null si no aparece; null y «dudoso» si es ilegible; nunca adivinar.
- **Resultado:** 15 casos × texto y PDF, una pasada (30 albaranes): 100 % de campos, 0 datos inventados, 0 discrepancias perdidas y 1 falso aviso. En el caso 9 marcó como dudoso un pedido que simplemente no aparece.
- **Coste:** 0,00045 $ por albarán; 0,014 $ la evaluación.

## P-002 · Extracción del albarán · v2 · 2026-11-10 (vigente)
- **Qué cambió:** se separan «no aparece» (null, sin marcar) y «ilegible o ambiguo» (null y dudoso).
- **Resultado con Groq** (temperatura 0):
  - 15 casos, 2 pasadas (60 albaranes): todo perfecto.
  - **4 reservados**, 3 pasadas (24 albaranes): 100 % de campos, 0 inventados, 0 perdidas y **3 falsos avisos**. El caso 103, que solo trae EAN, marca a veces como dudosa la referencia ausente.
  - 0,0008 $ por albarán, contando los tres pasos.
- **Resultado con Claude Haiku 5.5** (sin temperatura, porque el modelo no la admite):
  - 15 casos, 2 pasadas: todo perfecto.
  - **4 reservados**, 3 pasadas: 95,3 % de campos, 0 inventados, 0 perdidas y **0 falsos avisos**. En el caso 104 deja el color dentro de la descripción y el campo color vacío.
  - 0,00046 $ por albarán y 3,6 s.
- **Límite conocido:** la comprobación de que la cantidad aparece en el texto mira el albarán entero, no línea a línea.

## P-003 · Emparejamiento de líneas sin referencia conocida · v1 · 2026-11-10 (vigente)
- **Prompt:** elegir una variante solo del catálogo dado; null si hay duda; confianza sin inflar, porque una persona revisa cada propuesta.
- **Resultado:** el caso 8 («Chubasquero negro talla L») se emparejó con `IMP-L-NEG` en todas las pasadas, con los dos proveedores y una confianza de 0,9 a 0,95. Siempre sale como aviso «emparejado por IA».

## P-004 · Redacción de explicación y pregunta al proveedor · v1 a v4 · 2026-11-10
La calidad de la redacción se revisa a mano. La evaluación automática solo comprueba que haya texto y que no traiga cifras ajenas.
- **v1:** atribuyó un dato al documento equivocado. En el caso 13 dijo que el albarán indicaba 100 unidades, cuando las 100 eran de la entrada. También usaba códigos de color y añadía consecuencias inventadas («afecta a la facturación»).
- **v2:** cada dato lleva su fuente («según el albarán», «según la entrada registrada»), las referencias se traducen a descripción, talla y color, se prohíben las consecuencias y se descartan los textos con cifras ajenas. Fallos que quedaban: no nombraba todos los orígenes posibles, y los casos de stock eran confusos.
- **v3:** la frase de orígenes posibles la escribe el código, no la IA; la pregunta al proveedor solo se hace si el origen puede ser el material o un documento; los casos de stock llevan etiquetas propias.
- **v4 (vigente):** el aviso «emparejado por IA» se redacta con una plantilla fija, porque la IA afirmó que el pedido no incluía un artículo que sí incluía. Además, los datos vacíos no se pasan a la IA. Es un tercer ajuste, uno más de los dos previstos, hecho por ser un error de hecho.
- **v5 (vigente, 2026-11-11):** Pau revisó en la pantalla los casos 11 y 13. Las preguntas al proveedor no servían, porque le pedían confirmar un albarán que ya coincidía con el pedido, cuando el error era de nuestra entrada. Ahora solo se pregunta al proveedor en pedido ↔ albarán. En el resto, las reglas añaden un primer paso interno, como revisar el material físico y la entrada. Comprobado con Claude Haiku 5.5 en los casos 2, 11 y 13: la pregunta solo aparece en el caso 2. Ver D-018.

## Demo 02 · Conciliación de stock negativo

El texto vigente está en `demos/demo_02_conciliacion_negativos/ia.py` (`PROMPT_HIPOTESIS`, `PROMPT_NOTA`). Los resultados completos, en `demos/demo_02_conciliacion_negativos/resultados/`. Las salidas van forzadas a un esquema JSON y pasan por los controles descritos en D-030. Los casos de ajuste son 10 de hipótesis (5 del escenario y 5 mini-escenarios) y 20 notas; los reservados, 8 de hipótesis y 10 notas, que solo se pasaron una vez, con el prompt ya cerrado.

## P-005 · Hipótesis para lo que queda sin explicar · v1 a v3 · 2026-11-17
- **Proveedor y modelo:** Claude Haiku 5.5 (sin temperatura: el modelo no la admite). Tres pasadas por caso.
- **v1:** contexto del almacén, catálogo de causas y reglas de evidencias y confianza. **0 de 18** aciertos en los deducibles: el modelo citaba frases enteras de la ficha («Contado: 2 (almacén: 0…»), y los controles quitaron 86 hipótesis.
- **v2:** la ficha termina con la lista exacta de lo que se puede citar («Puedes citar: …»), y el prompt explica qué significa que lo contado supere al ERP: material que llegó sin registrar (de un proveedor, una franquicia o un cliente), o salidas que no ocurrieron. **12 de 18**, sin ninguna hipótesis quitada.
- **v3 (vigente):** lo que ya explican las reglas se presenta como pista («lo que queda puede tener la misma causa»), porque el modelo evitaba la devolución en los casos donde las reglas ya habían atribuido una unidad a una devolución. **13 de 18.**
- **Resultado con v3:**
  - **Ajuste:** 13 de 18 deducibles con la causa entre las 2 primeras; 12 de 12 indeducibles sin confianza alta; 0 citas inventadas.
  - **Reservados:** 12 de 15 deducibles y 9 de 9 indeducibles; 1 hipótesis quitada por citar algo inexistente.
  - Falla el caso 4 y el reservado R4 (devoluciones revendidas), y a veces el caso 5 (traspaso sin historial de traspasos).
- **Sesgo conocido:** sin pistas, Haiku propone casi siempre «venta sin salida» primero, con confianza media.
- **Frases borradas:** 9 de 90 en ajuste y 1 de 72 en reservados, casi todas porque el modelo sumaba por su cuenta las salidas («19 unidades») y esa suma no está en la ficha.
- **Coste:** 0,00033 $ por llamada y unos 3 s; 0,02 $ por evaluación de reservados con tres pasadas.

## P-006 · Clasificación de la nota libre · v1 · 2026-11-17 (vigente)
- **Proveedor y modelo:** Claude Haiku 5.5.
- **Prompt:** catálogo de causas; la causa que la nota dice o da a entender; `no_se_sabe` si no da para decidir una sola. Nunca adivinar.
- **Resultado:** ajuste, 48 de 48 con la causa correcta y 12 de 12 dudosas cuando tocaba; reservados, 24 de 24 y 6 de 6. Ninguna causa inventada en una nota dudosa.
- **Límite:** las notas son inventadas por Claude con una frase por causa; las reales de Pau serán más ambiguas.

## Comparación con Groq `openai/gpt-oss-120b` · 2026-11-17
- **Hipótesis:** ajuste, 8 de 18 deducibles y 6 de 12 indeducibles sin confianza alta; reservados, 7 de 15 y 6 de 9. Peor que Haiku y con confianza alta donde no hay base.
- **Notas:** 12 de 60 y 18 de 30 llamadas fallaron. La mayoría porque la API de Groq rechazó la respuesta por no cumplir el esquema (HTTP 400), y 3 por el límite de la capa gratuita (HTTP 429).
- **Tiempo y coste:** de 10 a 14 s y de 0,0005 a 0,0007 $ por llamada, frente a 3 s y 0,0003 $ con Haiku.
