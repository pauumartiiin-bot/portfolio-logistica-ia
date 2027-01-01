# Aprendizaje

## Vocabulario SAP Business One ↔ Odoo

Punto de partida copiado de `CLAUDE.md`. Cada equivalencia se marca como verificada cuando se comprueba contra la instalación real o la documentación oficial.

| Concepto | SAP Business One | Odoo | Verificada |
|---|---|---|---|
| Artículo | Artículo (OITM) | `product.template` / `product.product` (variantes de talla y color) | Lado Odoo comprobado con datos cargados |
| Proveedor | Interlocutor comercial (OCRD) | `res.partner` | Lado Odoo comprobado con datos cargados |
| Pedido de compra | Pedido (OPOR) | `purchase.order` / `purchase.order.line` | Sí: recepción a mano de Pau, 2026-11-04 |
| Entrada de mercancía | Entrada de mercancías (OPDN) | `stock.picking` de tipo recepción + `stock.move` | Sí: recepción a mano de Pau, 2026-11-04 |
| Factura de proveedor | Factura de proveedores (OPCH) | `account.move` (tipo `in_invoice`) | Pendiente: no se ha facturado |
| Almacén / ubicación | Almacén (OWHS) | `stock.warehouse` / `stock.location` | Lado Odoo comprobado con datos cargados |
| Stock por almacén | Datos de almacén del artículo (OITW) | `stock.quant` | Lado Odoo comprobado con datos cargados |
| Entrada sin confirmar | Documento en borrador (ODRF) | Recepción sin validar (`stock.picking` en estado «Listo») | Parcial: no mueve stock, pero no es un borrador exacto. Odoo rellena la cantidad con la demanda y no distingue si alguien la ha contado (comprobado el 11 nov) |

«Lado Odoo comprobado» significa que el dato se guarda y se lee ahí; falta que Pau confirme la equivalencia con su uso de SAP Business One.

## Conceptos

Cada concepto en 2–3 líneas, con su equivalencia en SAP Business One cuando la haya.

<!-- Plantilla:
### Concepto
Qué es y para qué sirve. Equivalencia en SAP Business One: …
-->

### WSL2
Núcleo Linux real que se ejecuta dentro de Windows. Docker Desktop se apoya en él en Windows Home. Su memoria se limita en `.wslconfig`, en la carpeta personal.

### Imagen y contenedor
Una imagen es una plantilla de solo lectura con un programa y lo que necesita (`odoo:20.0-20261015`); un contenedor es esa imagen en ejecución. Borrar el contenedor no borra la imagen.

### docker-compose
Archivo que describe varios contenedores y cómo se conectan, para arrancarlos con un solo comando. Aquí, Odoo y PostgreSQL.

### Volumen
Almacenamiento de Docker que sobrevive al contenedor. `down` conserva los datos; `down -v` los borra.

### Módulo de Odoo
Pieza instalable que añade funciones y tablas. Algunos instalan otros: desinstalar Ventas (`sale_management`) dejó `sale` instalado. Parecido a los complementos o funciones que se activan en SAP Business One.

### Permisos en Odoo 20 (`ir_access`)
Odoo 20 guarda los permisos por modelo en `ir_access`, con la operación en letras (`r`, `c`, `u`, `d`). Las filas sin grupo restringen con un filtro, no dan permisos. Equivalencia en SAP Business One: autorizaciones generales.

### API JSON-2
API de Odoo: `POST /json/2/<modelo>/<método>`, con todos los argumentos con nombre y una clave en `Authorization: bearer`. Equivalencia en SAP Business One: Service Layer.

### API key
Contraseña para programas, con los permisos de su usuario. Se muestra una sola vez y caduca; en esta instalación la pantalla ofrece 1 día o 1 mes.

### Modo desarrollador
Modo de Odoo que muestra opciones técnicas, como la pantalla de Grupos. Se activa añadiendo `?debug=1` a la dirección.

### Archivo .env
Archivo local con secretos y configuración, ignorado por Git. `.env.example` es la versión sin valores que sí se sube.

### Plantilla y variante
`product.template` es el modelo («Tejano»); `product.product` es cada combinación de talla y color, con su referencia y su EAN. Odoo crea las variantes a partir de los atributos. Equivalencia en SAP Business One: cada variante correspondería a un artículo con su propio código.

