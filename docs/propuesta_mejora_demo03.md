# Propuesta de mejora · Aviso de llegadas para tienda

> Borrador de una página para una tienda y un almacén ficticios (MotoDemo S.L.). Todas las cifras son orientativas y no proceden de ninguna empresa real.

## Problema
La tienda no se entera a tiempo del material nuevo que llega al almacén. La lista diaria de bajada de la tienda **repone lo vendido**, así que un artículo nuevo, que no tiene ventas, **nunca aparece en ella**. La tienda se entera por los clientes y pide bajadas sueltas a media mañana o a primera hora de la tarde, cuando el almacén está más cargado.

## Quién lo sufre
- **Tienda:** no tiene en el lineal lo que el cliente ha visto en la web, y coloca sin haberlo previsto (bolsas, alarmas).
- **Almacén:** una o dos personas dejan lo que hacen para atender cada bajada suelta.
- **Cliente:** no encuentra en la tienda lo que ya está en el almacén. Venta perdida o aplazada: [MÉTRICA?].
- **Oficina:** avisaba a mano y dejó de hacerlo; nadie tiene hoy esa tarea.

## Horas al mes
[MÉTRICA?] bajadas sueltas a la semana × [MÉTRICA?] minutos × 1–2 personas = [MÉTRICA?] horas al mes. Se mide en dos semanas apuntando cada bajada suelta (hora, quién y cuánto dura).

## Solución de primer nivel: configurar lo que ya existe
**Una alerta de usuario en SAP Business One**, sin desarrollo: una consulta guardada sobre las entradas de mercancía del día (OPDN y PDN1) cruzada con el diario de almacén (OINM), que lista los artículos con su primera entrada o que estaban por debajo de un mínimo. Se lanza cada día y llega a un usuario de la tienda.
- **Lo que no cubre** (según la documentación pública): la alerta no guarda si se ha revisado, no agrupa por modelo con respuesta, no lleva contador y no reparte lo pedido en la lista del día. La tienda necesita un usuario de SAP. En Odoo, una regla de automatización haría lo mismo, con los mismos límites.

## Segundo nivel: la herramienta
Una PDA (web app en el móvil) que lee el ERP en solo lectura:
- **Avisa por modelo** de lo nuevo y de las reposiciones por debajo del mínimo de cada familia, con un número en rojo y un resumen del día.
- **La tienda responde** «lo pido» (con cantidades), «ya lo tengo» o «no lo quiero».
- **Lo pedido se suma a la lista del día de su familia,** la que ya existe, en vez de llegar suelto. Respeta el cierre de las 20:00, los sábados abiertos y los festivos.
- **Todo son reglas, sin IA ni coste por uso.** Nunca escribe en el ERP.

Prototipo funcionando con Odoo 20 Community, en solo lectura, y con exportaciones CSV de cualquier ERP. En una semana de prueba con 14 casos (los 12 de diseño y 2 más), avisó de las 30 variantes esperadas sin avisos falsos y las listas salieron como se esperaba.

## Qué necesita
- **Primer nivel:** permiso para crear una consulta y una alerta en SAP Business One, y un usuario de SAP en la tienda.
- **Segundo nivel:** acceso de solo lectura al ERP (consulta, Service Layer o exportación CSV de entradas, ventas y stock), un móvil o PDA en la tienda y otra en el almacén, los mínimos por familia y el calendario de apertura.
- **Un piloto de 2–4 semanas** con una familia (por ejemplo, chaquetas), midiendo:
  - las bajadas sueltas;
  - cuántos avisos llegan antes de que pregunte un cliente;
  - el tiempo desde la entrada hasta que el material está en la tienda.

## Riesgos
- **Stock unificado:** el ERP no sabe qué hay en la tienda; una variante con stock alto en el ERP puede faltar en la tienda y no avisar. La respuesta de la tienda lo completa solo para lo avisado.
- **Uso:** si la tienda no responde, el número en rojo crece y deja de mirarse. Hay que acordar quién lo revisa y cuándo (por ejemplo, al abrir).
- **Doble circuito:** si el algoritmo de las listas cambia o ya incluye lo nuevo, el aviso duplicaría. Hay que conocer su lógica antes del piloto.
- **Acceso:** el prototipo no tiene usuarios ni contraseñas; en un uso real hacen falta, igual que un servidor en la red de la empresa.
