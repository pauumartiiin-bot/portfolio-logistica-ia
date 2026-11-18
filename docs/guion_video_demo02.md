# Guion del vídeo de la demo 02 (unos 2 minutos y medio)

Para grabar con Clipchamp o la Barra de juegos de Windows (`Win + G`). Antes de grabar, arranca la pantalla y ábrela en el navegador:

```powershell
.venv\Scripts\streamlit run demos\demo_02_conciliacion_negativos\app.py
```

Para el recuento desde el móvil, en el navegador del ordenador: `F12` y el icono de dispositivo móvil (`Ctrl + Mayús + M`).

| # | Tiempo | En pantalla | Qué decir (orientativo) |
|---|---|---|---|
| 1 | 0:00–0:20 | Título de la pantalla | «Soy encargado de stock. La oficina me pasa hojas de artículos en negativo y cada una me lleva entre una y dos horas: contar, mirar pedidos y reconstruir qué ha pasado.» |
| 2 | 0:20–0:50 | Vista 1 · Oficina, hoja Cascos (`?hoja=Cascos`) | «Antes de contar, la herramienta ya trae la conciliación previa. Este −7 lo explica un pedido con 7 pendientes de entrar; este otro no tiene ningún documento, así que es el que hay que investigar.» Abrir el historial de CIN-M-NEG: «Salidas agrupadas por canal: web, tienda y traspasos.» |
| 3 | 0:50–1:05 | Botón «Descargar la hoja de recuento» | «La hoja de recuento es ciega: no dice lo que marca el ERP, para que no condicione a quien cuenta.» |
| 4 | 1:05–1:25 | Vista 2 · Recuento en modo móvil, hoja Chaquetas, «Cargar el recuento de ejemplo» | «En el almacén cuento por zona desde el móvil: almacén, tienda y devoluciones.» |
| 5 | 1:25–1:55 | Vista 3 · Resultado, hoja Pantalones (`?hoja=Pantalones&vista=resultado&recuento=ejemplo`) | «Veredicto por artículo. Aquí conté 200: más de lo que ha entrado nunca, así que no concilia y pide repetir el recuento. Aquí dos documentos explican lo mismo: la herramienta no elige, me pregunta cuál se ha confirmado.» |
| 6 | 1:55–2:15 | Validar CIN-M-NEG en la hoja Cascos | «Elijo la acción, anoto la causa y valido. La herramienta no toca el ERP: el cambio lo hago yo. Mi recuento queda como punto de partida de la próxima revisión.» |
| 7 | 2:15–2:30 | Ficha de la demo (README) | «Casi todo son reglas; la IA solo propone hipótesis para lo que queda sin explicar, y solo si se le pide. Probado con Odoo 20 Community en solo lectura y con CSV de cualquier ERP.» |

Consejos:
- Graba solo la ventana del navegador, a 1080p.
- No hace falta la IA para el vídeo: sin pulsar sus botones no hay coste ni clave. Si la enseñas, usa un artículo «sin explicar» de la hoja Chaquetas.
- Antes de grabar el paso 6, borra los recuentos validados de prueba (`registros\recuentos_validados.jsonl`, en la raíz del repositorio) para que el artículo no salga ya validado.
- Si te equivocas, sigue; se recorta después en Clipchamp.
