# Demo 01 · Estado y diseño

> Movido desde `CLAUDE.md` el 21 dic de 2026, sin resumir, para aligerarlo. Aquí vive el diseño de la demo y su estado.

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
3. **Entrada** (lo que la persona ha contado y registra), en Odoo, hecha a mano por mí como se haría en el ERP.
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

## Estado actual
- Demo 01 · Fase 0: terminada el 3 nov (Odoo 20 Community en local, JSON-2 comprobado). Alcance ampliado el 3 nov a verificación en cadena (pedido, albarán, entrada y stock).
- Demo 01 · Fase 1: terminada el 4 nov (generador, CSV y verificación contra Odoo; recepción a mano hecha, así que `PC-DEMO-008` ya no coincide con los CSV).
- Demo 01 · Fase 2: terminada el 10 nov (reglas de la cadena con CSV; 16 casos sin discrepancias perdidas ni falsos avisos; gravedades validadas por Pau en `docs/DECISIONES.md`, D-010).
- Demo 01 · Fase 3: terminada el 10 nov (extracción, emparejamiento y redacción con IA y reglas de control; Claude Haiku 5.5 por defecto y Groq como alternativa, decisión D-014).
- Demo 01 · Fase 4: terminada el 11 nov (adaptador de Odoo de solo lectura; mismo resultado desde Odoo que desde CSV en los 16 casos; D-015 a D-017).
- Demo 01 · Fase 5: terminada el 11 nov (pantalla Streamlit, ficha de la demo, capturas, borrador de propuesta y guion del vídeo; D-018).
- Demo 01 · Pendiente: grabar el vídeo y decidir qué se publica en GitHub (`CLAUDE.md`). El correo de los commits ya está resuelto: el 21 dic se cambió en todo el historial por el *noreply* de GitHub (D-043).
- Demo 01 · Aviso resuelto el 15 nov (D-027): el planificador diario de Odoo rellenaba una línea que el generador deja a 0 y fallaban 2 tests de equivalencia. La línea se volvió a poner a 0 y Pau desactivó la tarea «Procurement: run scheduler» en las dos bases. Al restaurar una base desde la copia limpia, la tarea vuelve a estar activa.
