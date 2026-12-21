# Odoo Community + PostgreSQL

Entorno de prácticas en local con datos ficticios. Odoo solo es accesible desde este equipo, en `http://localhost:8069`.

Los comandos se lanzan desde la raíz del repositorio, con Docker Desktop abierto y un `.env` relleno.

| Acción | Comando |
|---|---|
| Arrancar | `docker compose --env-file .env -f odoo/docker-compose.yml up -d` |
| Ver el estado | `docker compose --env-file .env -f odoo/docker-compose.yml ps` |
| Ver los registros de Odoo | `docker compose --env-file .env -f odoo/docker-compose.yml logs -f web` |
| Parar, sin perder datos | `docker compose --env-file .env -f odoo/docker-compose.yml stop` |
| Borrar contenedores, sin perder datos | `docker compose --env-file .env -f odoo/docker-compose.yml down` |

**Cuidado:** añadir `-v` a `down` borra también los volúmenes, es decir, la base de datos y los archivos de Odoo.

## Puesta en marcha

1. **Base de datos.** En `http://localhost:8069/web/database/manager`, con `ODOO_ADMIN_PASSWD` como contraseña maestra: nombre igual a `ODOO_DB`, idioma español, país España y sin datos de demostración.
2. **Módulos.** En Aplicaciones, activar Inventario y Compras.
3. **Ajustes.** En Inventario → Configuración → Ajustes, activar Variantes, Ubicaciones de almacenamiento y Múltiples almacenes.
4. **Segundo almacén.** Como administrador, en Inventario → Configuración → Almacenes, crear uno con nombre `MotoDemo Tienda` y código corto `TDA`. El usuario de carga no puede crearlo (D-008).
5. **Usuario de carga.** Rol User, Compra e Inventario como Administrador, Productos como Crear.
6. **Usuario de lectura.** Rol User y sin permisos de Compra, Inventario ni Productos. Con el modo desarrollador (`?debug=1`), en Ajustes → Usuarios y compañías → Grupos, añadirlo a «Mostrar funciones de contabilidad: solo lectura».
7. **API keys.** Entrando con cada usuario: Mi perfil → Seguridad de la cuenta → Nueva clave API. Guardarlas en `.env` como `ODOO_API_KEY_LECTURA` y `ODOO_API_KEY_CARGA`. Caducan y se muestran una sola vez. La pantalla ofrece «1 día» y «1 mes»; para que salga «1 año», ver D-048 en `docs/DECISIONES.md`.
8. **Prueba.** `.venv\Scripts\python odoo\probar_conexion.py` debe terminar con «Resultado: todo correcto».

El usuario de lectura no queda bloqueado del todo: todo usuario interno puede escribir en `stock.move.line`. Ver D-002 y D-009 en `docs/DECISIONES.md`.

## Copia limpia y restauración

La copia guarda la base sin datos ficticios, para repetir la carga desde cero. Está en `odoo/copias/`, fuera de Git. Restaurar **borra la base actual**. Desde la raíz del repositorio, en PowerShell, con el contenedor `db` en marcha:

```powershell
$c = "docker compose --env-file .env -f odoo/docker-compose.yml"
Invoke-Expression "$c exec -T db sh -c 'pg_dump -U `$POSTGRES_USER -Fc -f /tmp/motodemo-limpia.dump motodemo'"
Invoke-Expression "$c cp db:/tmp/motodemo-limpia.dump odoo/copias/motodemo-limpia.dump"
```

Esos comandos crean la copia y **sobrescriben la anterior**: lánzalos solo con la base sin datos ficticios. No uses `>` en PowerShell para guardarla: estropea los archivos binarios. Para restaurarla:

```powershell
$c = "docker compose --env-file .env -f odoo/docker-compose.yml"
Invoke-Expression "$c stop web"
Invoke-Expression "$c cp odoo/copias/motodemo-limpia.dump db:/tmp/motodemo-limpia.dump"
Invoke-Expression "$c exec -T db sh -c 'dropdb -U `$POSTGRES_USER motodemo && createdb -U `$POSTGRES_USER motodemo && pg_restore -U `$POSTGRES_USER -d motodemo --no-owner /tmp/motodemo-limpia.dump'"
Invoke-Expression "$c start web"
```

## Base de la demo 02 (`motodemo02`)

La demo 02 carga ocho meses de movimientos. En `motodemo` rompería el test de equivalencia de la demo 01, así que usa una base aparte en los mismos contenedores (D-026). Con dos bases, Odoo pregunta cuál abrir en `http://localhost:8069/web/database/selector`.

### Crearla desde la copia limpia

Desde la raíz del repositorio, en PowerShell, con los contenedores en marcha:

```powershell
$c = "docker compose --env-file .env -f odoo/docker-compose.yml"
Invoke-Expression "$c cp odoo/copias/motodemo-limpia.dump db:/tmp/motodemo-limpia.dump"
Invoke-Expression "$c exec -T db sh -c 'createdb -U `$POSTGRES_USER motodemo02 && pg_restore -U `$POSTGRES_USER -d motodemo02 --no-owner /tmp/motodemo-limpia.dump'"
Invoke-Expression "$c exec -T web sh -c 'cp -r /var/lib/odoo/filestore/motodemo /var/lib/odoo/filestore/motodemo02'"
```

