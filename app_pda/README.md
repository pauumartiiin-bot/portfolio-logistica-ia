# Web app de la PDA (prototipo)

Prototipo de PDA con nombre y aspecto ficticios, pensado para una pantalla de móvil (360–480 px) y botones grandes. Reúne los módulos de las demos: **Llegadas** (demo 03) y, en enero, **Recuento** (demo 02). Nunca escribe en el ERP.

Tecnología elegida (D-034): FastAPI, plantillas HTML con Jinja2 y HTMX, y SQLite para el estado propio. Se construye en la Fase 3 de la demo 03.

Estructura prevista:

```
app_pda/
  main.py          # crea la app y monta un módulo por sección
  modulos/         # llegadas.py (demo 03); recuento.py (demo 02, enero)
  plantillas/      # HTML: base, inicio y una carpeta por módulo
  estaticos/       # CSS propio y el archivo de HTMX, sin CDN
  datos/           # SQLite local, fuera de Git
```
