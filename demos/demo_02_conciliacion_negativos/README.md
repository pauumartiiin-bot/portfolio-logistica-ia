# Demo 02 · Conciliación de stock negativo

> **Estado:** terminada como prototipo. Reglas, IA acotada, lectura desde Odoo 20 Community (solo lectura) y pantalla, evaluadas con datos ficticios. Todos los datos son ficticios.

**La demo en 30 segundos** ([descargar el vídeo en alta calidad y con sonido](https://github.com/pauumartiiin-bot/portfolio-logistica-ia/raw/main/docs/videos/demo_02_30s.mp4)):

![Vídeo de la demo 02: Conciliación de stock negativo](../../docs/videos/demo_02_30s.webp)

[Versión vertical, 16 s](https://github.com/pauumartiiin-bot/portfolio-logistica-ia/raw/main/docs/videos/demo_02_vertical_16s.mp4) (descarga, con sonido).

![Vista de oficina: cada línea de la hoja con su previsión antes de contar](../../docs/capturas/demo02_oficina.png)

## Caso real (anonimizado)

La oficina pasa al almacén una **hoja de negativos**: de 5 a 10 artículos con stock negativo en el ERP, agrupados por tipo de producto (cascos, chaquetas…). Con cada hoja, el encargado de stock:

- cuenta el material en el almacén, en la tienda y en la zona de devoluciones, que en el ERP son zonas de **un solo almacén**;
- lo compara con lo que marca el ERP y con los pedidos;
- reconstruye a mano qué ha pasado con cada artículo.

Tarda **entre 1 y 2 horas por hoja**. No hay inventarios periódicos, así que tampoco hay un stock de partida fiable.

## Problema

- **El negativo dice cuánto falta, no por qué.** Casi siempre hay una salida registrada antes que su entrada: un pedido que llegó y no se registró, un traspaso de una franquicia, una devolución de cliente, o una talla vendida por otra.
- **La información está repartida:** salidas por canal (web, tienda, traspasos), pedidos con pendientes, traspasos en tránsito y lo que hay físicamente en cada zona.
- **Sin recuentos de referencia,** cada revisión empieza de cero.

## Qué hace la herramienta: dos momentos

**1 · Antes de contar (oficina).** Para cada línea de la hoja:
- **Historial desde un punto de partida:** un recuento validado; si no lo hay, 0 antes de la primera entrada; y si tampoco, «sin punto de partida fiable».
- **Entradas** línea a línea y **salidas agrupadas por canal**.
- **Conciliación previa.** Por ejemplo: «−7 en el ERP: lo explica PC-118 (7). Comprueba si llegó y falta darle entrada».
- **Hoja de recuento ciega:** no trae la cifra del ERP, para que no influya en quien cuenta. Pide también las otras tallas y colores del mismo modelo, que son las que destapan una talla cruzada.

**2 · Después de contar (almacén, desde el móvil).** Se teclea lo contado por zona y sale, por artículo:
- un **veredicto:** explicado, parcialmente explicado, patrón conocido, sin explicar, ya resuelto o recuento dudoso;
- las unidades que quedan sin explicar;
- una **acción propuesta.**

La persona elige la acción, anota la causa y **valida**. Su recuento queda como punto de partida de la próxima revisión.

| Recuento desde el móvil | Resultado tras el recuento |
|---|---|
| ![Recuento por zona, sin la cifra del ERP](../../docs/capturas/demo02_recuento_movil.png) | ![Veredicto por artículo con semáforo](../../docs/capturas/demo02_resultado_movil.png) |

![Resultado de la hoja de pantalones: recuento dudoso, sin explicar y explicados](../../docs/capturas/demo02_resultado.png)

## Regla, IA y persona

Que la IA ocupe poco es deliberado: lo que tiene regla fija va en código, que es gratis, da siempre lo mismo y no puede inventar.

| Pieza | Qué hace |
|---|---|
| **Regla (casi todo)** | Reúne los movimientos, fija el punto de partida y agrupa por canal. Busca combinaciones exactas de documentos pendientes y, si hay varias, las enseña todas sin elegir. Detecta tallas o colores cruzados solo cuando no hay duda de a quién pertenecen las unidades. Reconoce el material de la zona de devoluciones, da el veredicto, la gravedad y la acción propuesta, y escribe el resumen de cada línea con una plantilla |
| **IA (poco y bajo demanda)** | Solo cuando la persona pulsa un botón. Propone hipótesis para lo que queda «sin explicar» y clasifica la nota libre de la persona en un catálogo cerrado de 8 causas. Solo puede citar documentos y cifras de la ficha del artículo: lo que no está, se descarta. Nunca cambia el veredicto ni las unidades |
| **Persona** | Cuenta por zona, confirma la explicación (si hay varias, dice cuál), decide la acción, anota la causa y valida. Luego hace el cambio en el ERP: **la herramienta nunca escribe en Odoo** |

## Resultados de la evaluación

Tres hojas ficticias (cascos, chaquetas y pantalones) con 16 líneas, que cubren los 12 casos de diseño y uno más:

- **Reglas:** las 16 líneas dan exactamente el veredicto esperado, sin ningún documento ni variante inventados.
- **Artículos explicados:** 8 de 15 antes del recuento y 9 de 15 después. El resto es lo que de verdad hay que investigar, más un recuento dudoso que hay que repetir.
- **IA, con casos reservados que no se usaron para ajustar el prompt:**
  - la causa real, entre las 2 primeras hipótesis en 12 de 15 pasadas deducibles;
  - ninguna confianza alta en los 9 casos que no se pueden deducir;
  - 30 de 30 notas bien clasificadas;
  - ninguna cita inventada llegó a la pantalla.
- **Modelo:** Claude Haiku 5.5. Groq quedó claramente por debajo.
- **Odoo:** el resultado es el mismo leyendo de **Odoo 20 Community** (base `motodemo02`, solo lectura) que de los CSV. Se comprobaron 431 movimientos campo a campo y las tres hojas en los dos momentos.
- **Coste:** unos 0,0003 $ por consulta a la IA, y menos de 0,004 $ por hoja aunque se consulte todo. Sin pulsar los botones de IA, el coste es 0.
- **Tiempo por hoja:** [MÉTRICA?]. Se medirá con hojas reales frente a las 1–2 h de hoy.

## Límites

- **Los casos se diseñaron junto con las reglas:** la evaluación mide que hacen lo previsto, no su acierto con hojas reales. Los reservados de la IA son pocos y parecidos a los de ajuste.
- **Material de una franquicia sin traspaso registrado (caso 5):** no deja rastro en el ERP. Queda «sin explicar», con las unidades de la tienda a la vista.
- **Zona de devoluciones (caso 4):** se toma como devolución sin registrar, y por eso es un patrón que confirma la persona. Sigue abierto si la oficina conoce las devoluciones antes de registrarlas.
- **Odoo:** fechas en UTC, una sola compañía y artículos en su propia unidad de medida (D-031).
- **El registro de recuentos validados** es un archivo local; en un uso real iría a una base de datos compartida.
- **La pantalla no tiene usuarios ni permisos:** quien cuenta podría abrir la vista de oficina y ver la cifra del ERP. En el módulo «Recuento» de la [PDA](../../app_pda/README.md), la cifra no sale hasta terminar de contar; lo que se termina allí sale solo en esta pantalla, si las dos están en el mismo ordenador (D-053).

## Cómo ejecutarla

Desde la raíz del repositorio, con los CSV y sin claves:

```powershell
.venv\Scripts\streamlit run demos\demo_02_conciliacion_negativos\app.py
```

Se puede abrir directamente una hoja, una vista y el recuento de ejemplo: `http://localhost:8501/?hoja=Chaquetas&vista=resultado&recuento=ejemplo`. Los botones de IA necesitan `ANTHROPIC_API_KEY` en `.env`. Para leer de Odoo, elige «Odoo (solo lectura)» en la barra lateral; hacen falta Odoo en marcha y las variables `..._NEGATIVOS` de `.env`.

La evaluación de las reglas, que termina con «Resultado: todo lo esperado»:

```powershell
.venv\Scripts\python -m demos.demo_02_conciliacion_negativos.evaluacion
.venv\Scripts\python -m demos.demo_02_conciliacion_negativos.evaluacion --fuente odoo
```

## Estructura

| Archivo | Capa | Qué hace |
|---|---|---|
| `historial.py` | Lógica | Punto de partida e historial: entradas, salidas por canal, devoluciones y cuándo pasó a negativo |
| `conciliacion.py` | Lógica | Previsión antes de contar y veredicto después |
| `cruces.py` | Lógica | Tallas y colores cruzados, solo cuando no hay duda |
| `recuento.py` | Lógica | Hoja de recuento ciega, por zona |
| `recuento_pda.py` | Integración | Lee en solo lectura el recuento terminado en la PDA |
| `registro.py` | Lógica | Recuentos validados: el punto de partida de la próxima revisión |
| `resumen.py` | Lógica | Una frase por línea para la oficina, con plantilla y sin IA |
| `causas.py` | Diseño | Catálogo cerrado de causas raíz |
| `ia.py` | IA | Hipótesis y clasificación de la nota, con controles por código |
| `app.py` | Diseño | Pantalla: oficina, recuento desde el móvil y resultado con validación |
| `evaluacion.py`, `casos/` | Evaluación | Las tres hojas contra el resultado esperado de cada línea, desde CSV u Odoo |
| `evaluacion_ia.py`, `casos_ia/`, `resultados/` | Evaluación | Casos de ajuste y reservados de la IA, con Haiku y con Groq |

El modelo de datos (movimientos, hoja de negativos y recuento) está en `comun/modelo.py`, compartido con la demo 01; la lectura de Odoo, en `comun/adaptadores/odoo_adapter.py`. Los datos ficticios salen de `datos_ficticios/negativos/`. Las decisiones están en `docs/DECISIONES.md` (D-022 a D-032).
