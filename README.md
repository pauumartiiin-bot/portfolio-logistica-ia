# Portfolio de logística con IA sobre Odoo

> **Estado:** en construcción. Demo 01, Fase 0 (entorno). Todavía no hay nada funcionando.

Serie de demos de logística con IA sobre un modelo de datos común, con Odoo Community como ERP de prácticas. Cada demo sigue el mismo esquema: caso real anonimizado → problema → herramienta que avisa o propone → persona que decide.

Todos los datos son ficticios.

## Principios

- **Regla e IA separadas.** Lo que se resuelve con una regla fija va en código determinista; la IA, solo donde no hay regla fija.
- **Persona en el bucle.** La herramienta avisa y propone; nunca da entrada, corrige stock ni escribe en el ERP.
- **No inventar.** Si la IA no está segura de un dato, devuelve `null` y lo marca como «dudoso».
- **Pensado para varios ERP.** Modelo de datos común y un adaptador por fuente.

## Demos

| Demo | Qué hace | Estado |
|---|---|---|
| [01 · Verificación de entradas](demos/01_verificacion_entradas/README.md) | Compara el albarán del proveedor con el pedido de compra antes de dar entrada | Por construir |

## Compatibilidad

<!-- Escribir «probado con Odoo X» solo cuando sea verdad. -->
_Pendiente: todavía no se ha probado con ningún ERP._

## Cómo ejecutarlo

_Pendiente: se completa al terminar la Fase 0._

## Estructura

```
odoo/             docker-compose de Odoo + PostgreSQL
comun/            modelo de datos común, adaptadores y proveedor de LLM
datos_ficticios/  generador de datos de prueba
demos/            una carpeta por demo
docs/             bitácora, decisiones, logros, aprendizaje y prompts
tests/            pruebas
```
