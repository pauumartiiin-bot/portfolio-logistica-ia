# Bitácora

Una entrada por sesión, la más reciente arriba. El tiempo invertido es el uso real según las horas de la conversación, sin huecos; no se estima.

<!-- Plantilla:
## AAAA-MM-DD · Demo NN · Fase N
- **Qué hicimos:**
- **Decisiones:**
- **Errores y cómo se resolvieron:**
- **Qué he aprendido:**
- **Tiempo invertido:**
- **Siguiente paso:**
-->

## 2027-01-01 · Demos 02 y 03 · Una prueba más por regla
- **Qué hicimos:** dos tests nuevos (capa: evaluación), sin cambiar las reglas.
  - **Demo 02:** dos artículos sin modelo nunca se cruzan entre sí, aunque a uno le falte lo que le sobra al otro.
  - **Demo 03:** una respuesta de la tienda dada justo en el momento del cálculo ya cuenta.
  - **Comprobación:** cada regla se rompió en memoria, sin tocar su archivo, y en su archivo de tests solo falló la prueba nueva. Batería completa: 861 pasan y 37 se saltan (necesitan Odoo).
- **Decisiones:** ninguna técnica nueva.
- **Errores y cómo se resolvieron:** ninguno en las reglas; lo que había era un hueco en los tests. Con la regla de la demo 02 rota, seguían pasando los 103 tests de cruces, conciliación, escenario y evaluación. Con la de la demo 03 rota, fallaban 4 de la PDA, pero ninguno de los de la propia regla.
- **Qué he aprendido:** Que pasen muchos tests no quiere decir que todo esté protegido: rompimos una regla de la demo 02 y 103 tests siguieron en verde. También que conviene probar el caso justo en el límite, como una respuesta a la misma hora del cálculo, porque ahí un `<` en lugar de un `<=` cambia el resultado. Y que es mejor que falle el test de la propia regla que uno de la pantalla, porque te lleva directo al fallo.
- **Tiempo invertido:** unos 4 min de uso real (12:13–12:18), sacado de las horas de la conversación, sin huecos de más de 20 min.
- **Siguiente paso:** desde el 4 de enero, SAP.

## 2026-12-27 · Demo 02 · La oficina carga sola el recuento de la PDA
- **Qué hicimos:**
  - **Integración:** `recuento_pda.py` lee la base local de la PDA en solo lectura y devuelve el recuento terminado de una hoja.
  - **Diseño:** la pantalla lo carga si la hoja está vacía y dice de dónde sale; si ya hay algo escrito, avisa y ofrece un botón.
  - **Evaluación:** 10 tests nuevos, de la PDA a la oficina. Los 27 que ya tenía la pantalla siguen pasando y ahora no dependen de la base real de la PDA. Batería completa: 859 pasan y 37 se saltan (necesitan Odoo).
- **Decisiones:** D-053.
- **Errores y cómo se resolvieron:** al recorrerlo en el navegador, la barra lateral seguía diciendo que el recuento sale siempre del CSV. Se corrigió: los tests no miraban ese texto.
- **Qué he aprendido:** a abrir una base de datos en solo lectura. En `APRENDIZAJE.md`.
- **Tiempo invertido:** unos 4 min de uso real (13:23–13:27), sacado de las horas de la conversación, sin huecos de más de 20 min.
- **Siguiente paso:** desde el 4 de enero, SAP.

## 2026-12-27 · PDA · Módulo «Recuento»
- **Qué hicimos:**
  - **Lógica:** qué falta por contar, cuándo se cierra un recuento y qué se puede repetir. El veredicto lo dan las reglas de la demo 02, sin copiarlas.
  - **Integración:** rutas nuevas en la PDA, lectura de las hojas de negativos en CSV y dos tablas en SQLite.
  - **Diseño:** cinco pantallas (hojas, artículos, contar, terminar y resultado), con botones de 60 px.
  - **Evaluación:** 24 tests nuevos; las tres hojas dan el mismo veredicto que en la demo 02. Batería completa: 849 pasan y 37 se saltan (necesitan Odoo). Recorrido en el navegador a tamaño de móvil.
  - **Además:** el tope de las claves de Odoo se queda en 365 días, por decisión de Pau.
- **Decisiones:** D-052.
- **Errores y cómo se resolvieron:** el plan decía que un recuento terminado no se podía cambiar, pero la propia herramienta propone «Repetir el recuento» cuando sale dudoso. Se dejó volver a contar solo lo dudoso y lo no contado.
- **Qué he aprendido:** que vacío no es cero y cómo evitar que dos personas se pisen al guardar. En `APRENDIZAJE.md`.
- **Tiempo invertido:** unos 6 min de uso real (13:07–13:14), sacado de las horas de la conversación, sin huecos.
- **Prueba en el móvil:** hecha por Pau el mismo día; todo bien.
- **Siguiente paso:** desde el 4 de enero, SAP.

## 2026-12-27 · Repositorio · Vídeos verticales de 16 segundos
- **Qué hicimos:**
  - **Dos vídeos nuevos** (capa: diseño), de las demos 01 y 03, en vertical (1080×1920), con sonido y en español. Parten de la plantilla del vertical de la demo 02, que se hizo en otra sesión. Pau aprobó los textos antes de montarlos.
  - **Un solo ejemplo por vídeo:** el tejano pedido en negro que figura en azul en el albarán (demo 01) y la chaqueta nueva que la tienda pide desde la PDA (demo 03). Cada cifra sale de la ficha o de una captura.
  - **Publicación:** los tres verticales, en `docs/videos/`, enlazados en la ficha de cada demo.
  - **Comprobación** (capa: evaluación): validación de HyperFrames sin errores y con 5 avisos sobre cómo se reparten las escenas en archivos; un fotograma por segundo de cada vídeo; volumen medido, no escuchado. 825 tests pasan y 37 se saltan.
- **Decisiones:** ninguna técnica nueva; siguen el método de D-049. El vídeo de la demo 01 no dice que la IA lee el albarán, porque en sus capturas está marcada la opción sin IA.
- **Errores y cómo se resolvieron:**
  - La validación hizo falta más de una vez: la primera falló en la demo 03, porque faltaba copiar dos capturas, y se repitió después de los retoques.
  - En la primera versión de la demo 03, una nota pisaba el botón «Imprimir», la lista de tallas se cortaba después de la M y quedaba fondo vacío. Las capturas que había no llegaban más abajo de esa talla: se sacó una completa de la PDA en marcha, con los CSV ficticios y sin Odoo.
- **Qué he aprendido:** Creía que, con la plantilla hecha, los otros dos vídeos serían cambiar textos y capturas. Pero cada captura pide su encuadre: en el de la PDA, una nota tapaba el botón «Imprimir» y la lista de tallas se cortaba en la M. La comprobación automática no avisó de nada de eso; hubo que mirar el vídeo con calma. Y me quedo con otra cosa: un vídeo solo debe contar lo que se ve. En el de los albaranes no digo que los lee la IA, porque en esas capturas no estaba activada.
- **Tiempo invertido:** unos 26 min de uso real (12:36–13:02), sacado de las horas de la conversación; sin huecos de más de 20 min. No incluye el vertical de la demo 02.
- **Siguiente paso:** escuchar los verticales de las demos 01 y 03; en enero, el módulo «Recuento» de la PDA.

## 2026-12-26 · Repositorio · Reglas de CLAUDE.md al día
- **Qué hicimos:** revisión de CLAUDE.md (capa: IA/prompting). Se actualizaron las reglas de Odoo, API, LLM y tiempo de la bitácora, y se añadieron dos: apuntar otras mejoras sin tocarlas y pasar las pruebas una vez.
- **Decisiones:** ninguna técnica nueva; el proveedor de LLM ya estaba en D-014.
- **Errores y cómo se resolvieron:** el comando de auditoría no arrancó, porque la consola no tenía la sesión iniciada; se siguió su guía a mano.
- **Qué he aprendido:** las reglas también caducan: conviene quitar las de decisiones ya tomadas.
- **Sin probar todavía:** los vídeos verticales sirvieron de prueba parcial; faltan la batería completa y los cambios de Odoo y LLM.
- **Tiempo invertido:** unos 11 min de uso real (26 dic, 20:42–20:49; 27 dic, 12:33–12:37), compartidos con otros dos repositorios.
- **Siguiente paso:** cerrar la sesión de los vídeos verticales.