La primera línea copia la copia limpia dentro del contenedor, la segunda crea la base y la restaura, y la tercera copia los archivos de Odoo para la base nueva. La copia trae los almacenes, los usuarios y sus claves del 4 de noviembre.

Para volver a dejarla limpia (**borra todo lo de `motodemo02`**, también los tipos de operación y las claves creados a mano):

```powershell
$c = "docker compose --env-file .env -f odoo/docker-compose.yml"
Invoke-Expression "$c stop web"
Invoke-Expression "$c exec -T db sh -c 'dropdb -U `$POSTGRES_USER motodemo02 && createdb -U `$POSTGRES_USER motodemo02 && pg_restore -U `$POSTGRES_USER -d motodemo02 --no-owner /tmp/motodemo-limpia.dump'"
Invoke-Expression "$c start web"
```

### Puesta en marcha

1. **Tipos de operación de canal.** Como administrador, en Inventario → Configuración → Tipos de operaciones → Nuevo, crear dos en el almacén central (`WH`), cambiando el tipo a **Entrega** (Odoo propone Recepción): «Ventas web» con prefijo de secuencia `WEB` y «Ventas tienda» con prefijo `TPV`. El usuario de carga no puede crearlos (D-026). La carga los reconoce por el prefijo, venga como `WEB` o como `WH/WEB/`.
2. **API keys.** Entrando en `motodemo02` con cada usuario: Mi perfil → Seguridad de la cuenta → Nueva clave API. Guardarlas en `.env` como `ODOO_API_KEY_LECTURA_NEGATIVOS` y `ODOO_API_KEY_CARGA_NEGATIVOS`, y poner `ODOO_DB_NEGATIVOS=motodemo02`.
3. **Carga.** `.venv\Scripts\python -m datos_ficticios.negativos.cargar_odoo`. Tarda alrededor de un minuto y no carga dos veces.
4. **Verificación.** `.venv\Scripts\python -m datos_ficticios.negativos.verificar_carga` debe terminar con «Resultado: todo correcto».

### La tarea diaria de planificación

Odoo ejecuta cada día «Procurement: run scheduler», que vuelve a reservar las líneas de las recepciones sin validar. En `motodemo` deshizo una línea que el generador de la demo 01 deja a 0 (D-027). En un entorno de prácticas sin reglas de reabastecimiento no aporta nada: se desactiva como administrador, con el modo desarrollador, en Ajustes → Técnico → Acciones planificadas. Está desactivada en las dos bases desde el 15 de noviembre; al restaurar una base desde la copia limpia vuelve a estar activa.

## Base de la demo 03 (`motodemo03`)

La demo 03 (aviso de llegadas para tienda) carga sus propias entradas. En `motodemo` o en `motodemo02` rompería los tests de equivalencia de las demos 01 y 02, así que usa otra base en los mismos contenedores (D-034). Se creó el 22 de noviembre desde la copia limpia, con los mismos comandos que `motodemo02` cambiando el nombre:

```powershell
$c = "docker compose --env-file .env -f odoo/docker-compose.yml"
Invoke-Expression "$c cp odoo/copias/motodemo-limpia.dump db:/tmp/motodemo-limpia.dump"
Invoke-Expression "$c exec -T db sh -c 'createdb -U `$POSTGRES_USER motodemo03 && pg_restore -U `$POSTGRES_USER -d motodemo03 --no-owner /tmp/motodemo-limpia.dump'"
Invoke-Expression "$c exec -T web sh -c 'cp -r /var/lib/odoo/filestore/motodemo /var/lib/odoo/filestore/motodemo03'"
```

### Puesta en marcha

1. **Tarea diaria de planificación.** Como administrador, con el modo desarrollador, desactivar «Procurement: run scheduler» en Ajustes → Técnico → Acciones planificadas (ver el apartado de abajo y D-027). Al crearla desde la copia limpia está activa.
2. **API keys.** Entrando en `motodemo03` con cada usuario: Mi perfil → Seguridad de la cuenta → Nueva clave API. Guardarlas en `.env` como `ODOO_API_KEY_LECTURA_LLEGADAS` y `ODOO_API_KEY_CARGA_LLEGADAS`, y poner `ODOO_DB_LLEGADAS=motodemo03`. Mientras tanto, la base trae las claves de la copia limpia, que caducan el 3 de diciembre.
3. **Carga.** `.venv\Scripts\python -m datos_ficticios.llegadas.cargar_odoo`. Crea las familias (categorías de producto), los artículos y los movimientos con su fecha; no hace falta crear nada a mano. Tarda unos 20 segundos y no carga dos veces.
4. **Verificación.** `.venv\Scripts\python -m datos_ficticios.llegadas.verificar_carga` debe terminar con «Resultado: todo correcto».

Cargada el 22 de noviembre (D-037). La carga escribe las horas en UTC, como las guarda Odoo (D-041). La primera carga las escribió sin convertir; se corrigieron el 24 de noviembre con `.venv\Scripts\python -m datos_ficticios.llegadas.corregir_fechas` (sin `--aplicar` solo enseña qué cambiaría; repetido no cambia nada).
