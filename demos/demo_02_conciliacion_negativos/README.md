# Demo 02 · Conciliación de stock negativo

> **En construcción.** Fases 0 a 4 terminadas: datos ficticios cargados en Odoo 20 Community, reglas de la conciliación, IA para hipótesis y causas, y lectura de Odoo en solo lectura con el mismo resultado que con CSV. Falta la pantalla. Todos los datos son ficticios.

## El problema

La oficina pasa una **hoja de negativos**: artículos con stock negativo en el ERP, agrupados por tipo de producto. Resolver cada hoja lleva hoy entre 1 y 2 horas, porque hay que reconstruir a mano qué ha pasado con cada artículo.

## Qué hará la herramienta

1. **Antes del recuento:** prepara el historial de cada artículo (salidas agrupadas por canal) y una conciliación previa con lo que está pendiente de registrar.
2. **Después del recuento:** compara lo contado por zona con el ERP y da un veredicto (explicado, parcialmente explicado, patrón conocido o sin explicar) con una acción propuesta.

La persona cuenta, confirma y decide. La herramienta **nunca escribe en el ERP**.

## Regla, IA y persona

Casi todo es **regla**: reunir movimientos, acumular, cruzar y dar el veredicto tiene regla fija y va en código. La **IA** queda para lo que no la tiene: proponer hipótesis en los «sin explicar», resumir cada artículo en una frase y clasificar la nota libre en una causa. Que la IA ocupe poco es deliberado.

## Estructura

| Archivo | Capa | Qué hace | Fase |
|---|---|---|---|
| `historial.py` | Lógica | Punto de partida e historial de cada artículo: entradas, salidas por canal, devoluciones y cuándo pasó a negativo | 2 |
| `conciliacion.py` | Lógica | Previsión antes de contar y veredicto después: documentos pendientes, variante cruzada, devoluciones, recuento dudoso | 2 |
| `cruces.py` | Lógica | Variantes cruzadas: solo se adjudican cuando no hay duda de a quién pertenecen las unidades | 2 |
| `recuento.py` | Lógica | Hoja de recuento ciega, por zona, y lo contado que no casa con nada | 2 |
| `registro.py` | Lógica | Recuentos validados: el punto de partida de la próxima revisión | 2 |
| `evaluacion.py`, `casos/esperados.json` | Evaluación | Las tres hojas del escenario contra el resultado esperado de cada línea | 2 |
| `resumen.py` | Lógica | Una frase por línea para la oficina, con plantilla y sin IA | 3 |
| `causas.py` | Diseño | Catálogo cerrado de causas raíz | 3 |
| `ia.py` | IA | Hipótesis para lo «sin explicar» y clasificación de la nota, con controles por código | 3 |
| `evaluacion_ia.py`, `casos_ia/`, `resultados/` | Evaluación | Casos de ajuste y reservados, con Haiku y con Groq | 3 |
| `app.py` | Diseño | Vista de oficina y recuento desde el móvil | 5 |

El modelo de datos (movimientos, hoja de negativos y recuento) está en `comun/modelo.py`, compartido con la demo 01. Los datos ficticios salen de `datos_ficticios/negativos/`.

## Cómo probarlo

Desde la raíz del repositorio:

```powershell
.venv\Scripts\python -m demos.demo_02_conciliacion_negativos.evaluacion
```

Saca una tabla con la previsión antes de contar, el veredicto después, las unidades sin explicar y las acciones propuestas de cada línea, y termina con «Resultado: todo lo esperado».

Con `--fuente odoo`, el stock y los movimientos se leen de Odoo 20 Community (base `motodemo02`, solo lectura) en lugar de los CSV, y el resultado es el mismo. Probado con Odoo 20 Community en local.