## 2026-12-25 · Proyectos personales · Diseño, privacidad, seguridad y widget
> Sesión del 22 al 25 de diciembre sobre las apps personales («Ruta» y la de gastos). En las demos de este repositorio no se ha tocado nada.
- **Qué hicimos:**
  - **Diseño** (capa: diseño): seis prototipos navegables con datos inventados, tres por app, y los dos elegidos pasados a las apps publicadas. El contraste del texto se calculó en el peor caso de cada fondo.
  - **Comando `/buzon`** (capa: IA/prompting): revisa los vídeos guardados en Notion, comprueba lo que afirman y rellena una ficha por vídeo; aprobar o descartar sigue siendo de Pau. Primera pasada con ocho vídeos. Límite de «Aplicar ya»: de una a tres ideas al mes.
  - **Privacidad:** la documentación pública de la app de gastos tenía datos personales. Se cambiaron por datos inventados, en las evaluaciones se quitaron los importes, y el repositorio público se rehízo sin historial (D-050).
  - **Seguridad** (capas: evaluación e integración): repaso de las dos apps con una lista de 14 pruebas. En la de gastos se cerró una página antigua del servidor, y se añadieron una política de contenido (CSP) y un tope diario de uso de la IA.
  - **Widget del iPhone** (capa: integración): próximo hito, días que faltan y tareas que vencen, leídos de una hoja de cálculo en solo lectura (D-051). Pau lo ha probado en su móvil y funciona.
- **Decisiones:** D-050 y D-051.
- **Errores y cómo se resolvieron:**
  - La página antigua de Apps Script permitía llamar desde el navegador a 71 funciones, y varias no pedían token. Se vio leyendo la página, sin ejecutar ninguna. Se retiró `doGet` y se comprobó desde fuera que ya no responde.
  - El plan de limpieza era reescribir el historial de Git, pero GitHub guarda una copia de cada *pull request* que no se puede borrar desde Git. Se cambió por un repositorio nuevo.
  - La lectura de la hoja solo devuelve una muestra de las tablas largas. El widget usa la pestaña de resumen, que es corta y ya trae calculado lo siguiente que vence.
- **Qué he aprendido:** qué hace una CSP; que una función «interna» puede estar expuesta si el servidor sirve una página; que borrar un dato del archivo no lo borra del historial. En `APRENDIZAJE.md`.
- **Sin probar todavía:** no hay confirmación de haber dictado un gasto real después de poner la CSP y el tope.
- **Tiempo invertido:** unas 2 h 15 min de uso real, sacadas de las horas de la conversación (22 dic, unos 20 min; 23 dic, 34 min; 25 dic, 11:21–12:44), quitando los huecos de más de 20 min.
- **Siguiente paso:** desde el 4 de enero, SAP; en enero, el módulo «Recuento» de la PDA; del 25 al 31, confirmar los huecos de los módulos de Odoo.

## 2026-12-22 · Repositorio · Vídeos de 30 segundos de las tres demos
- **Qué hicimos:**
  - **Herramientas** (capa: integración), en el usuario de Windows y no en este repositorio: HyperFrames 0.10.59 (convierte HTML en MP4) y claude-video 0.3.2 (saca fotogramas y subtítulos de un vídeo), con FFmpeg, yt-dlp y Deno. claude-video queda en modo local, sin enviar nada fuera, y HyperFrames con el envío de datos de uso desactivado.
  - **Tres vídeos** (capa: diseño) de 30 s a 1920×1080, con el mismo esquema: caso real → problema → herramienta que avisa → persona que decide → una cifra de la evaluación. Usan las pantallas reales, capturadas a 2,5–4×, y datos ficticios. Llevan efectos de sonido; ni música ni voz.
  - **Publicación:** en `docs/videos/`, el MP4, la portada y una versión animada WebP de cada uno; enlazados en el README y al principio de cada ficha. Comprobado en la página pública, sin iniciar sesión.
  - **Comprobación:** validación de HyperFrames sin errores en los tres; 825 tests pasan y 37 se saltan.
- **Decisiones:** D-049.
- **Errores y cómo se resolvieron:**
  - GitHub no reproduce los MP4 guardados en el repositorio: al pulsar la portada solo ofrecía descargarlo. Se vio al abrir la página ya publicada, y se arregló con la versión animada dentro de la ficha.
  - Por defecto, claude-video buscaba claves en el `.env` de la carpeta actual y habría enviado el audio a Groq. Se vio leyendo su código antes de usarlo; por eso quedó en modo local.
  - En los borradores había óvalos que pisaban letras, una fila cortada y restos de texto bajo la franja; se corrigieron mirando fotogramas.
- **Qué he aprendido:** que un vídeo se puede hacer con HTML y una línea de tiempo; qué es un WebP animado; que lo publicado hay que probarlo como lo verá otra persona. En `APRENDIZAJE.md`.
- **Tiempo invertido:** unos 38 min de uso real (23:50 del 21 dic – 00:28 del 22 dic), sacado de las horas de la conversación; sin huecos.
- **Siguiente paso:** escuchar los tres vídeos (nadie ha oído todavía el sonido); si se quiere, grabar los largos con voz; en enero, el módulo «Recuento» de la PDA.

## 2026-12-21 · Odoo · API keys renovadas por un año
- **Qué hicimos:**
  - **Tope de duración:** Pau subió a 365 días el del grupo «Role / User» en `motodemo`, `motodemo02` y `motodemo03`, para que la pantalla ofreciera «1 año».
  - **Seis claves nuevas**, creadas por Pau (lectura y carga en cada base) y guardadas en `.env`. Caducan el 21 de diciembre de 2027.
  - **Comprobación sin ver los valores:** las seis de `.env` son las nuevas; cada una funciona en su base y Odoo la rechaza en las otras dos; lectura no puede crear recepciones y carga sí (preguntado a Odoo, sin escribir). 862 tests pasan con Odoo en marcha.
- **Decisiones:** D-048.
- **Errores y cómo se resolvieron:**
  - Con el tope ya subido, la ventana seguía sin ofrecer «1 año». Por la API, Odoo sí lo ofrecía: era la copia que la pantalla guarda en el navegador. Se propuso entrar en una ventana de incógnito.
  - La primera comprobación salió bien, pero con las claves viejas, que aún valían: `.env` estaba sin guardar en el Bloc de notas. Se vio al comparar qué clave de Odoo era la del archivo. Que algo funcione no demuestra que use lo nuevo.
  - Claude propuso claves de solo lectura al verlas en el código público de Odoo 20, pero la versión instalada (`20.0-20261015`) no las trae.
- **Qué he aprendido:** el tope de duración se mira solo al crear la clave, y Odoo guarda la caducidad en hora UTC (las viejas vencían a la 1:00 de aquí, no a medianoche).
- **Tiempo invertido:** unos 26 min de uso real (21:51–21:53 y 23:23–23:47 del 21 dic), sacado de las horas de la conversación. Se quitó el hueco de 21:53 a 23:23; dentro de él, Pau subió el tope en `motodemo` (23:17), y ese rato no está contado.
- **Siguiente paso:** borrar en Odoo las seis claves del 22 nov (caducan solas esta noche) y devolver el tope a 0 en las tres bases; grabar los vídeos.

## 2026-12-21 · Repositorio · Limpieza local tras publicar
- **Qué hicimos:**
  - **Worktree y rama:** `git worktree remove` y `git branch -d claude/demos-rol-presentation-7e6553`. La rama estaba fusionada y el worktree no tenía cambios; solo archivos ignorados. Su `launch.json` es idéntico al de `main`, y su base local de la PDA es más antigua que la de `main` y está en la copia de seguridad. Ahora solo quedan `main` y `origin/main`.
  - **Presentación:** antes se comprobó que la carpeta de la raíz tenía todo lo del worktree, byte a byte. Se copió el único archivo que faltaba (`presentacion_rol_sin_videos.pptx`) y la copia duplicada del worktree se mandó a la papelera de Windows.
  - **filter-repo fuera:** desinstalado del `.venv` y borrada `.git/filter-repo` (la tabla de hashes viejos y nuevos). Con el repositorio público, reescribir el historial obligaría a un push forzado y rompería los enlaces a los commits.
  - **Comprobación:** `git fsck` sin errores (solo un objeto suelto sin uso, que no se publica y Git limpia solo); `main` igual que en GitHub.
- **Decisiones:** actualización de D-045 (la rama del worktree).
- **Errores y cómo se resolvieron:** ninguno.
- **Qué he aprendido:** que `git branch -d` se niega a borrar una rama sin fusionar (`-D` la forzaría) y que `git worktree remove` se niega si hay cambios: dos frenos de seguridad.
- **Tiempo invertido:** unos 4 min de uso real hoy (15:40–15:44), sacado de las horas de la conversación. El paso de la presentación, la madrugada del 21 (00:26–00:35, unos 9 min), no entró en el cierre del 20 dic.
- **Siguiente paso:** comprobar en GitHub (*Settings → Emails*) que están activados «Keep my email addresses private» y «Block command line pushes that expose my email»; renovar las API keys de Odoo (en otro chat); grabar los vídeos.

