# Portfolio de logística con IA sobre Odoo

> **Estado:** demo 01 terminada como prototipo: entorno, datos ficticios, reglas, IA, lectura desde Odoo y pantalla.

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
| [01 · Verificación de entradas](demos/demo_01_verificacion_entradas/README.md) | Cruza por artículo, talla y color el pedido de compra, el albarán, la entrada y el stock, antes y después de contabilizar | Prototipo terminado: pantalla, reglas, IA y lectura desde Odoo, evaluados con datos ficticios |

## Compatibilidad

<!-- Escribir «probado con Odoo X» solo cuando sea verdad. -->
Entorno y generador de datos probados con **Odoo 20 Community** y PostgreSQL 16 en Docker: carga por API JSON-2, lectura y permisos de un usuario de lectura. Las reglas de la demo están **probadas con Odoo 20 Community** en solo lectura: dan el mismo resultado leyendo de Odoo que de las exportaciones CSV, que sirven para cualquier ERP. La IA usa Claude Haiku 5.5 por defecto, con Groq `gpt-oss-120b` como alternativa intercambiable.

## Cómo ejecutarlo

La pantalla de la demo solo necesita Python 3.12 o superior y los CSV del repositorio; sin claves ni coste usa los albaranes de ejemplo:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\streamlit run demos\demo_01_verificacion_entradas\app.py
```

Para el entorno de Odoo hace falta además Docker Desktop:

1. Copia `.env.example` como `.env` y rellénalo.
2. Levanta Odoo y crea la base de datos, el almacén y los usuarios siguiendo [odoo/README.md](odoo/README.md).
3. Lanza las pruebas desde PowerShell:

```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\python odoo\probar_conexion.py
```

4. Carga los datos en Odoo y compruébalos:

```powershell
.venv\Scripts\python -m datos_ficticios.cargar_odoo
.venv\Scripts\python -m datos_ficticios.verificar_carga
```

Los CSV ya están en [datos_ficticios/csv](datos_ficticios/csv), y se regeneran con `.venv\Scripts\python -m datos_ficticios.exportar_csv`.

## Estructura

```
odoo/             docker-compose de Odoo + PostgreSQL
comun/            modelo de datos común, adaptadores y proveedor de LLM
datos_ficticios/  generador de datos de prueba
demos/            una carpeta por demo
docs/             bitácora, decisiones, logros, aprendizaje y prompts
tests/            pruebas
```
