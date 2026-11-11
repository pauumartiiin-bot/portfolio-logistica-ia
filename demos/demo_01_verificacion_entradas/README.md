# Demo 01 · Verificación de entradas contra el pedido

> **Estado:** reglas de la cadena, IA y lectura desde Odoo 20 Community (solo lectura) hechas y evaluadas con datos ficticios. Falta la interfaz.

## Caso real (anonimizado)

_Pendiente._

## Problema

_Pendiente._

## Qué hace la herramienta

_Pendiente._

## Regla, IA y persona

| Pieza | Qué hace |
|---|---|
| Regla (código) | _Pendiente_ |
| IA | _Pendiente_ |
| Persona | _Pendiente_ |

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

Los albaranes son ficticios y generados por nosotros, con capa de texto. Todavía no se ha probado con albaranes reales ni con PDF escaneados. Detalle en `docs/DECISIONES.md` (D-013 y D-014) y en `docs/PROMPTS.md`.

## Cómo ejecutarla

Desde la raíz del repositorio, con el entorno virtual instalado:

```powershell
# Solo reglas, sin IA ni coste, leyendo de los CSV o de Odoo
.venv\Scripts\python -m demos.demo_01_verificacion_entradas.evaluacion
.venv\Scripts\python -m demos.demo_01_verificacion_entradas.evaluacion --fuente odoo
# Con IA (necesita ANTHROPIC_API_KEY en .env; con --proveedor groq, GROQ_API_KEY)
.venv\Scripts\python -m demos.demo_01_verificacion_entradas.evaluacion_ia
.venv\Scripts\python -m demos.demo_01_verificacion_entradas.evaluacion_ia --reservados --repeticiones 3
```