## 2026-12-21 · Repositorio · Publicado en GitHub
- **Qué hicimos:**
  - **Repositorio público** `pauumartiiin-bot/portfolio-logistica-ia`, creado vacío por Pau en la web de GitHub (sin README, .gitignore ni licencia).
  - **Remoto y push:** `git remote add origin …` y `git push -u origin main`. Solo `main`; la rama del worktree no se sube. Sin instalar nada: Git ya trae Git Credential Manager para iniciar sesión.
  - **Comprobación:** en GitHub, `main` apunta al mismo commit que en local (`60cfaca`), 49 commits, todos con el *noreply* y enlazados a la cuenta; ningún archivo ignorado subido (`.env`, `.venv`, `presentacion`, `app_pda/datos`, `odoo/copias`, `.claude`). La página se ve sin iniciar sesión.
- **Decisiones:** D-047.
- **Errores y cómo se resolvieron:** ninguno. La descripción del repositorio en GitHub empieza con una comilla «, copiada de la propuesta; se corrige desde «About» en la página del repositorio.
- **Qué he aprendido:** qué es un remoto (`origin`) y qué hace `-u` en el primer push.
- **Tiempo invertido:** unos 6 min de uso real hasta escribir esta entrada (15:27–15:33 del 21 dic), sacado de las horas de la conversación; se quitó el hueco de 00:55 a 15:27, sin actividad.
- **Siguiente paso:** corregir la descripción en GitHub; renovar las API keys de Odoo, que caducan el 22 dic; decidir si se quita el worktree y su rama; grabar los vídeos.

## 2026-12-21 · Repositorio · Historial sin los dos rastros de la revisión de privacidad
- **Qué hicimos:**
  - **Archivos actuales:** el cierre anterior había vuelto a escribir la palabra del nombre de la empresa en 4 líneas de esta bitácora y de D-045; se cambió por una descripción.
  - **Copia de seguridad** en la carpeta de copias de siempre: `portfolio-2026-12-21.bundle` (1,9 MB, «is okay», historia completa de las dos ramas).
  - **Reescritura** con `git filter-repo --replace-text` y `--replace-message`, con pares literales que dejan el mismo texto que ya tenían los archivos actuales: la palabra pasa a «tienda de saldos», la ruta de la copia pasa a «una carpeta de copias», y el mensaje de un commit se corrige. El archivo de pares, que llevaba la palabra y la ruta, estaba fuera del repositorio y se borró al terminar.
  - **Comprobación:** cero coincidencias en los 48 commits y en los mensajes; **el árbol de `main` es idéntico al de antes** (`7542a77…`), así que el contenido de hoy no ha cambiado; `git fsck` sin errores; todos los commits siguen con el *noreply*. La rama del worktree sigue fusionada y, comparada con la copia, solo cambia la línea de CLAUDE.md esperada. Worktree alineado con `git reset --hard`; su `app_pda/datos` sigue en su sitio.
- **Decisiones:** D-046.
- **Errores y cómo se resolvieron:** el commit que arreglaba las 4 líneas desapareció en la reescritura: después de las sustituciones no cambiaba nada, y `filter-repo` quita los commits vacíos. Por eso hay 48 commits y no 49; el contenido es el mismo.
- **Qué he aprendido:** `--replace-text` sustituye texto en todas las versiones de todos los archivos, y `--replace-message`, en los mensajes; si las sustituciones dejan el mismo texto que la versión actual, el árbol final no cambia y sirve de prueba.
- **Tiempo invertido:** unos 5 min de uso real hasta escribir esta entrada (00:50–00:55 del 21 dic), sacado de las horas de la conversación; sin huecos.
- **Siguiente paso:** crear el repositorio en GitHub, añadir el remoto y subir solo `main`; decidir si se quita el worktree y su rama; renovar las API keys de Odoo, que caducan el 22 dic.

## 2026-12-21 · Repositorio · Listo para publicar en GitHub (CLAUDE.md, perfil y privacidad)
- **Qué hicimos:**
  - **CLAUDE.md aligerado** de 39.739 a 11.655 caracteres. Las secciones de las tres demos y las líneas de «Estado actual» pasan, sin resumir, a `demos/<demo>/ESTADO.md`; lo general (demo de la PDA cancelada, API keys, pendientes comunes) va a `docs/ESTADO_GENERAL.md`. En CLAUDE.md queda un «Estado» de 4 líneas. Un script comprobó que las 183 líneas no vacías que salen están en alguno de los archivos nuevos: 0 perdidas.
  - **Perfil actualizado** en CLAUDE.md, README.md («Sobre mí») y LOGROS_CV.md («Perfil»): SGA integrado con SAP Business One (no SAP directamente), Máster en Inteligencia Artificial de BIG school (título propio) y objetivo de perfil técnico de ERP para logística. Con el perfil, CLAUDE.md queda en 11.860 caracteres.
  - **Revisión de privacidad** (solo lectura) de los archivos publicables y de los 46 commits: sin nombres de compañeros, sin correo personal (todos los commits con el *noreply*), sin teléfonos ni claves; capturas sin EXIF ni GPS y PDF solo con la fecha. `.env`, `.venv`, `app_pda/datos` y `presentacion` no se publicarían (`presentacion`, por `.git/info/exclude`) y `.env.example` no tiene valores, ni los tuvo.
  - **Limpieza aprobada por Pau:** una palabra que coincide con el nombre de la empresa → «tienda de saldos» (ESTADO de la demo 02), la ruta local de la copia de seguridad fuera de esta bitácora y «como haría en SAP» → «como se haría en el ERP» (ESTADO de la demo 01).
  - **Licencia:** sección al final del README: el código se publica para consulta, todos los derechos reservados. Sin archivo LICENSE.
- **Decisiones:** D-044 (cómo aligerar CLAUDE.md) y D-045 (privacidad antes de publicar: arreglar los archivos y no reescribir el historial).
- **Errores y cómo se resolvieron:**
  - La primera comprobación dio una línea perdida: el encabezado «## Estado actual», que en los archivos nuevos se llamaba «## Estado». Se renombró y quedó en 0.
  - Una frase de la parte 2 se propuso con el número equivocado en el botón («frase 2» en vez de la 4); se aclaró antes de tocarla.
  - Otra sesión de Claude hizo dos commits en la misma carpeta mientras trabajábamos (`ebd5dba` y `82e5bb0`). No hubo choque: cada commit solo llevó sus archivos y la línea que esa sesión cambió en CLAUDE.md llegó a `ESTADO.md` de la demo 01.
- **Qué he aprendido:** `.git/info/exclude` frente a `.gitignore`; que las fotos pueden llevar la ubicación en los metadatos (EXIF) y cómo comprobarlo; que, sin archivo de licencia, el código publicado no se puede reutilizar.
- **Tiempo invertido:** 25 min de uso real (00:25–00:50 del 21 dic), sacado de las horas de la conversación; sin huecos de más de 20 min.
- **Siguiente paso:** decidir si se reescribe el historial para quitar esa palabra y la ruta de los commits antiguos (opcional, D-045) y si se quita el worktree y su rama; crear el repositorio en GitHub, añadir el remoto y subir solo `main`.

## 2026-12-20 · Repositorio · Correo de autor antes de publicar en GitHub
- **Qué hicimos:**
  - **Comprobaciones (solo lectura):** 42 commits, todos con el correo personal de Pau como autor y como committer; dos ramas (`main` y `claude/demos-rol-presentation-7e6553`, ya fusionada y en el mismo commit), un worktree limpio, sin remoto, sin etiquetas y sin cambios reales. El correo personal no aparecía en ningún archivo ni mensaje de commit: bastaba con cambiar autor y committer.
  - **Copia de seguridad** en una carpeta de copias fuera de OneDrive: un `git bundle` de todas las ramas (1,8 MB, verificado) y la carpeta entera con `.git` y `.env`, sin `.venv` ni `.pytest_cache` (160,9 MB). La carpeta lleva las claves: se queda solo en este ordenador.
  - **Reescritura** con `git filter-repo` y un mailmap temporal fuera del repositorio (borrado al terminar): el correo nuevo es el *noreply* de GitHub y el nombre sigue siendo «Pau». Los mensajes no cambian (las líneas `Co-Authored-By` siguen).
  - **Comprobación:** cero commits con el correo antiguo; cada rama, 42 commits y el mismo árbol que antes (`5bb3350…`): no se ha tocado el contenido, solo cambian los hashes. `git fsck` sin errores y los commits antiguos ya no están en el repositorio. `user.email` del repositorio apunta al noreply.
