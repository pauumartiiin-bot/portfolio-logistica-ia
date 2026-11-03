# Decisiones técnicas

Una entrada por decisión relevante, numeradas y sin borrar las antiguas: si una cambia, se añade otra que la sustituye.

<!-- Plantilla:
## D-NNN · Título · AAAA-MM-DD
- **Contexto:**
- **Opciones:**
- **Elección:**
- **Por qué:**
-->

## D-001 · Imágenes de Odoo y PostgreSQL · 2026-11-03
- **Contexto:** hay que fijar las versiones del entorno. El ejemplo de Docker Hub usa `postgres:15`, y la documentación de Odoo 20 pide PostgreSQL 16 o superior.
- **Opciones:** `odoo:20.0` (cambia con cada publicación) u `odoo:20.0-20261015` (fecha fija); `postgres:15`, `16`, `17` o `18`.
- **Elección:** `odoo:20.0-20261015` y `postgres:16`.
- **Por qué:** la fecha fija hace reproducible el entorno y evita cambios sin avisar. La 16 es la versión mínima soportada; la 15 queda por debajo. Actualizar será una decisión explícita.

## D-002 · Dos usuarios de Odoo y solo lectura · 2026-11-03
- **Contexto:** la herramienta no puede escribir en el ERP (regla 3), pero el generador de la Fase 1 sí necesita cargar datos. Una API key tiene los permisos de su usuario.
- **Opciones:** un solo usuario con la lectura garantizada solo por el código; dos usuarios con los grupos normales de Inventario y Compras, que permiten escribir; dos usuarios, con el de lectura en el grupo nativo «Mostrar funciones de contabilidad: solo lectura».
- **Elección:** dos usuarios. `carga`, con Compra e Inventario como Administrador y Productos como Crear. `lectura`, con el grupo de solo lectura.
- **Por qué:** así es Odoo quien lo impide, no solo nuestro código.
- **Límite conocido:** todo usuario interno puede crear, modificar y borrar en `stock.move.line` y editar su propia ficha, así que no es un bloqueo total. Por eso el adaptador solo usará métodos de lectura. Comprobado: rechazo de `create` en `purchase.order`, `stock.picking` y `stock.quant`. Sin comprobar aún: `write` y `unlink`.

## D-003 · Gestión de secretos del entorno · 2026-11-03
- **Contexto:** PostgreSQL y Odoo necesitan contraseñas, y la regla 6 las limita a `.env`.
- **Opciones:** escribirlas a mano; generarlas aleatorias sin mostrarlas.
- **Elección:** `.env` en la raíz con contraseñas aleatorias generadas sin mostrarse. El `docker-compose` las lee con `--env-file`, y la contraseña maestra entra en `odoo.conf` a través de `configs`.
- **Por qué:** no pasan por el chat ni por el repositorio. Las API keys las crea y las guarda la persona.

## D-004 · Datos, puerto y arranque de los contenedores · 2026-11-03
- **Contexto:** es un entorno de prácticas en un portátil con 15,8 GB de RAM.
- **Opciones:** carpetas del repositorio o volúmenes de Docker; puerto abierto a la red o solo local; arranque automático o manual.
- **Elección:** volúmenes con nombre, puerto solo en `127.0.0.1`, PostgreSQL sin puerto publicado, sin reinicio automático y WSL2 limitado a 6 GB.
- **Por qué:** los datos no se mezclan con el repositorio, Odoo no queda accesible desde la red, y no ocupa memoria cuando no se usa.

## D-005 · Ampliar la demo 01 a verificación en cadena · 2026-11-03
- **Contexto:** comparar solo albarán y pedido no detecta los errores al registrar la entrada, como no cambiar las cantidades copiadas del pedido.
- **Opciones:** mantener albarán contra pedido; cruzar pedido, albarán, entrada y stock.
- **Elección:** verificación en cadena por artículo, talla y color, con control antes y después de contabilizar. Decisión de Pau.
- **Por qué:** cada comparación destapa un error distinto y el control previo permite prevenir. Hitos revisados: fases 0–3 hacia el 19 de noviembre y fases 4–5 hasta el 26.
