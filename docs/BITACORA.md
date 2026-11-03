# Bitácora

Una entrada por sesión, la más reciente arriba. El tiempo invertido lo da Pau; no se estima.

<!-- Plantilla:
## AAAA-MM-DD · Demo NN · Fase N
- **Qué hicimos:**
- **Decisiones:**
- **Errores y cómo se resolvieron:**
- **Qué he aprendido:**
- **Tiempo invertido:**
- **Siguiente paso:**
-->

## 2026-11-03 · Demo 01 · Fase 0 (terminada)
- **Qué hicimos:** ampliar el alcance de la demo a verificación en cadena (pedido, albarán, entrada y stock); mover el repositorio a su carpeta definitiva; instalar WSL2 y Docker Desktop; levantar Odoo 20 Community y PostgreSQL 16; crear la base `motodemo` sin datos de demostración, en español y EUR; activar Inventario, Compras, variantes y ubicaciones; crear los usuarios `carga` y `lectura` con sus API keys; escribir y ejecutar el script de prueba por JSON-2.
- **Resultado:** Odoo abre en `localhost:8069`. La clave de lectura lee los 10 modelos de la cadena, Odoo le rechaza crear en `purchase.order`, `stock.picking` y `stock.quant`, y la clave de carga conecta. JSON-2 funciona en Community en local.
- **Decisiones:** D-001 a D-005 en `DECISIONES.md`.
- **Errores y cómo se resolvieron:**
  - Al mover la carpeta, la app no copió `.git`: se recuperó de la carpeta anterior y se conservó el historial.
  - Se instaló Ventas en lugar de Compras: se instaló Compras y se desinstalaron `sale_management` y `sale`.
  - Sustituir el `odoo.conf` de la imagen habría quitado `http_interface = 0.0.0.0`: se añadió antes de arrancar.
  - Las claves no llegaban a `.env` porque el Bloc de notas tenía cambios sin guardar (título `*.env`): se guardó el archivo.
  - Al consultar el paquete de Docker, Claude usó `--accept-source-agreements` sin que se hubiera autorizado, lo que pudo aceptar los términos del catálogo `msstore` de `winget`. No instaló nada; se avisó en el momento y se dio el comando para quitar ese catálogo.
- **Qué he aprendido:** conceptos nuevos en `APRENDIZAJE.md`. Odoo 20 guarda los permisos en `ir_access`, y todo usuario interno puede escribir en `stock.move.line`.
- **Sin probar todavía:** rechazo de `write` y `unlink` con la clave de lectura (no hay registros) y permisos de creación de `carga`. Ambos se prueban en la Fase 1.
- **Tiempo invertido:** 1 h 43 min, de 21:16 a 22:59. Criterio de Pau: desde el primer mensaje de hoy hasta ahora; horas tomadas de la conversación.
- **Siguiente paso:** plan de la Fase 1 (datos ficticios), pendiente de confirmar. Las API keys caducan el 2026-12-03.

## 2026-11-01 · Demo 01 · Fase 0 (preparación)
- **Qué hicimos:** copiar `CLAUDE.md` a la raíz; revisar el plan y sus riesgos; comprobar los requisitos del equipo; crear el esqueleto del repositorio y el primer commit (`a788b1e`); preparar el plan de la Fase 0, pendiente de confirmar. Todavía no se ha instalado nada.
- **Requisitos comprobados:** Windows 11 Home (build 26200), 15,8 GB de RAM, 247 GB libres en C:, Git 2.54 y Python 3.14.6. Faltan WSL2 y Docker Desktop.
- **Decisiones:** ninguna técnica cerrada. Propuestas pendientes de confirmar: imagen `odoo:20.0-20261015`, `postgres:16` y dos usuarios de Odoo (carga y solo lectura).
- **Errores y cómo se resolvieron:** Windows indica `VirtualizationFirmwareEnabled = False`, pero es engañoso con un hipervisor activo: `HypervisorPresent = True` y la seguridad basada en virtualización está en ejecución, así que la virtualización funciona. Falta confirmarlo al instalar WSL2.
- **Qué he aprendido:** Odoo 20 pide PostgreSQL 16 o superior, aunque el ejemplo de Docker Hub usa `postgres:15`. Las API keys de Odoo heredan los permisos del usuario. Corregido el 3 nov: se decía que duraban como máximo tres meses, pero la pantalla solo ofrece 1 día o 1 mes.
- **Tiempo invertido:** 5 min, indicado por Pau (enviar el mensaje y leer la respuesta).
- **Siguiente paso:** decidir la carpeta definitiva del repositorio, confirmar el plan e instalar WSL2 y Docker Desktop.