- **Resultado:** 825 tests pasan y 37 se saltan: los que van contra Odoo, que no estaba en marcha. No se ha probado contra Odoo, pero el contenido es idéntico byte a byte (mismo árbol).
- **Decisiones:** D-043 (cómo cambiar el correo y qué hacer con el worktree).
- **Errores y cómo se resolvieron:** filter-repo se negó a trabajar sin `--force` porque el repositorio «no parece un clon recién hecho» (tenía objetos sin empaquetar). Pau lo aprobó tras la explicación: había copia comprobada, ningún remoto y nada sin commit. El primer hash citado en esta bitácora (`a788b1e`) se actualizó al nuevo.
- **Qué he aprendido:** el correo *noreply* de GitHub; que reescribir el historial cambia todos los hashes aunque el contenido sea el mismo, y cómo demostrarlo comparando el árbol; qué es un `git bundle` y un mailmap. En `APRENDIZAJE.md`.
- **Tiempo invertido:** 8 min de uso real hasta escribir esta entrada (22:24–22:25 del 20 dic y 00:18–00:26 del 21), sacado de las horas de la conversación. Se quitó un hueco de 1 h 53 min sin actividad entre las comprobaciones y el «sigue».
- **Siguiente paso:** decidir qué se publica (por ejemplo, si `CLAUDE.md` sube tal cual), crear el repositorio en GitHub con la cuenta del noreply, añadir el remoto y hacer el primer push. La presentación (`presentacion/`, fuera de Git por `.git/info/exclude`) queda completa en la raíz del repositorio: ya tenía todo lo del worktree, más los audios `.ogg` y los scripts de grabación, y solo le faltaba `presentacion_rol_sin_videos.pptx`, que se copió (mismo SHA-256). La copia del worktree sobra y se puede borrar cuando Pau quiera. Las API keys de Odoo caducan el 22 de diciembre.

## 2026-11-24 · Demo 03 · Fases 4 y 5 (terminadas)
- **Qué hicimos:**
  - **Fase 4 · Lectura de Odoo:** `leer_llegadas` en el adaptador común, en solo lectura, con las horas de Odoo (UTC) pasadas a la de la tienda (Madrid, con horario de verano), la familia por categoría y el código de modelo por la referencia sin talla ni color. Se corrigieron con un script las fechas de `motodemo03`, que la primera carga escribió sin convertir (26 albaranes); la carga ya escribe en UTC. La evaluación de los 14 casos leyendo de Odoo da «todo lo esperado», y la PDA puede leer de Odoo (`PDA_FUENTE=odoo`).
  - **Fase 5 · Resumen y portfolio:** resumen del día con una plantilla, sin IA, en la pantalla de inicio de la PDA; ficha de la demo, propuesta de una página (primer nivel: una alerta de usuario de SAP Business One), guion del vídeo, la demo 03 en el README, logros e icono de la PDA. Cinco capturas: cuatro desde el móvil de Pau y una de Odoo.
- **Resultado:** 862 tests, 38 contra Odoo. En la pantalla de Odoo, la entrada del lunes sale ya a las 9:00, la hora de la tienda.
- **Decisiones:** D-041 (horas, código de modelo y PDA leyendo de Odoo) y D-042 (resumen sin IA y portfolio).
- **Errores y cómo se resolvieron:**
  - **Revisión de código de la Fase 4** (ningún crítico): dos plantillas con el mismo código de modelo se habrían mezclado, y con Odoo caído la PDA daba error en todas las pantallas. Ahora cada plantilla repetida usa su número, y la PDA sigue con lo último leído y lo avisa.
  - **Revisión de la Fase 5:** la frase del resumen encadenaba «y» con varios tipos a la vez, y con Odoo la familia habría salido como «moto / cascos». También se corrigió una frase de la ficha que mezclaba la prueba a mano en el móvil con el test automático.
  - **Tres cifras mal contadas en tests escritos por Claude** (el contador del miércoles, la reposición del lunes y el orden de las horas de un test de caché): los tests lo detectaron antes de dar nada por bueno.
  - **La PDA no cargaba en el móvil:** no estaba arrancada. Claude la arrancó en una pestaña de la terminal.
  - **Las capturas del móvil** llegaron con doble terminación (`.png.jpeg`) y destaparon un fallo: Safari pintaba de azul los botones − y +. Corregido en el CSS.
- **Qué he aprendido:** que Odoo guarda en UTC y enseña en la hora del usuario; qué es una operación idempotente; guardar datos un rato en memoria y seguir con lo último leído si la fuente falla; y que saber cuándo no hace falta la IA también es parte del trabajo. En `APRENDIZAJE.md`.
- **Tiempo invertido:** 54 min de uso real, de 18:32 a 19:26, sacado de las horas de la conversación (criterio acordado: sin huecos de inactividad; hoy no hubo ninguno de más de 20 min).
- **Siguiente paso:** grabar los vídeos de las tres demos; preguntar la lógica del algoritmo de las listas de la tienda; en enero, el recuento de la demo 02 como segundo módulo de la PDA. Las API keys de Odoo caducan el 22 de diciembre.

## 2026-11-22 · Demo 03 · Fases 1, 2 y 3 (terminadas)
- **Qué hicimos:**
  - **Fase 1 · Datos ficticios:** escenario escrito a mano con 43 variantes en 4 familias, historia desde septiembre y una semana de llegadas (16–20 nov) con los 12 casos y dos más; lo esperado (avisos, listas y contador) como examen de la Fase 2. CSV y carga real en `motodemo03`, con verificación «todo correcto».
  - **Cómo se hacen hoy las listas de bajada (Pau):** una lista al día por familia, cerrada a las 20:00 y bajada a la mañana siguiente de apertura; sábados abiertos y festivos. Pau confirmó por experiencia la hipótesis de Claude: un artículo nuevo nunca aparece en la lista, porque el algoritmo repone lo vendido (D-038).
  - **Fase 2 · Reglas sin IA:** disparador, avisos por modelo con contador y listas por día y familia con ese calendario. Evaluación desde CSV: 30 de 30 variantes, contador 6 de 6, 15 de 15 líneas y los 14 casos bien.
  - **Fase 3 · Web app de la PDA:** «Andén», con FastAPI, Jinja2, HTMX y SQLite, probada en el navegador con tamaño de móvil y en el móvil de Pau en la Wi-Fi de casa («va bien»).
- **Resultado:** 809 tests con Odoo en marcha (144 más que al empezar la tarde).
- **Decisiones:** D-037 a D-040 en `DECISIONES.md`. Pau decidió que una variante ya respondida que vuelve a avisar abre un aviso nuevo, y que una entrada de una variante pendiente suma sus unidades.
- **Errores y cómo se resolvieron:**
  - **Escenario:** la compra inicial dejaba a 0 la variante que tenía que quedar en −2 (los tests lo detectaron).
  - **Fecha de puesta en marcha:** la evaluación de la Fase 2 destapó que las compras de septiembre salían como avisos «nuevos». La herramienta solo avisa desde que se pone en marcha.
  - **Revisiones de código** (ninguna con fallos críticos): el disparador era cuadrático (más de un minuto y medio con 20.000 movimientos; ahora una sola pasada); dos entradas en el mismo segundo; dos móviles respondiendo a la vez; una hora con zona horaria y una cantidad gigantesca que daban error 500. Todo corregido con sus tests, más seguridad mínima en la app (CSRF, CSP y sin `/docs`).
  - **En el navegador** salieron tres fallos que los tests no veían: un choque de nombres en la plantilla de llegadas, la cabecera que no cabía y recargar tras un error.
  - **Prueba en el móvil:** no cargaba. La IP que Pau probaba (la 96) era la del móvil; la del ordenador es la 89. Y el firewall de Windows solo permitía Python en redes públicas: Pau puso la red como privada, permitió Python en privadas y desactivó las públicas.
- **Qué he aprendido:** cómo funciona una web app por dentro (petición, ruta, plantilla y respuesta), POST-redirect-GET, HTMX, SQLite con cabecera y líneas, CSRF, CSP, la IP de cada aparato y los perfiles de red de Windows. En `APRENDIZAJE.md`.
- **Tiempo invertido:** 1 h 15 min de uso real, confirmado por Pau. Sale de las horas de la conversación (de 17:36 a 22:08) quitando los dos huecos sin ninguna actividad: de 17:49 a 19:51 (el límite de uso) y de 20:48 a 22:02.
- **Siguiente paso:** plan de la Fase 4 de la demo 03 (adaptador de Odoo: entradas validadas, stock previo por variante y el tema de las fechas en UTC frente a la hora de la tienda). Las API keys de Odoo caducan el 22 de diciembre.