### Recepción y sus estados
`stock.picking` agrupa los movimientos (`stock.move`) de una entrada. Con estado `assigned` («Listo») no mueve stock; con `done` ya lo ha movido. Al confirmar un pedido, Odoo crea la recepción sola.

### Demanda y cantidad
`product_uom_qty` es lo que se espera recibir, y `quantity` lo registrado, que Odoo rellena con la demanda. Por eso una entrada puede validarse sin que nadie haya contado.

### Entrega parcial (backorder)
Si se recibe menos de lo pedido, Odoo pregunta y deja el resto en una recepción pendiente; el pedido queda abierto. En mi caso, recibir 3 de 5 creó una recepción de 2. Equivalencia en SAP Business One: entrada parcial con el pedido abierto.

### Ajuste de inventario
Crear `stock.quant` con `inventory_quantity` y aplicar `action_apply_inventory` fija el stock de una variante en una ubicación, y admite negativos. Equivalencia en SAP Business One: recuento de inventario contabilizado.

### Copia y restauración de la base
`pg_dump` guarda la base en un archivo y `pg_restore` la recupera. Sirve para repetir la carga desde cero. Las API keys están en la base, así que siguen valiendo tras restaurar si ya existían al copiar.

### `has_access`
Método de Odoo que responde si un usuario podría leer, modificar, crear o borrar un registro, sin hacerlo. Sirve para comprobar permisos sin riesgo.

### Emparejar líneas
Decidir qué línea del albarán corresponde a qué línea del pedido. Con referencia del proveedor o EAN exactos lo hace una regla; con descripciones distintas hará falta la IA. Si referencia y EAN apuntan a artículos distintos, no se elige ninguno.

### Cambio de variante frente a línea que sobra
Si falta una variante y sobra otra **del mismo modelo**, es un color o una talla distintos; si son de modelos distintos, son una línea que falta y otra que sobra. Para distinguirlo hace falta saber el modelo de cada variante.

### Stock por almacén y por ubicación
Un almacén tiene ubicaciones, como estantes. Odoo puede guardar lo recibido en un estante distinto de la ubicación de entrada, así que el stock se compara sumando todo el almacén. Equivalencia en SAP Business One: almacén frente a ubicaciones de almacén.

### Salida estructurada
Pedir al LLM que responda solo con un JSON que cumpla un esquema fijo, y validarlo después con pydantic. Así lo que devuelve la IA entra en las reglas como datos, no como texto libre.

### Temperatura
Cuánto varía la respuesta del modelo entre ejecuciones. A 0 es lo más repetible posible. Algunos modelos, como Claude Haiku 5.5, no dejan fijarla; por eso se evalúan con varias pasadas.

### Conjunto reservado
Casos que no se usan para ajustar los prompts y solo se pasan al final. Dan la medida honesta: con los casos de ajuste, el prompt acaba adaptado a ellos.

### Falso aviso frente a discrepancia perdida
Un falso aviso hace perder un minuto; una discrepancia perdida deja entrar material equivocado. Por eso la herramienta prefiere avisar de más, y la métrica principal es no perder ninguna.

### Tokens y coste
Los proveedores cobran por tokens, trozos de texto de entrada y de salida. Los modelos que razonan antes de responder cobran ese razonamiento como salida. Aquí, un albarán con tres llamadas cuesta menos de una milésima de dólar.

### Línea «recogida» (`picked`) en Odoo
Marca de cada línea de una recepción. Al validar se marcan todas, pero cambiar una cantidad en pantalla no la marca. Por eso Odoo no sabe si una recepción sin validar se ha contado o solo trae lo copiado del pedido.

### Historial de movimientos
Las líneas de movimiento hechas (`stock.move.line`) permiten reconstruir el stock en cualquier fecha: cada una suma en su destino y resta en su origen. Equivalencia en SAP Business One: informe de auditoría de stock.

### Test de equivalencia
Comprueba que dos fuentes (aquí, Odoo y los CSV) dan lo mismo a la lógica. Si pasa, las reglas probadas con CSV valen para Odoo sin repetir las pruebas.

### Semáforo «sin comprobar»
Verde solo si la variante se ha comparado y cuadra. Si una variante solo aparece en una fuente, no se ha comprobado nada y sale en gris: un verde ahí daría una falsa seguridad.

