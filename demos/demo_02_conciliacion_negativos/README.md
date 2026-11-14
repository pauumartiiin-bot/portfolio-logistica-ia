# Demo 02 · Conciliación de stock negativo

> **En construcción.** Fase 0 (diseño) terminada; todavía no hay reglas, IA ni pantalla. Todos los datos serán ficticios.

## El problema

La oficina pasa una **hoja de negativos**: artículos con stock negativo en el ERP, agrupados por tipo de producto. Resolver cada hoja lleva hoy entre 1 y 2 horas, porque hay que reconstruir a mano qué ha pasado con cada artículo.

## Qué hará la herramienta

1. **Antes del recuento:** prepara el historial de cada artículo (salidas agrupadas por canal) y una conciliación previa con lo que está pendiente de registrar.
2. **Después del recuento:** compara lo contado por zona con el ERP y da un veredicto (explicado, parcialmente explicado, patrón conocido o sin explicar) con una acción propuesta.

La persona cuenta, confirma y decide. La herramienta **nunca escribe en el ERP**.

## Regla, IA y persona

Casi todo es **regla**: reunir movimientos, acumular, cruzar y dar el veredicto tiene regla fija y va en código. La **IA** queda para lo que no la tiene: proponer hipótesis en los «sin explicar», resumir cada artículo en una frase y clasificar la nota libre en una causa. Que la IA ocupe poco es deliberado.

## Estructura prevista

| Archivo | Capa | Fase |
|---|---|---|
| `logica.py` | Lógica: historial, punto de partida, conciliación y veredictos | 2 |
| `ia.py` | IA: hipótesis, resumen y causa, con reglas de control | 3 |
| `evaluacion.py`, `casos/`, `casos_reservados/` | Evaluación | 2 y 3 |
| `app.py` | Diseño: vista de oficina y recuento desde el móvil | 5 |

El modelo de datos (movimientos, hoja de negativos y recuento) está en `comun/modelo.py`, compartido con la demo 01.