## 2026-11-22 · Demo 03 · Fase 0 (terminada)
- **Qué hicimos:**
  - Añadir a `CLAUDE.md` la demo 03 (aviso de llegadas para tienda) y la web app que simula una PDA, de la que la demo 03 es el primer módulo.
  - Comprobar qué trae Odoo 20 Community de serie (reglas de automatización, actividades, reglas de reabastecimiento, lotes de transferencias) y qué cubre la gestión de alertas de SAP Business One según la documentación pública.
  - Elegir la tecnología de la web app.
  - Crear la base `motodemo03` desde la copia limpia.
  - Escribir el modelo de la demo (avisos por modelo, respuestas de la tienda, franjas y listas de bajada) y `Articulo.familia` en el común, con los tests primero.
  - Renovar las seis API keys: lectura y carga en cada una de las tres bases. Pau desactivó el planificador en `motodemo03` y borró las claves viejas.
- **Resultado:** 48 tests nuevos y 606 en total, con Odoo en marcha. `probar_conexion.py` y la verificación de la carga de la demo 02 dan «todo correcto» con las claves nuevas. Cada clave funciona solo en su base y con su usuario: Odoo confirma que la de lectura no podría crear una recepción y la de carga sí.
- **Decisiones:** D-033 a D-036 en `DECISIONES.md`. La tecnología es FastAPI + Jinja2 + HTMX con SQLite, por instalar en la Fase 3. Las reglas por defecto las propuso Claude y quedaron aprobadas con el plan: variante nueva, devoluciones de cliente sin aviso, reapertura solo con las variantes nuevas y franjas de ejemplo.
- **Errores y cómo se resolvieron:**
  - Docker Desktop estaba cerrado: Claude lo abrió y arrancó los contenedores.
  - Una consulta a PostgreSQL se quedó colgada y pasó a segundo plano por cómo iban las comillas dentro de `sh -c`. Se resolvió pasando la consulta en un archivo.
  - La revisión de código del modelo no encontró nada crítico, pero sí dos fallos altos: un «lo pido» podía dejar una variante respondida sin cantidad, y responder con `model_copy` no volvía a comprobar el aviso. Se corrigieron con sus tests, junto con los medios (cantidades de formulario, franjas, variantes repetidas).
  - **API keys, 401 en todo.** En las líneas de `motodemo` del `.env` estaban la clave vieja y la nueva juntas. Las de `motodemo02` y `motodemo03` estaban pegadas, pero sin guardar. Claude lo localizó sin ver los valores, probando cada clave contra cada base. Dejó solo la nueva en las líneas de `motodemo` y Pau guardó el resto.
- **Qué he aprendido:** las bases copiadas comparten usuarios, pero cada una guarda sus propias claves. Al pegar una clave hay que sustituir la vieja, no añadirla, y guardar. Conceptos nuevos en `APRENDIZAJE.md`: alertas de SAP Business One, reglas de automatización y actividades de Odoo, reglas de reabastecimiento, duración de las claves, HTTP 401 y `model_copy`.
- **Tiempo invertido:** 2 h 12 min, de 15:18 a 17:30. Criterio acordado el 14 nov: desde el primer mensaje del día hasta el cierre, con las horas de la conversación. Dentro hay dos huecos sin mensajes, que se cuentan: de 15:51 a 16:43 (Pau en Odoo; las claves se crearon de 16:09 a 16:16) y de 16:44 a 17:18. Si no se contaran, serían unos 46 min de conversación.
- **Siguiente paso:** plan de la Fase 1 de la demo 03 (datos ficticios con familias, stock previo variado, artículos nuevos y entradas en varios días; en CSV y en `motodemo03`), pendiente de confirmar. Las API keys caducan el 22 de diciembre.

## 2026-11-18 · Demo 02 · Fase 5 (terminada)
- **Qué hicimos:**
  - Construir la pantalla de la demo 02 (`app.py`) con tres vistas: oficina (previsión, resumen, historial y hoja de recuento ciega para descargar), recuento desde el móvil y resultado con validación.
  - Escribir 27 tests de la pantalla sin navegador, con AppTest de Streamlit.
  - Probarla en el navegador, en escritorio y en móvil emulado, y sacar las capturas.
  - Pasar una revisión de código y corregir lo que encontró.
  - Escribir la ficha de la demo, el guion del vídeo y la propuesta de una página, y actualizar el README.
- **Resultado:**
  - Con el recuento de ejemplo, las tres hojas dan en pantalla los mismos veredictos que la evaluación.
  - Validar un recuento lo guarda en el registro y pasa a «Validado»; un recuento dudoso no se puede validar.
  - Sin pulsar los botones de IA no hay ninguna llamada ni coste.
  - Pasan 558 tests con Odoo en marcha.
- **Decisiones:** D-032 (pantalla de la demo 02).
- **Errores y cómo se resolvieron:**
  - Al cambiar de vista se perdía lo contado, porque Streamlit borra las casillas que no se dibujan. Lo destapó un test; se conservan reescribiendo esas claves en cada ejecución.
  - La revisión de código encontró cuatro fallos importantes, todos corregidos con su test: la hora del recuento era la de abrir el resultado; un recuento corregido no se podía volver a validar; con varias explicaciones quedaba marcada la primera; y la causa propuesta por la IA podía no aparecer en el desplegable.
  - Edge sin ventana no baja de 500 px de ancho y cortaba la captura de móvil: se sacó a 500 px. Las capturas simultáneas salían en blanco: se sacaron de una en una.
  - Docker Desktop estaba cerrado y los tests de Odoo se saltaban: se arrancó y se levantó Odoo con `--env-file .env`.
- **Qué he aprendido:** el estado de las casillas en Streamlit, el recuento ciego y que «la herramienta no elige» incluye no dejar nada marcado por defecto. Detalle en `APRENDIZAJE.md`.
- **Pendiente:**
  - Grabar los vídeos de las dos demos.
  - Medir el tiempo por hoja con hojas reales.
  - Confirmar el caso 4 con la oficina.
  - Crear las cuatro API keys nuevas antes del 3 de diciembre.
  - Decidir qué se publica en GitHub.
- **Tiempo invertido:** 20 min, de 22:50 a 23:10. Criterio de Pau: horas tomadas de la conversación.

## 2026-11-17 · Demo 02 · Fase 4 (terminada)
- **Qué hicimos:**
  - Añadir al adaptador común de Odoo la lectura del historial de movimientos de un almacén (`leer_negativos`), en solo lectura.
  - Cambiar el lector a `127.0.0.1` y dejar en el adaptador común las piezas que repetían el cargador y la verificación.
  - Permitir que la evaluación de la demo 02 lea de Odoo (`--fuente odoo`).
  - Escribir los tests con Odoo simulado y el test de equivalencia contra `motodemo02`.
  - Pasar una revisión de código y corregir lo que encontró.
- **Resultado:**
  - Odoo y los CSV coinciden campo a campo en artículos, stock y los 431 movimientos del periodo.
  - Las tres hojas dan el mismo resultado en los dos momentos, y la evaluación leyendo de Odoo da «todo lo esperado».
  - Pasan 530 tests con Odoo en marcha, en 14 segundos en lugar de los 65 de antes.
- **Decisiones:** D-031 (adaptador de Odoo de la demo 02).
- **Errores y cómo se resolvieron:** la revisión de código encontró que un pedido pendiente anterior a la fecha de corte se habría perdido, que una devolución a proveedor se descartaba en silencio y que una compra por cajas habría contado mal. Ahora se lee lo pendiente siempre, hay un tipo de movimiento para la devolución a proveedor y la lectura se detiene con un aviso ante lo que no puede traducir sin riesgo. Además, las consultas se acotaron al almacén y al periodo.
- **Qué he aprendido:** el tipo de movimiento en Odoo se deduce de las ubicaciones; una exportación de un periodo tiene que traer igualmente lo pendiente; ante un dato que no se puede traducir bien, es mejor parar que dar una cifra falsa.
- **Pendiente:** confirmar el caso 4 con la oficina; crear las cuatro API keys nuevas antes del 3 de diciembre.
- **Tiempo invertido:** 12 min, de 21:52 a 22:03. Criterio de Pau: horas tomadas de la conversación.
- **Siguiente paso:** Fase 5: pantalla de oficina, recuento desde el móvil, ficha, capturas, guion del vídeo, propuesta y logros.

## 2026-11-17 · Demo 02 · Fase 3 (terminada)
- **Qué hicimos:**
  - Validar Pau las gravedades de la Fase 2 y aprobar el plan de la IA, con el catálogo de causas y el resumen sin IA.
  - Mover los controles de la IA de la demo 01 a `comun/controles_ia.py`; la demo 01 no cambia.
  - Escribir el resumen por plantilla, el catálogo de causas, la ficha que se le da a la IA, las hipótesis y la clasificación de la nota, con sus controles. Guardar la causa confirmada en el registro de recuentos.
  - Escribir los casos de evaluación: 10 de hipótesis y 20 notas para ajustar; 8 y 10 reservados.
  - Ajustar el prompt de hipótesis en tres versiones con los casos de ajuste; pasar los reservados una sola vez; comparar con Groq.