### Primer paso interno antes de preguntar al proveedor
Si el albarán coincide con el pedido y solo difiere la entrada, el error suele estar en casa: se revisa el material antes de escribir al proveedor. Solo se le pregunta cuando sus documentos no cuadran con lo pedido.

### Streamlit
Librería de Python para hacer pantallas web sencillas. Vuelve a ejecutar el script en cada clic, así que lo que cuesta dinero, como las llamadas a la IA, se guarda en la sesión para no repetirlo.

### Comprobar que un test sirve
Un test que nunca falla no protege. Se comprueba estropeando el código a propósito, por ejemplo cambiando una gravedad, y viendo si algún test falla. Aquí falló siempre al menos un caso.

### Problema técnico frente a problema de adopción
Antes de construir, se comprueba si el sistema que se usa de verdad ya lo hace. La PDA del ERP ya permitía codificar: faltaba que se supiera y se usara. Eso se arregla con un cambio de proceso, no con una herramienta (D-022).

### Código de barras único en Odoo
Odoo no deja repetir un código de barras en dos artículos de la misma compañía. No es una restricción de la base de datos: lo comprueba el código al guardar. El artículo deja de ser vendible desmarcando la casilla «Ventas» de la ficha.

### Stock negativo
Odoo Community no lo bloquea: si se valida una salida sin stock, la cantidad queda en negativo. Suele significar que la salida se registró antes que la entrada. En SAP Business One hay un ajuste para bloquearlo o permitirlo; el nombre exacto está por verificar.

### Tipo de operación
En Odoo, cada clase de movimiento (recepción, entrega, traslado interno) es un tipo de operación con su propia numeración. Se pueden crear tipos propios dentro de Inventario, por ejemplo «Ventas web», sin instalar Ventas. En SAP Business One lo más parecido es el tipo de documento; por verificar.

### Traspaso en dos pasos y ubicación de tránsito
Un traspaso entre almacenes se puede registrar como salida del origen a una ubicación de tránsito y recepción en el destino. Mientras no se recibe, el material está «en tránsito»: no cuenta en ningún almacén. En SAP Business One, solicitud de traslado y traslado de stock; por verificar.

### Extracto de movimientos con signo
Cada movimiento se guarda con signo: positivo si entra y negativo si sale. Así el stock de un día es la suma de todo lo anterior, como el saldo de una cuenta. Es lo que enseña el informe de auditoría de stock de SAP Business One.

### Punto de partida
Sumar movimientos solo da el stock real si se parte de una cifra conocida. Sin inventarios periódicos, esa cifra es un recuento validado o el cero de antes de la primera entrada del artículo. Si no hay ninguna de las dos, manda el recuento físico.

### Movimiento pendiente
Un pedido por entrar, un traspaso en tránsito y una devolución sin validar se tratan igual: movimientos documentados que aún no cuentan en el stock. Son los candidatos a explicar un negativo.

### Validador de un modelo (pydantic)
Función dentro del modelo que rechaza datos imposibles al crearlos, como una entrada que resta o un recuento negativo. El error salta donde entra el dato y no más tarde, en mitad de un cálculo.

### Test primero (rojo y verde)
Se escribe el test antes que el código y se comprueba que falla (rojo). Luego se escribe lo mínimo para que pase (verde). Así se sabe que el test detecta de verdad la falta del código.

### Varias bases de datos en un mismo Odoo
Un servidor de Odoo puede tener varias bases, cada una con sus datos, usuarios y API keys. La API elige la base con una cabecera. Sirve para tener dos demos sin que una estropee los datos de la otra.

### Azar con semilla
Un generador de números al azar que arranca siempre del mismo punto da siempre la misma secuencia. Los datos parecen aleatorios, pero son los mismos en cada ejecución y se pueden comprobar con tests.

### Tarea planificada (cron) de Odoo
Odoo ejecuta tareas automáticas cada cierto tiempo. La de planificación vuelve a reservar las líneas de las recepciones sin validar, y así rellenó una línea que se había dejado a 0. Lo que hace el sistema por su cuenta también cambia los datos.

### `localhost` frente a `127.0.0.1`
`localhost` es un nombre que puede apuntar a la dirección IPv4 (`127.0.0.1`) o a la IPv6. Si el servicio solo escucha en una, el equipo pierde tiempo probando la otra. Aquí costaba 2 segundos por llamada.

