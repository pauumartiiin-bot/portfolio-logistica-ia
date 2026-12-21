# Portfolio de logística con IA sobre Odoo

> **Estado:** demos 01, 02 y 03 terminadas como prototipo: entorno, datos ficticios, reglas, IA donde hace falta, lectura desde Odoo y pantalla. La demo 03 estrena **Andén**, una web app que simula una PDA.

Serie de demos de logística con IA sobre un modelo de datos común, con Odoo Community como ERP de prácticas. Cada demo sigue el mismo esquema: caso real anonimizado → problema → herramienta que avisa o propone → persona que decide.

Todos los datos son ficticios.

## Sobre mí

- Trabajo en el almacén de una empresa de retail: encargado de stock y segundo de entradas de material. Uso a diario un SGA integrado con SAP Business One (recepciones, inventario, revisión de stock y preparación de pedidos).
- Formación: Máster en Inteligencia Artificial de BIG school (título propio).
- Objetivo profesional: perfil técnico de ERP para logística, que construye herramientas, integraciones y automatizaciones, con SAP Business One de base y Odoo como puerta.

## Principios

- **Regla e IA separadas.** Lo que se resuelve con una regla fija va en código determinista; la IA, solo donde no hay regla fija.
- **Persona en el bucle.** La herramienta avisa y propone; nunca da entrada, corrige stock ni escribe en el ERP.
- **No inventar.** Si la IA no está segura de un dato, devuelve `null` y lo marca como «dudoso».
- **Pensado para varios ERP.** Modelo de datos común y un adaptador por fuente.

## Demos

| Demo | Qué hace | Estado |
|---|---|---|
| [01 · Verificación de entradas](demos/demo_01_verificacion_entradas/README.md) | Cruza por artículo, talla y color el pedido de compra, el albarán, la entrada y el stock, antes y después de contabilizar | Prototipo terminado: pantalla, reglas, IA y lectura desde Odoo, evaluados con datos ficticios |
| [02 · Conciliación de stock negativo](demos/demo_02_conciliacion_negativos/README.md) | Prepara el historial y una conciliación previa de cada artículo en negativo, recoge el recuento por zona desde el móvil y da un veredicto con una acción propuesta | Prototipo terminado: pantalla, reglas, IA bajo demanda y lectura desde Odoo, evaluados con datos ficticios |
| [03 · Aviso de llegadas para tienda](demos/demo_03_aviso_llegadas/README.md) | Avisa a la tienda, por modelo, del material nuevo y de las reposiciones; la tienda responde desde una PDA y lo que pide se suma a la lista de bajada del día | Prototipo terminado: reglas sin IA, lectura desde Odoo en la hora de la tienda y web app de PDA probada en un móvil real |

Cada ficha empieza con un vídeo de 30 segundos hecho con las pantallas reales y datos ficticios:

| 01 · Verificación de entradas | 02 · Conciliación de stock negativo | 03 · Aviso de llegadas para tienda |
|---|---|---|
| [![Ver el vídeo de la demo 01](docs/videos/demo_01_portada.jpg)](demos/demo_01_verificacion_entradas/README.md) | [![Ver el vídeo de la demo 02](docs/videos/demo_02_portada.jpg)](demos/demo_02_conciliacion_negativos/README.md) | [![Ver el vídeo de la demo 03](docs/videos/demo_03_portada.jpg)](demos/demo_03_aviso_llegadas/README.md) |

Propuestas de una página: [demo 01](docs/propuesta_mejora.md), [demo 02](docs/propuesta_mejora_demo02.md) y [demo 03](docs/propuesta_mejora_demo03.md). Guiones de vídeo: [demo 01](docs/guion_video.md), [demo 02](docs/guion_video_demo02.md) y [demo 03](docs/guion_video_demo03.md).

## Compatibilidad

<!-- Escribir «probado con Odoo X» solo cuando sea verdad. -->
Entorno y generador de datos probados con **Odoo 20 Community** y PostgreSQL 16 en Docker: carga por API JSON-2, lectura y permisos de un usuario de lectura. Las reglas de las tres demos están **probadas con Odoo 20 Community** en solo lectura: dan el mismo resultado leyendo de Odoo que de las exportaciones CSV, que sirven para cualquier ERP. La demo 03 pasa las horas de Odoo (UTC) a la hora de la tienda. La IA usa Claude Haiku 5.5 por defecto, con Groq `gpt-oss-120b` como alternativa intercambiable.

## Cómo ejecutarlo

Las pantallas de las demos solo necesitan Python 3.12 o superior y los CSV del repositorio; sin claves ni coste usan los datos de ejemplo:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\streamlit run demos\demo_01_verificacion_entradas\app.py
.venv\Scripts\streamlit run demos\demo_02_conciliacion_negativos\app.py
.venv\Scripts\python -m uvicorn app_pda.main:crear_app_desde_entorno --factory --port 8000
```

La última es la PDA de la demo 03, en `http://localhost:8000`; para abrirla desde el móvil, ver [app_pda/README.md](app_pda/README.md).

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

La demo 02 usa su propia base de datos (`motodemo02`) y su escenario, en [datos_ficticios/negativos](datos_ficticios/negativos):

```powershell
.venv\Scripts\python -m datos_ficticios.negativos.cargar_odoo
.venv\Scripts\python -m datos_ficticios.negativos.verificar_carga
```

La demo 03, igual, con `motodemo03` y [datos_ficticios/llegadas](datos_ficticios/llegadas):

```powershell
.venv\Scripts\python -m datos_ficticios.llegadas.cargar_odoo
.venv\Scripts\python -m datos_ficticios.llegadas.verificar_carga
```

## Estructura

```
odoo/             docker-compose de Odoo + PostgreSQL
comun/            modelo de datos común, adaptadores y proveedor de LLM
datos_ficticios/  generador de datos de prueba
demos/            una carpeta por demo
app_pda/          web app que simula una PDA (Andén): un módulo por demo
docs/             bitácora, decisiones, logros, aprendizaje y prompts
tests/            pruebas
```

## Licencia

El código se publica para consulta. Todos los derechos reservados.