- **Resultado:**
  - **Reservados con Claude Haiku 5.5:** la causa real entre las 2 primeras en 12 de 15 pasadas deducibles; ninguna confianza alta en las 9 indeducibles; 30 de 30 notas bien clasificadas.
  - Ninguna cita inventada llegó a la persona.
  - 0,0003 $ por llamada; 0,18 $ todas las evaluaciones de hoy.
  - Pasan 482 tests sin conexión.
- **Decisiones:** D-030 (IA de la demo 02 y resumen sin IA). Prompts P-005 y P-006 y la comparación con Groq, en `PROMPTS.md`.
- **Errores y cómo se resolvieron:**
  - Con el primer prompt, 0 aciertos: el modelo citaba frases enteras de la ficha y los controles quitaban sus hipótesis. Se arregló dándole la lista exacta de lo que puede citar y explicando qué significa que lo contado supere al ERP.
  - El modelo evitaba la devolución cuando las reglas ya habían atribuido una unidad a esa causa. El prompt v3 lo presenta como pista.
  - **La revisión de código encontró dos agujeros en los controles:** una referencia inventada dentro de la frase pasaba, y el control de cifras aceptaba números de las fechas. Corregidos con sus tests. Además, los casos reservados eran casi copias de los de ajuste: se añadieron dos con otra estructura y se dejó constancia del límite.
  - Groq no consigue respetar el esquema en las notas (HTTP 400) y topó con el límite de su capa gratuita.
- **Qué he aprendido:** no todo lo que pide «resumir» necesita IA; los controles tienen que fallar cerrados; cuando el modelo falla, hay que mirar su respuesta en bruto; unos casos reservados que son copias de los de ajuste no prueban mucho.
- **Pendiente:** confirmar el caso 4 con la oficina; crear las cuatro API keys nuevas antes del 3 de diciembre.
- **Tiempo invertido:** 102 min en total el 17 de noviembre (Fases 2 y 3), de 18:52 a 20:33. Criterio de Pau: horas tomadas de la conversación. Incluye unos 20 minutos de espera mientras corrían las evaluaciones.
- **Siguiente paso:** Fase 4: adaptador de Odoo para la demo 02, con el test de equivalencia frente al CSV.

## 2026-11-17 · Demo 02 · Fase 2 (terminada)
- **Qué hicimos:**
  - Escribir primero los tests con el veredicto que Pau validó para cada línea de las tres hojas, y comprobar que fallaban.
  - Escribir las reglas, sin IA: punto de partida e historial, previsión antes de contar, veredicto después, variantes cruzadas, hoja de recuento ciega y registro de recuentos validados.
  - Añadir al recuento ficticio las otras tallas y colores que pide contar la hoja de recuento.
  - Escribir la evaluación de las tres hojas contra `casos/esperados.json`.
  - Pasar una revisión de código y corregir lo que encontró.
- **Resultado:** las 16 líneas dan exactamente lo esperado, sin ningún documento ni variante inventados. Explicados antes del recuento: 8 de 15; después: 9 de 15. Pasan 424 tests sin conexión. Al estropear a propósito nueve reglas, los tests detectan las nueve.
- **Decisiones:** D-029 (reglas de la conciliación). Las gravedades las propuso Claude y Pau las validó.
- **Errores y cómo se resolvieron:**
  - La revisión de código encontró dos fallos importantes en las variantes cruzadas: unas mismas unidades de más podían explicar dos cosas a la vez, y cuando dos artículos las pedían se las quedaba el primero por orden alfabético. Ahora un cruce solo se adjudica si no hay duda; si la hay, se avisa a los dos.
  - También encontró que la corrección del ERP tras validar un recuento se habría sumado dos veces en la siguiente revisión, y cinco riesgos menores (avisos que faltaban, líneas contadas que se perdían, mayúsculas en la zona, códigos repetidos, tope de pendientes). Todos corregidos con su test.
  - Un test nuevo fallaba porque estaba mal planteado (había 331 combinaciones que sumaban lo mismo); se rehízo para que midiera lo que decía.
- **Qué he aprendido:** la diferencia entre una explicación con documento y un patrón que hay que confirmar; que la herramienta tiene que negarse a elegir cuando dos causas cuadran igual; el recuento ciego; y que un test diseñado a la vez que la regla solo prueba que la regla hace lo previsto.
- **Pendiente:** confirmar si la oficina conoce una devolución antes de registrarla (caso 4); crear las cuatro API keys nuevas antes del 3 de diciembre.
- **Tiempo invertido:** contado en la entrada de la Fase 3, que es de la misma sesión.
- **Siguiente paso:** Fase 3: IA para las hipótesis de lo «sin explicar», el resumen para la oficina y la causa, con casos reservados.

## 2026-11-15 · Demo 02 · Fase 1 (terminada)
- **Qué hicimos:**
  - Crear la base `motodemo02` en los mismos contenedores, desde la copia limpia.
  - Probar en ella lo que faltaba: una entrega sin stock deja el stock en negativo sin avisar, la fecha de un albarán validado se puede cambiar y el usuario de carga no puede crear tipos de operación.
  - Escribir el escenario ficticio: 8 meses, 27 variantes, 98 documentos y 432 movimientos, con los 12 casos de evaluación y uno más.
  - Exportarlo a CSV y leerlo de vuelta con el adaptador.
  - Escribir la carga en Odoo y su verificación, y ensayarlas dos veces contra `motodemo02`.
- **Resultado:** pasan 357 tests con Odoo en marcha (335 sin conexión: los 210 de la demo 01 y 125 de la demo 02). La carga real en `motodemo02` tarda 47 segundos y la verificación da «todo correcto»: artículos, pedidos, 422 movimientos con su tipo y su fecha, pendientes, 68 ventas por canal y stock, negativos incluidos.
- **Decisiones:** D-026 (base aparte y pruebas técnicas), D-027 (el planificador de Odoo y la demo 01) y D-028 (diseño del generador). Pau confirmó que la exportación de su ERP distingue el canal de las salidas.
- **Errores y cómo se resolvieron:**
  - Con Odoo en marcha fallaban 2 tests de equivalencia de la demo 01: la tarea diaria de planificación rellenó una línea que el generador deja a 0. No era un fallo del código. A petición de Pau se volvió a poner a 0 y pasan los 356 tests; después Pau desactivó la tarea en las dos bases (D-027).
  - Los dos tipos de operación de canal quedaron creados como recepción en lugar de entrega. El cargador no lo detectaba; ahora lo rechaza, con su test. Se corrigieron con el usuario de carga antes de cargar.
  - Pau no podía entrar en `motodemo02`: el navegador rellenaba su correo personal en lugar del usuario de Odoo. La contraseña es la misma en las dos bases, porque la nueva es una copia.
  - El primer ensayo de la carga iba a tardar más de 20 minutos. Cada llamada a `localhost` costaba 2 segundos; con `127.0.0.1` la carga tarda 45 segundos.
  - Odoo devuelve el prefijo del tipo de operación entero (`WH/OUT/`), no `OUT`: la carga lo reconoce por el último tramo.
  - La herramienta no dejó borrar un archivo temporal dentro del contenedor de la base de datos; quedan 5 MB que desaparecen al recrearlo.
  - La revisión de código encontró que, al admitir la segunda base, el cargador de la demo 01 podía escribir en la de la demo 02. Ahora cada cargador solo admite la suya. También: aviso claro si la carga falla a medias, cantidades sin perder decimales y una verificación más estricta. Cada arreglo, con su test.
- **Qué he aprendido:** lo que hace el sistema por su cuenta (una tarea planificada) también cambia los datos; antes de dar por lenta una herramienta hay que medir dónde se va el tiempo; un permiso que parece de sobra (crear tipos de operación) puede exigir ser administrador.
- **Pendiente:** confirmar si la oficina conoce una devolución antes de registrarla (caso 4); crear las cuatro API keys nuevas antes del 3 de diciembre.
- **Tiempo invertido:** 112 min, de 17:31 a 19:22. Criterio de Pau: horas tomadas de la conversación. Incluye unos 10 minutos de espera por el primer ensayo de la carga y el rato de Pau en Odoo desactivando la tarea de planificación.
- **Siguiente paso:** Fase 2: reglas de la conciliación con los CSV, sin IA.