### Fecha de un movimiento en Odoo
Odoo fecha el movimiento cuando se valida el albarán, no cuando ocurrió. Para cargar un historial hay que escribir después la fecha real en el albarán. En SAP Business One se elige la fecha de contabilización al crear el documento.

### Recepción, entrega y traslado interno
Cada tipo de operación de Odoo es de una de estas tres clases, y de ella salen sus ubicaciones por defecto: una recepción va de proveedores al stock y una entrega, del stock a clientes. Al crear un tipo a mano hay que elegir la clase: Odoo propone recepción.

### Recuento ciego
Quien cuenta no ve cuánto dice el sistema, para que la cifra no le influya: si espera 7, tiende a encontrar 7. En SAP Business One, el recuento de inventario puede ocultar la cantidad en stock al que cuenta; por verificar el nombre exacto del ajuste.

### Conciliar
Explicar con documentos por qué dos cifras que deberían coincidir no coinciden (aquí, lo contado y el stock del ERP). Lo que no se explica no se corrige a ciegas: se investiga o, al final, se ajusta. En SAP Business One el cierre de un recuento genera la regularización del inventario.

### Combinaciones que suman una cantidad
Para saber qué documentos pendientes explican 7 unidades, se prueban todas las combinaciones y se quedan las que suman justo 7. Si hay dos, las dos son igual de válidas y decide la persona. Con 12 documentos son 4.095 combinaciones: para el ordenador, nada.

### Documento frente a patrón
Una explicación con documento (el pedido PC-118 tiene 7 pendientes) se puede comprobar en el ERP. Un patrón (−7 en la M y +7 en la L del mismo modelo) es una hipótesis que sale de los números y la confirma quien conoce el almacén.

### Prueba de mutaciones
Estropear a propósito una regla y comprobar que algún test falla. Si no falla ninguno, ese test no protegía nada. En la Fase 2 de la demo 02 se estropearon nueve reglas y los tests detectaron las nueve.

### Regularización
El movimiento con el que se corrige en el ERP lo que ha salido en un recuento: dar entrada a lo que faltaba, registrar una devolución o un ajuste. No es material que entra o sale: ya estaba contado. En SAP Business One, la contabilización del recuento de inventario genera la regularización; por verificar el nombre exacto del documento.

### Fallar cerrado
Si un control no sabe reconocer algo, lo rechaza en vez de dejarlo pasar. Aquí, una evidencia que no casa con la lista de lo citable se descarta aunque fuera correcta: se pierde alguna hipótesis buena, pero nunca llega una inventada.

### Cuando el modelo no hace lo que esperabas, mira la respuesta en bruto
Con el primer prompt, los controles quitaron casi todas las hipótesis. La respuesta en bruto mostró por qué: el modelo citaba frases enteras en vez de números de documento. Darle la lista exacta de lo que podía citar lo arregló.

### Casos reservados de verdad independientes
Si los casos reservados son copias de los de ajuste con otros números, aprobar los reservados no demuestra mucho. Hacen falta casos con otra estructura. Aquí solo 2 de 8 lo eran, y así consta.

### Sesgo de un modelo
Una preferencia sistemática que no sale de los datos. Aquí, sin pistas, Haiku pone casi siempre «venta sin salida» primero. No es un error en un caso, sino una tendencia que hay que conocer al leer sus hipótesis.

### Exportación desde una fecha
Un ERP real no da toda la historia: da los movimientos de un periodo. Lo pendiente, en cambio, hay que pedirlo entero, porque un pedido atrasado de hace meses puede ser justo el que explica un negativo. En SAP Business One, un informe de movimientos de stock por fechas más los pedidos abiertos.

### Movimiento de stock (`stock.move`) en Odoo
La línea de un albarán: qué artículo, cuántas unidades, desde qué ubicación y hacia cuál. El tipo de movimiento se deduce de esas ubicaciones: de proveedor al stock es una compra, del stock al cliente, una venta. Equivale a las líneas de los documentos de inventario de SAP Business One (entradas, entregas, traslados).

### Unidad de medida del movimiento
En Odoo una compra puede ir en cajas mientras el stock va en unidades. Si se suman sin convertir, 2 cajas cuentan como 2 unidades. En SAP Business One, la unidad de compra y la de inventario del artículo, con su factor.

