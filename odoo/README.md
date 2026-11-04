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
7. **API keys.** Entrando con cada usuario: Mi perfil → Seguridad de la cuenta → Nueva clave API. Guardarlas en `.env` como `ODOO_API_KEY_LECTURA` y `ODOO_API_KEY_CARGA`. Caducan y se muestran una sola vez.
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