## 2026-11-14 · Demo 02 · Fase 0 (terminada) y cierre de la demo de la PDA
- **Qué hicimos:**
  - Cancelar la demo de la PDA: el 13 de noviembre Pau comprobó en el trabajo que la PDA del ERP ya permite codificar productos.
  - Definir la nueva demo 02, conciliación de stock negativo, y sustituir la sección de `CLAUDE.md`.
  - Comprobar en el Odoo local, sin escribir nada, cómo representar salidas por canal, traspasos, devoluciones y stock negativo.
  - Ampliar el modelo común con el movimiento de stock, la hoja de negativos y el recuento, escribiendo antes los tests.
  - Crear la carpeta de la demo con su ficha, marcada «en construcción».
- **Resultado:** pasan 236 tests sin conexión: los 210 de la demo 01 y 26 nuevos del modelo. No se instaló nada.
- **Decisiones:** D-022 (demo de la PDA cancelada), D-023 (cómo representar el caso en Odoo), D-024 (respuestas de Pau y reglas acordadas) y D-025 (ampliación del modelo común).
- **Errores y cómo se resolvieron:**
  - Pau describió la hoja con «stock teórico» y «stock actual»; solo existe el actual. Corregido en `CLAUDE.md` antes de escribir el modelo.
  - El caso 5 no encajaba con zonas de un solo almacén. Pau aclaró que los traspasos son con almacenes de franquicias, y el caso quedó como material recibido de una franquicia sin traspaso registrado.
  - La revisión de código encontró que una cantidad «no es un número», como la de una celda en blanco, pasaba la validación y habría estropeado cualquier suma. Ahora se rechaza, igual que las fechas con zona horaria y los códigos vacíos. Cada arreglo, con su test.
- **Qué he aprendido:** antes de diseñar una demo hay que mirar si el sistema real ya lo resuelve; un negativo suele ser una salida registrada antes que su entrada; sumar movimientos solo sirve si se parte de una cifra conocida.
- **Pendiente:** confirmar si la exportación del ERP distingue el canal de las salidas; renovar las API keys de Odoo antes del 3 de diciembre.
- **Tiempo invertido:** 20 min, de 20:08 a 20:27. Criterio de Pau: horas tomadas de la conversación. No cuenta la comprobación de la PDA en el trabajo, el 13 de noviembre.
- **Siguiente paso:** Fase 1 de la demo 02: base de datos de Odoo aparte, claves nuevas, datos ficticios con historial fechado, 3 hojas de negativos y recuentos.

## 2026-11-12 · Demo de la PDA · Fase 0 (cancelada después, D-022)
- **Qué hicimos:** añadir a `CLAUDE.md` la demo de codificación de material nuevo desde la PDA; comprobar en el Odoo local qué trae de serie (código de barras único, casilla «Ventas», app de códigos de barras solo en Enterprise); comprobar qué modelos leen imágenes y a qué precio; comparar Streamlit y FastAPI para la pantalla de la PDA.
- **Resultado:** plan presentado y a la espera de confirmación. Sin código ni instalaciones.
- **Decisiones:** D-019 (supuestos, superada por D-022), D-020 (qué trae Odoo para codificar) y D-021 (modelo para leer la etiqueta), conservadas como referencia.
- **Errores y cómo se resolvieron:** la fase comprobó Odoo, pero no lo que ya hacía la PDA del ERP real. Pau lo comprobó al día siguiente y la demo se canceló antes de escribir código.
- **Qué he aprendido:** en Odoo, la unicidad del código de barras la comprueba el código y no la base de datos; lo que marca que un artículo no se vende es una casilla, no la falta de precio; las API keys caducan y no se prorrogan.
- **Tiempo invertido:** 7 min, de 19:21 a 19:28. Criterio de Pau: horas tomadas de la conversación (indicado el 14 de noviembre). No incluye la lectura posterior de la respuesta.
- **Siguiente paso:** sustituida por la demo 02 de conciliación de stock negativo.

## 2026-11-11 · Demo 01 · Fase 5 (terminada)
- **Qué hicimos:** instalar Streamlit; escribir la tabla de la cadena por variante con semáforo, el registro local de decisiones y la pantalla; probarla sin navegador; sacar capturas de los casos 2, 13 y 15; escribir la ficha de la demo, el borrador de propuesta de mejora y el guion del vídeo; revisar Pau los textos con IA en la pantalla.
- **Resultado:** la demo 01 funciona de principio a fin como prototipo: CSV u Odoo en solo lectura, albaranes de ejemplo o leídos con IA, tabla de la cadena, avisos con explicación y registro de decisiones. Pasan 210 tests sin conexión, 23 de ellos de la pantalla, incluido registrar una decisión.
- **Decisiones:** D-018 en `DECISIONES.md`, sobre cuándo se pregunta al proveedor.
- **Errores y cómo se resolvieron:**
  - En una captura de Pau, filas sin comparar salían en verde y un pedido que no casaba con la entrada se avisaba como «no encontrado». Ahora lo no comparado sale en gris, la pantalla propone el pedido de la entrada y avisa si se elige otro.
  - El servidor de la pantalla seguía usando código antiguo tras un cambio: hay que reiniciarlo después de cambiar el código.
  - Las capturas sin ventana salían vacías al reutilizar el perfil del navegador: se usa uno nuevo para cada captura.
  - Al revisar los casos 11 y 13 con IA, las preguntas al proveedor no servían: ahora solo se pregunta cuando sus documentos no cuadran con lo pedido (D-018).
  - La revisión de código encontró que lo pedido a la IA se guardaba con claves demasiado simples: otro albarán con el mismo número, o cambiar de CSV a Odoo, podía reutilizar una redacción o un emparejamiento ajenos. Ahora la clave es una huella del contenido. También: un fallo de la IA ya no se repaga en cada clic, no se redacta sin albarán, los archivos subidos tienen errores claros y un límite de tamaño, y una línea estropeada del registro ya no rompe la pantalla. Cada arreglo, con su test.
- **Qué he aprendido:** el verde tiene que significar «comprobado y correcto»; lo que no se ha comparado debe verse distinto.
- **Pendiente:** grabar el vídeo con `docs/guion_video.md`; dar, si se quiere, las cifras orientativas de la propuesta (ahora `[MÉTRICA?]`); decidir antes de publicar en GitHub si `CLAUDE.md` y el correo de los commits pueden ser públicos.
- **Tiempo invertido:** 32 min, de 19:05 a 19:37, confirmado por Pau. Mismo criterio: horas tomadas de la conversación.
- **Siguiente paso:** cierre de la demo 01: vídeo y publicación del portfolio.

## 2026-11-11 · Demo 01 · Fase 4 (terminada)
- **Qué hicimos:** comprobar que la clave de lectura llega a los 15 modelos necesarios; probar Pau si cambiar una cantidad en pantalla marca la línea como recogida; escribir el adaptador de Odoo de solo lectura; reconstruir el stock de antes con el historial de movimientos; restaurar la copia limpia, recargar y pasar el test de equivalencia.
- **Resultado:** leer de Odoo da lo mismo que leer los CSV, y los 16 casos dan el mismo resultado; pasan los 22 tests de equivalencia contra Odoo y 170 tests sin conexión. Desde hoy se puede decir «probado con Odoo 20 Community» para la lectura de datos y las reglas.
- **Decisiones:** D-015 a D-017 en `DECISIONES.md`.
- **Errores y cómo se resolvieron:**
  - Docker y Odoo estaban apagados: se arrancaron.
  - El criterio previsto para distinguir entradas (`picked`) no sirve, porque Odoo no lo marca al editar una cantidad: se cambió a «toda recepción es entrada; la persona elige» (D-015).
  - El test de equivalencia fallaba al ordenar objetos que Python no sabe comparar: se comparan por su JSON.
  - La revisión de código no encontró forma de escribir en Odoo ni fugas de la clave, pero sí fallos que solo aparecerían en un Odoo real: lo archivado, las líneas de sección, la referencia de proveedor en la plantilla, recepciones de varios pedidos y la hora exacta en el stock de antes. Corregidos, cada uno con su test (ver D-017). Al leer lo archivado aparecieron ubicaciones archivadas de Odoo en la lista; ahora solo se listan las activas.
- **Qué he aprendido:** Odoo no distingue una recepción contada de una copiada del pedido; es el mismo riesgo que en SAP Business One, y la razón de ser de la demo.
- **A tener en cuenta:** la restauración borró la recepción a mano de `PC-DEMO-008`; Odoo vuelve a coincidir con los CSV. Las API keys de Odoo caducan el 2026-12-03.
- **Tiempo invertido:** 33 min, de 18:28 a 19:01, confirmado por Pau. Mismo criterio: horas tomadas de la conversación.
- **Siguiente paso:** plan de la Fase 5 (interfaz Streamlit y material de portfolio), pendiente de confirmar. Pendiente de Pau: revisar los textos de la redacción.