### Fechas en UTC
Odoo guarda las fechas en hora universal y las enseña en la hora de cada usuario. Leyendo por la API llegan en UTC: una venta a las 00:30 en Madrid figura del día anterior.


### Estado de las casillas en Streamlit
Cada casilla guarda su valor en la sesión con su clave, pero si en una ejecución no se dibuja (por ejemplo, al pasar a otra vista), Streamlit la borra. Para conservar lo contado al cambiar de vista, se reescriben esas claves al principio de cada ejecución.

### Recuento ciego
Quien cuenta no ve la cifra del sistema, para que no influya en lo que cuenta («si el sistema dice 3, busco hasta encontrar 3»). Es una práctica habitual en los inventarios. En SAP Business One, el recuento de inventario puede ocultar la cantidad en stock a quien cuenta; por verificar.

### La herramienta no elige
Cuando dos explicaciones son igual de buenas, se enseñan las dos y decide la persona. En la pantalla eso incluye no dejar ninguna opción marcada por defecto: si no, un clic distraído elige por ella.

### Alertas de usuario (SAP Business One)
Una consulta guardada que SAP ejecuta con una frecuencia (minutos, horas, días…) y que avisa a unos usuarios de SAP si devuelve filas. No tiene estado: se repite mientras la consulta siga devolviendo filas. Según la documentación pública, sin probar en el SAP real. En Odoo, lo más parecido son las reglas de automatización.

### Alerta de desviación del stock mínimo (SAP Business One)
Alerta predefinida que salta al dar salida a un artículo por debajo del mínimo de su ficha. Avisa al sacar material, no al darle entrada, así que no sirve para el aviso de llegadas. Según la documentación pública.

### Reglas de automatización (Odoo)
Módulo `base_automation`, que viene en Community pero no está instalado en las bases de prácticas. Lanza una acción (crear una actividad, enviar un correo, llamar a un webhook) cuando un registro cambia, por ejemplo cuando una recepción pasa a «hecho». Equivalencia en SAP Business One: alertas de usuario, más el SDK o la Service Layer para lo que no cubren.

### Actividades (Odoo)
Tareas asignadas a una persona sobre un registro, como una recepción o un producto. La barra superior cuenta las pendientes. Es lo más parecido de serie al número en rojo de la PDA, pero sin respuesta con cantidades. Equivalencia en SAP Business One: actividades (OCLG).

### Reglas de reabastecimiento (Odoo)
`stock.warehouse.orderpoint`: mínimo y máximo por producto y ubicación, pensados para proponer compras. Equivalencia en SAP Business One: stock mínimo y máximo por almacén en los datos de almacén del artículo (OITW). En la demo 03, el mínimo va por familia y es de la herramienta, no del ERP.

### Duración de las API keys (Odoo)
Cada grupo de usuarios tiene un tope de días; el de usuario interno es de 90. La pantalla solo ofrece las duraciones que caben en ese tope: «1 día» y «1 mes», porque «1 año» lo supera. Las claves se guardan en cada base de datos, así que una base copiada de otra arrastra las mismas claves hasta que se cambian.

### HTTP 401
Respuesta de un servidor que dice «no sé quién eres»: la clave falta, está mal o ha caducado. Es distinto del 403, que dice «sé quién eres, pero no puedes hacer esto».

### `model_copy` en pydantic
Copia un modelo cambiando campos, pero **sin volver a validarlo**. Para crear una versión nueva de un objeto inmutable y que se compruebe, hay que construirlo otra vez (`model_validate`); en la demo 03 lo hace `Aviso.con_respuesta`.

### Web app: petición, ruta, plantilla y respuesta
El móvil pide una dirección (`GET /llegadas`). El servidor (FastAPI) busca la función de esa ruta, que pregunta a las reglas, rellena una plantilla HTML (Jinja2) y devuelve la página. Para guardar algo, un formulario envía un `POST`. Equivalencia en SAP Business One: es lo que hace por dentro el cliente web o la Service Layer.

### POST-redirect-GET
Después de guardar, el servidor no devuelve una página sino una redirección (303) a otra dirección, que el navegador pide con `GET`. Así, recargar la página no vuelve a enviar el formulario ni duplica la respuesta.

### HTMX
Una librería de un solo archivo que deja que el HTML pida trozos de página al servidor sin recargarla: el número en rojo se actualiza solo cada minuto. Ahorra casi todo el JavaScript, y si no carga la app sigue funcionando con formularios normales.

