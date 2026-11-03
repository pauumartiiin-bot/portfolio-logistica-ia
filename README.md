# Portfolio de logística con IA sobre Odoo

> **Estado:** en construcción. Entorno listo (Fase 0 terminada); la demo 01 todavía no está construida.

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
| [01 · Verificación de entradas](demos/01_verificacion_entradas/README.md) | Cruza por artículo, talla y color el pedido de compra, el albarán, la entrada y el stock, antes y después de contabilizar | Por construir |

## Compatibilidad

<!-- Escribir «probado con Odoo X» solo cuando sea verdad. -->
Entorno probado con **Odoo 20 Community** y PostgreSQL 16 en Docker: conexión por API JSON-2 y permisos de un usuario de lectura. La demo todavía no existe, así que aún no se ha probado con ningún ERP.

## Cómo ejecutarlo

Por ahora solo se puede levantar el entorno y probar la conexión. Requisitos: Docker Desktop y Python 3.12 o superior.

1. Copia `.env.example` como `.env` y rellénalo.
2. Levanta Odoo y crea la base de datos y los usuarios siguiendo [odoo/README.md](odoo/README.md).
3. Instala las dependencias y lanza la prueba desde PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python odoo\probar_conexion.py
```

## Estructura

```
odoo/             docker-compose de Odoo + PostgreSQL
comun/            modelo de datos común, adaptadores y proveedor de LLM
datos_ficticios/  generador de datos de prueba
demos/            una carpeta por demo
docs/             bitácora, decisiones, logros, aprendizaje y prompts
tests/            pruebas
```