## 2026-11-10 · Demo 01 · Fase 3 (terminada)
- **Qué hicimos:** escribir el cliente de LLM intercambiable (Groq y Anthropic); crear 19 albaranes ficticios en texto y PDF, 4 de ellos reservados; programar la extracción, el emparejamiento y la redacción con IA, cada uno rodeado de reglas; evaluar con Groq y con Claude Haiku 5.5; elegir Haiku 5.5 por defecto.
- **Resultado:** con los dos proveedores, 0 discrepancias perdidas y 0 datos inventados en 84 albaranes cada uno. En los reservados, Haiku dio 0 falsos avisos y Groq 3. Pasan 155 tests. Coste total de las evaluaciones: unos 0,12 $.
- **Decisiones:** D-013 y D-014 en `DECISIONES.md`; historia de los prompts en `PROMPTS.md`.
- **Errores y cómo se resolvieron:**
  - La clave de Groq no llegaba a `.env` porque el Bloc de notas tenía cambios sin guardar, igual que en la Fase 0.
  - El cliente no reintentaba si Groq cortaba la conexión: ahora lo hace, con test.
  - La extracción confundía «no aparece» con «ilegible»: se corrigió en el prompt v2.
  - La redacción atribuyó un dato al documento equivocado y luego afirmó algo falso sobre el caso 8; hicieron falta tres ajustes, uno más de los previstos.
  - Los modelos Llama de Groq ya no estaban disponibles; se usó `gpt-oss-120b`.
  - La revisión de código no encontró fallos graves. De sus avisos medios, se corrigieron dos: la evaluación ahora sigue aunque una respuesta sea inservible y termina con error si hubo fallos, y el coste se marca como mínimo. También se acotó la espera entre reintentos. Queda documentado como límite que la cantidad se comprueba en todo el albarán y no línea a línea.
- **Qué he aprendido:** en almacén, que un texto atribuya un dato al documento equivocado es tan grave como perder la discrepancia. Conceptos nuevos en `APRENDIZAJE.md`.
- **Pendiente de Pau:** revisar los textos de la redacción v4, y decidir si se pregunta al proveedor cuando albarán y pedido coinciden y la entrada no (caso 11).
- **Tiempo invertido:** 1 h 12 min, de 19:10 a 20:22, confirmado por Pau. Mismo criterio: horas tomadas de la conversación.
- **Siguiente paso:** plan de la Fase 4 (adaptador de Odoo), pendiente de confirmar; antes, recargar Odoo desde la copia limpia para el test de equivalencia.

## 2026-11-10 · Demo 01 · Fase 2 (terminada)
- **Qué hicimos:** renombrar la carpeta de la demo; ampliar el modelo común (`modelo`, `Ubicacion` y `DatosErp`); escribir el adaptador CSV, las reglas de la cadena y la evaluación; preparar los 16 casos con su albarán estructurado; revisar Pau los resultados esperados.
- **Resultado:** en los 16 casos se esperan 19 discrepancias y las 19 se detectan, sin falsos avisos. Pasan 74 tests. Al estropear las reglas a propósito, los tests detectaron todos los cambios. Coste: 0 €, porque no hay IA.
- **Decisiones:** D-010 a D-012 en `DECISIONES.md`. Pau cambió la cantidad de menos en el albarán a aviso.
- **Errores y cómo se resolvieron:**
  - Una cantidad dudosa del albarán salía como «línea sobrante» al compararla con la entrada: corregido con test.
  - La revisión de código encontró cuatro fallos que los casos no cubrían: una cantidad dudosa tapaba un color distinto; el stock de los estantes no se veía; se callaba si no aparecía el pedido de la entrada; y una referencia y un EAN contradictorios se resolvían en silencio. Corregidos, cada uno con su test.
- **Qué he aprendido:** que el albarán traiga menos de lo pedido merece un aviso aunque se registre bien. Conceptos nuevos en `APRENDIZAJE.md`.
- **Sin probar todavía:** las reglas con datos leídos de Odoo (Fase 4) y el stock de antes de una entrada ya contabilizada en Odoo, que hoy sale de `stock_inicial.csv`.
- **Tiempo invertido:** 21 min, de 18:48 a 19:09, confirmado por Pau. Mismo criterio: desde el primer mensaje del día; horas tomadas de la conversación.
- **Siguiente paso:** plan de la Fase 3 (IA), pendiente de confirmar. Quedan 9 días para el hito del 19 de noviembre.

## 2026-11-04 · Demo 01 · Fase 1 (terminada)
- **Qué hicimos:** guardar y probar una copia de la base limpia; escribir el modelo común y el catálogo ficticio (3 proveedores, 8 modelos, 32 variantes, 8 pedidos y 8 entradas); cargarlo en Odoo; exportarlo a CSV; verificar Odoo contra el catálogo con la clave de lectura; hacer Pau una recepción a mano de `PC-DEMO-008`; anotar qué trae Odoo de serie.
- **Resultado:** la verificación salió correcta en todas las comprobaciones antes de la recepción a mano, y pasan 30 tests. Repetida después, con detección de duplicados, la única diferencia es el stock de `PAN-L-GRI` (+5) y `PAN-M-GRI` (+3), lo esperado por esa recepción. Odoo rechazó a la clave de lectura modificar pedidos y recepciones, y borrar un pedido.
- **Decisiones:** D-006 a D-009 en `DECISIONES.md`.
- **Errores y cómo se resolvieron:**
  - `carga` no pudo crear el segundo almacén, porque eso modifica grupos de permisos: lo creó Pau como administrador (D-008).
  - Al crearlo, nombre y código quedaron cruzados: se corrigió por API con `carga`.
  - La recepción del caso 11 quedaba en borrador, porque Odoo no confirma un movimiento con demanda 0: se le dio como demanda la cantidad registrada.
  - El verificador daba fallo al borrar una recepción contabilizada, por una regla de negocio y no por permisos: se cambió por `has_access` (D-009).
  - La revisión de código detectó que el verificador comparaba conjuntos, así que un dato duplicado en Odoo habría pasado como correcto: ahora cuenta repeticiones, con test. También se amplió un test de stock que no cubría los borradores.
- **Qué he aprendido:** en mi recepción, Odoo solo me avisó de la línea que cambié; la que no toqué pasó sin aviso. Conceptos nuevos en `APRENDIZAJE.md`.
- **Sin probar todavía:** si editar una línea en pantalla cambia `picked`; facturar; que el almacén del pedido en Odoo coincida con el del CSV, porque el verificador aún no lo compara.
- **A tener en cuenta:** tras la recepción a mano, Odoo ya no coincide con los CSV en `PC-DEMO-008` ni en el stock de `PAN-M-GRI` y `PAN-L-GRI`. Para el test de equivalencia de la Fase 4 hay que recargar desde la copia limpia.
- **Tiempo invertido:** 1 h 15 min, de 19:29 a 20:44, confirmado por Pau. Mismo criterio que el 3 nov: desde el primer mensaje del día; horas tomadas de la conversación.
- **Siguiente paso:** plan de la Fase 2 (reglas de la cadena con CSV), pendiente de confirmar; antes, decidir si se renombra `01_verificacion_entradas`.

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
- **Qué hicimos:** copiar `CLAUDE.md` a la raíz; revisar el plan y sus riesgos; comprobar los requisitos del equipo; crear el esqueleto del repositorio y el primer commit (`8368601`; era `a788b1e` antes de cambiar el correo de autor el 21 dic, D-043); preparar el plan de la Fase 0, pendiente de confirmar. Todavía no se ha instalado nada.
- **Requisitos comprobados:** Windows 11 Home (build 26200), 15,8 GB de RAM, 247 GB libres en C:, Git 2.54 y Python 3.14.6. Faltan WSL2 y Docker Desktop.
- **Decisiones:** ninguna técnica cerrada. Propuestas pendientes de confirmar: imagen `odoo:20.0-20261015`, `postgres:16` y dos usuarios de Odoo (carga y solo lectura).
- **Errores y cómo se resolvieron:** Windows indica `VirtualizationFirmwareEnabled = False`, pero es engañoso con un hipervisor activo: `HypervisorPresent = True` y la seguridad basada en virtualización está en ejecución, así que la virtualización funciona. Falta confirmarlo al instalar WSL2.
- **Qué he aprendido:** Odoo 20 pide PostgreSQL 16 o superior, aunque el ejemplo de Docker Hub usa `postgres:15`. Las API keys de Odoo heredan los permisos del usuario. Corregido el 3 nov: se decía que duraban como máximo tres meses, pero la pantalla solo ofrece 1 día o 1 mes.
- **Tiempo invertido:** 5 min, indicado por Pau (enviar el mensaje y leer la respuesta).
- **Siguiente paso:** decidir la carpeta definitiva del repositorio, confirmar el plan e instalar WSL2 y Docker Desktop.