### SQLite: cabecera y líneas
Una base de datos en un solo archivo, sin servidor. Las respuestas de la tienda se guardan como un pedido del ERP: una tabla de cabeceras y otra de líneas, unidas por el número de la cabecera. Las consultas van con parámetros (`?`), para que un dato nunca se ejecute como SQL. Equivalencia en SAP Business One: OPOR (cabecera) y POR1 (líneas).

### CSRF
Que una página web ajena haga que tu navegador envíe un formulario a otra app sin que lo sepas. Se evita comprobando que el envío viene de la propia app (cabecera `Origin`).

### CSP (política de seguridad del contenido)
Una cabecera que le dice al navegador de dónde puede cargar código y estilos. Con «solo de aquí», un texto malicioso metido en la página no podría ejecutarse.

### IP de cada aparato y perfiles de red de Windows
Cada aparato de la Wi-Fi tiene su número (el ordenador, la 89; el móvil, la 96): en el móvil se pone el del ordenador. Windows trata cada red como pública (no se fía) o privada (casa o trabajo), y el firewall da permisos por programa y por tipo de red.

### Fecha de puesta en marcha
Una herramienta que avisa de novedades tiene que saber desde cuándo avisa: lo anterior sirve de historia (para saber si algo es nuevo), pero no genera avisos que nadie va a revisar.

### Odoo guarda las fechas en UTC
Odoo guarda todas las fechas en hora universal (UTC) y las enseña en la hora de cada usuario. En España, en invierno van una hora por delante y en verano, dos. Una herramienta que lee de Odoo y no convierte ve todo una o dos horas antes. Equivalencia en SAP Business One: sin verificar; por lo que se sabe, guarda la fecha del documento y la hora de creación en hora local. Habría que comprobarlo en la versión de la empresa antes de integrarla.

### Operación idempotente
La que, repetida, deja todo igual que la primera vez. El script que corrigió las fechas de Odoo solo cambia lo que está mal: si se lanza dos veces, la segunda no toca nada. Así se puede repetir sin miedo si falla a medias.

### Guardar en memoria un rato y seguir con lo último leído
Leer el ERP en cada pantalla sería lento: la PDA guarda lo leído un minuto. Si Odoo deja de responder, sigue enseñando lo último que leyó y lo avisa, en lugar de dejar de funcionar.

### Correo *noreply* de GitHub
Una dirección que da GitHub (`número+usuario@users.noreply.github.com`) para firmar los commits sin enseñar el correo personal. GitHub enlaza igualmente cada commit con la cuenta. Sin equivalencia en SAP Business One.

### Reescribir el historial: cambian los hashes, no el contenido
El hash de un commit depende de su autor, su fecha y su commit padre, así que cambiar el correo cambia todos los hashes. El «árbol» (`rama^{tree}`) es la huella del contenido: si coincide antes y después, ningún archivo ha cambiado. Por eso solo se reescribe lo que no se ha publicado.

### `git bundle` y mailmap
Un bundle es el repositorio entero (todas las ramas y su historia) en un solo archivo, que se puede verificar y clonar. Un mailmap es una tabla «nombre y correo nuevos ← correo antiguo» que `git filter-repo` usa para cambiar autor y committer en todos los commits.

### Cuándo no usar IA
Si todos los datos de un texto ya los tiene el código, una plantilla lo escribe siempre bien, gratis y sin poder inventar. La IA tiene sentido donde no hay regla fija: leer documentos desordenados o proponer hipótesis.


### `.gitignore` frente a `.git/info/exclude`
Los dos le dicen a Git qué no seguir. `.gitignore` se sube con el repositorio y vale para todos los clones; `.git/info/exclude` es local y no se publica, útil para ignorar algo sin que se vea su nombre. Sin equivalencia en SAP Business One.

### Metadatos de las fotos (EXIF)
Una foto del móvil puede llevar dentro el modelo del teléfono, la fecha y la ubicación GPS. Antes de publicar capturas se comprueba que no los tengan (aquí, con la librería Pillow). Sin equivalencia en SAP Business One.

### Código publicado sin licencia
En GitHub, un repositorio sin licencia se puede ver, pero no reutilizar: todos los derechos son del autor. Se deja claro con una sección «Licencia» en el README. Sin equivalencia en SAP Business One.

