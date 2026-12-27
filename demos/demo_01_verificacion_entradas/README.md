# Demo 01 · Verificación de entradas contra el pedido

> **Estado:** terminada como prototipo. Reglas, IA, lectura desde Odoo 20 Community (solo lectura) y pantalla, evaluadas con datos ficticios.

**La demo en 30 segundos** ([descargar el vídeo en alta calidad y con sonido](https://github.com/pauumartiiin-bot/portfolio-logistica-ia/raw/main/docs/videos/demo_01_30s.mp4)):

![Vídeo de la demo 01: Verificación de entradas](../../docs/videos/demo_01_30s.webp)

[Versión vertical, 16 s](https://github.com/pauumartiiin-bot/portfolio-logistica-ia/raw/main/docs/videos/demo_01_vertical_16s.mp4) (descarga, con sonido).

![Caso 2: el pedido dice negro y el albarán azul](../../docs/capturas/caso_2.png)

## Caso real (anonimizado)

Dos entradas de tejanos de moto en un almacén de retail. El pedido de compra decía «negro» y llegó «azul».

- **Caso A:** el error estaba en el envío del proveedor. Se volvió a paletizar y se devolvió sin tocar el stock.
- **Caso B:** el error estaba en el documento: el pedido real era azul. El material era correcto, se dio entrada y se guardó.

La misma discrepancia puede venir del material o del papel. Una herramienta puede avisar de que no cuadra, pero solo una persona que pregunta sabe cuál de los dos está mal.

## Problema

- **El ERP no avisa de lo que hace falta:** solo compara lo registrado con lo pedido. Si quien da entrada deja la cantidad que viene copiada del pedido, el ERP da entrada a lo pedido aunque haya llegado otra cosa. Comprobado en Odoo 20 Community: una línea validada sin tocar no genera ningún aviso, y una recepción sin validar no distingue si alguien la ha contado.
- **El albarán no está en el ERP:** llega en PDF o por correo, cada proveedor en su formato, con sus propias referencias.
- **Los errores se ven tarde:** un color, una talla o un almacén equivocados se descubren en el recuento o cuando falta stock.

## Qué hace la herramienta

Una pantalla cruza, **por artículo, talla y color**, cuatro fuentes:
1. El pedido de compra.
2. El albarán del proveedor, que lee la IA.
3. La entrada registrada en Odoo.
4. El stock del almacén antes y después.

Cada comparación destapa un error distinto:

| Comparación | Pregunta | Error que destapa |
|---|---|---|
| Pedido ↔ albarán | ¿El proveedor manda lo que pedimos? | Material equivocado o documento mal hecho |
| Albarán ↔ entrada | ¿Lo registrado es lo que dice el papel? | Error al contar o al teclear |
| Pedido ↔ entrada | ¿Lo que entra es lo pedido? | Entrega parcial; es normal, y es solo informativa |
| Entrada ↔ stock | ¿El stock queda como debería? | Almacén equivocado, o stock ya descuadrado |

Hay **dos momentos de control**:
- **Antes de contabilizar**, con la entrada sin validar: muestra cómo quedará el stock.
- **Después de contabilizar**: compara el stock esperado con el real.

Cada aviso trae su gravedad, los orígenes posibles y una pregunta para el proveedor. La persona decide y su decisión queda registrada.

| Antes de contabilizar (caso 13: 100 en lugar de 10) | Después de contabilizar (caso 15: entrega parcial correcta) |
|---|---|
| ![Caso 13](../../docs/capturas/caso_13.png) | ![Caso 15](../../docs/capturas/caso_15.png) |

## Regla, IA y persona

| Pieza | Qué hace |
|---|---|
| Regla (código) | Empareja por referencia o EAN exactos; compara cantidad, talla y color; detecta líneas que faltan o sobran, albaranes o entradas sin pedido y almacenes equivocados; calcula el stock esperado por almacén; asigna la gravedad con una tabla validada por un encargado de almacén |
| IA (Claude Haiku 5.5) | Lee el albarán desordenado (texto o PDF) a JSON con esquema; empareja descripciones distintas con nivel de confianza; redacta la explicación y la pregunta para el proveedor |
| Reglas sobre la IA | Anulan y marcan como dudoso cualquier dato que no aparezca literalmente en el albarán; validan el dígito de control del EAN; solo aceptan emparejamientos del catálogo con confianza mínima; los orígenes posibles los escribe el código |
| Persona | Hace la entrada en el ERP; decide aceptar, corregir la entrada, apartar, devolver o consultar al proveedor, y anota la causa. **La herramienta nunca escribe en el ERP** |

## Resultados de la evaluación

| Métrica | Resultado |
|---|---|
| Discrepancias detectadas frente a esperadas (solo reglas) | 19 de 19 en 16 casos, con albaranes estructurados a mano; casos diseñados junto con las reglas |
| Discrepancias perdidas con IA (Claude Haiku 5.5) | 0 en 84 albaranes de texto y PDF, incluidos 24 de 4 casos reservados que no se usaron para ajustar |
| Datos inventados por la IA | 0 |
| Falsos avisos con IA | 0 en los casos y en los reservados (Groq: 3 en los reservados) |
| Precisión de la extracción por campo | 100 % en los casos; 95,3 % en los reservados (el color quedó dentro de la descripción en un caso) |
| Tiempo por albarán | ~3,6 s (extraer, emparejar y redactar) |
| Coste por albarán | ~0,0005 $ |
| Lectura desde Odoo | Mismo resultado que con CSV en los 16 casos (test de equivalencia con Odoo 20 Community) |

## Límites

- Los albaranes son ficticios y generados para la demo, con capa de texto. Todavía no se ha probado con albaranes reales ni con PDF escaneados.
- La comprobación de que una cantidad aparece en el albarán mira el documento entero, no línea a línea.
- Las cantidades se tratan en unidades; con compras por cajas habría que convertirlas.
- Los 16 casos demuestran cobertura, no precisión con datos reales.

Más detalle en `docs/DECISIONES.md` (D-010 a D-017) y `docs/PROMPTS.md`.

## Cómo ejecutarla

Desde la raíz del repositorio, con el entorno virtual instalado (`pip install -r requirements.txt`):

```powershell
# La pantalla; sin IA ni claves funciona con los CSV y los albaranes de ejemplo
.venv\Scripts\streamlit run demos\demo_01_verificacion_entradas\app.py
# Evaluación de las reglas, sin IA ni coste, leyendo de los CSV o de Odoo
.venv\Scripts\python -m demos.demo_01_verificacion_entradas.evaluacion
.venv\Scripts\python -m demos.demo_01_verificacion_entradas.evaluacion --fuente odoo
# Evaluación con IA (necesita ANTHROPIC_API_KEY en .env; con --proveedor groq, GROQ_API_KEY)
.venv\Scripts\python -m demos.demo_01_verificacion_entradas.evaluacion_ia
.venv\Scripts\python -m demos.demo_01_verificacion_entradas.evaluacion_ia --reservados --repeticiones 3
```

Para abrir directamente un caso de ejemplo: `http://localhost:8501/?caso=2`.
