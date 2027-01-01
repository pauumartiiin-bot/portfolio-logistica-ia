# Andén · prototipo de PDA

Web app que simula una PDA, con nombre y aspecto ficticios, pensada para una pantalla de móvil (360–480 px) y botones grandes. Reúne los módulos de las demos: **Llegadas** y **Bajadas** (demo 03) y **Recuento** (demo 02). Nunca escribe en el ERP. Decisiones: D-034, D-040 y D-052 en `docs/DECISIONES.md`.

Tecnología: FastAPI, plantillas HTML con Jinja2, HTMX (en `estaticos/`, sin CDN) y SQLite para lo único que guarda: las respuestas de la tienda, las bajadas marcadas, lo contado en cada hoja y la hora de la demo. Los avisos y los veredictos se recalculan con las reglas de `demos/demo_03_aviso_llegadas/` y `demos/demo_02_conciliacion_negativos/`.

**Recuento.** Se elige una hoja de negativos y se cuenta cada artículo por zona, sin ver la cifra del ERP. Al terminar sale el veredicto y la acción propuesta, y lo contado se puede descargar en CSV. Desde ese momento solo se puede volver a contar lo que salió dudoso o quedó sin contar. Validar la acción y la causa sigue siendo cosa de la oficina, en la pantalla de la demo 02, que carga sola el recuento terminado si está en el mismo ordenador y usa la misma `PDA_BASE_DATOS` (D-053).

## Arrancarla

Desde la raíz del repositorio, en PowerShell.

Solo en este equipo (`http://localhost:8000`):

```powershell
.venv\Scripts\python -m uvicorn app_pda.main:crear_app_desde_entorno --factory --port 8000
```

Para abrirla desde el móvil en la misma Wi-Fi (la red de Windows tiene que estar como **privada**; la primera vez Windows pregunta si deja pasar a Python):

```powershell
.venv\Scripts\python -m uvicorn app_pda.main:crear_app_desde_entorno --factory --host 0.0.0.0 --port 8000
```

Y en el móvil, `http://<IP del ordenador>:8000` (la IP sale con `ipconfig`, «Dirección IPv4» de la Wi-Fi). Se para con Ctrl+C.

Variables opcionales: `PDA_MODO_DEMO=0` quita el panel de demo y usa la hora real (la de Madrid); `PDA_FUENTE=odoo` lee los datos del ERP de `motodemo03` en solo lectura, con Odoo en marcha (D-041); `PDA_CARPETA_CSV` y `PDA_BASE_DATOS` cambian de dónde lee la configuración y dónde guarda. El recuento lee siempre los CSV de la demo 02, también con `PDA_FUENTE=odoo`: sus datos están en otra base (`motodemo02`).

En PowerShell, una variable se pone para esa ventana antes de arrancar: `$env:PDA_FUENTE = "odoo"`.

## Estructura

```
app_pda/
  main.py          crea la app, la seguridad mínima y monta un módulo por sección
  servicio.py      une las reglas, el registro y el reloj (las rutas no calculan nada)
  servicio_recuento.py  qué se cuenta, qué falta y cuándo se cierra un recuento
  registro.py      SQLite: respuestas, bajadas marcadas, conteos y ajustes
  fuente.py        datos del ERP: CSV u Odoo (un minuto en memoria; si Odoo no responde, lo último leído)
  reloj.py         hora real o simulada (demo)
  formato.py       fechas y textos en español
  plantillas.py    Jinja2 y lo común de todas las pantallas
  modulos/         llegadas.py, bajadas.py, recuento.py, demo.py
  plantillas/      HTML
  estaticos/       estilo.css, pda.js, htmx.min.js
  datos/           SQLite local, fuera de Git
```
