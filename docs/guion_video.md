# Guion del vídeo de la demo 01 (unos 2 minutos)

Para grabar con Clipchamp o la Barra de juegos de Windows (`Win + G`). Antes de grabar, arranca la pantalla y ábrela en el navegador:

```powershell
.venv\Scripts\streamlit run demos\demo_01_verificacion_entradas\app.py
```

| # | Tiempo | En pantalla | Qué decir (orientativo) |
|---|---|---|---|
| 1 | 0:00–0:20 | Título de la pantalla | «Soy encargado de stock. Un día el pedido decía tejanos negros y llegaron azules. A veces era el material y a veces el papel. El ERP no avisa: da entrada a lo que se le dice.» |
| 2 | 0:20–0:45 | Caso 2 (`?caso=2`) | «Antes de descargar, cruzo el pedido con el albarán. Color distinto, grave, y la herramienta no elige: plantea los dos orígenes posibles y propone la pregunta para el proveedor.» |
| 3 | 0:45–1:10 | Caso 13 | «Ya registrada la entrada, sin validar: alguien tecleó 100 en lugar de 10. La tabla enseña cómo quedaría el stock, de 20 a 120, antes de confirmarlo.» |
| 4 | 1:10–1:30 | Caso 15 | «Después de contabilizar, el control compara el stock esperado con el real. Una entrega parcial bien hecha no es un error.» |
| 5 | 1:30–1:50 | Registrar una decisión en el caso 2 | «La herramienta no toca el ERP. Decido yo, «consultar al proveedor», y queda registrado.» |
| 6 | 1:50–2:00 | README de la demo | «La IA lee albaranes en texto y PDF; en 84 de prueba no perdió ninguna discrepancia ni inventó datos. Funciona con Odoo 20 y con CSV de cualquier ERP.» |

Consejos:
- Graba solo la ventana del navegador, a 1080p.
- Usa el modo sin IA para que el vídeo no dependa de una clave.
- Si te equivocas, sigue; se recorta después en Clipchamp.