### Remoto y primer push
Un remoto es la dirección de otra copia del repositorio; la de GitHub se llama, por costumbre, `origin` (`git remote add origin <url>`). `git push -u origin main` sube la rama y la deja enlazada, para que después baste con `git push` y `git status` diga si vas por delante o por detrás. Sin equivalencia en SAP Business One.

### El tope de una API key se mira al crearla (Odoo)
Odoo toma el tope más alto de los grupos del usuario y lo comprueba solo en el momento de crear la clave; después cuenta la fecha guardada, en hora UTC. Subir el tope, crear la clave y volver a bajarlo es válido. Sin equivalencia verificada en SAP Business One.

### Comprobar que se usa lo nuevo
Al cambiar una clave, lo viejo puede seguir funcionando un tiempo y dar una prueba buena por el motivo equivocado. Hay que comprobar cuál se está usando, no solo que funciona. Sirve igual para un recuento o una tarifa: primero, que sea la versión nueva.

### Vídeo a partir de HTML
Una página web con una línea de tiempo se puede convertir en vídeo: un navegador sin ventana la fotografía fotograma a fotograma (30 por segundo) y FFmpeg une las fotos en un MP4. Para cambiar un texto se edita el HTML y se vuelve a generar, sin grabar de nuevo. Sin equivalencia en SAP Business One.

### WebP animado
Un formato de imagen que admite animación, como el GIF, pero con mejor color y mucho menos peso. No lleva sonido. Sirve para enseñar un vídeo corto donde solo se admiten imágenes, como la página de un repositorio de GitHub. Sin equivalencia en SAP Business One.

### Probar lo publicado como lo verá otra persona
Que un archivo esté bien en el ordenador no asegura que se vea bien donde se publica. Hay que abrir la página final, sin iniciar sesión, y pulsar los enlaces. Es lo mismo que comprobar una entrada ya contabilizada en el ERP y no solo el borrador.

### Política de contenido (CSP)
Una lista, al principio de una página web, de lo que puede ejecutar y a dónde puede enviar datos. Lo que no está en la lista, el navegador lo bloquea. Es una segunda barrera: si se colara código extraño, no podría ejecutarse ni mandar una clave a otro sitio. Recuerda a las autorizaciones de SAP Business One, que limitan lo que puede hacer un usuario aunque haya entrado.

### Superficie expuesta
Todo lo que se puede llamar desde fuera, se use o no. Una página antigua que nadie abre sigue siendo una puerta. En Apps Script, si el proyecto sirve una página web, el navegador puede llamar a las funciones cuyo nombre no termina en `_`. La forma más segura de proteger lo que no se usa es retirarlo. Es como un usuario del ERP que ya no trabaja en la empresa: se da de baja.

### El historial de Git también se publica
Borrar un dato de un archivo lo quita de la última versión, no de las anteriores. GitHub, además, guarda copias de las *pull requests*. Por eso hay que revisar antes de publicar. Se parece a corregir un documento contabilizado en SAP Business One: la corrección no borra el registro original.

### Tope de uso
Un contador por persona y día que corta las llamadas de pago al llegar a un límite. No impide que roben una clave, pero limita lo que cuesta. Necesita un cerrojo: sin él, muchas peticiones a la vez podrían contar como una. Es el mismo problema que dos personas descontando a la vez la última unidad de un artículo.

### Vacío no es cero
«No he contado» y «he contado y no hay nada» son dos datos distintos. En una base de datos, lo primero es la ausencia de dato (`NULL` o ninguna fila) y lo segundo, un 0. Si se mezclan, un artículo sin contar parecería agotado. Equivalencia con el recuento de inventario de SAP Business One: sin verificar.

### Control de cambios al guardar (concurrencia optimista)
Dos personas abren el mismo artículo y las dos guardan: sin control, la segunda borra lo de la primera sin saberlo. La pantalla recuerda lo que había al abrirse y, si al guardar ha cambiado, avisa en vez de pisar. Se llama optimista porque no bloquea a nadie mientras cuenta.

### Abrir una base de datos en solo lectura
Un programa que solo necesita consultar se conecta sin permiso para escribir: aunque tenga un fallo, no puede estropear los datos del otro. En SQLite se pide al abrir el archivo (`mode=ro`). Es la misma idea que la clave de solo lectura de Odoo que usan las demos.
