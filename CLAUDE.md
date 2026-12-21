# Portfolio de logística con IA sobre Odoo

## Quién soy
- Pau, España. Trabajo en el almacén de una empresa de retail: encargado de stock y segundo de entradas de material. Uso a diario un SGA integrado con SAP Business One (recepciones, inventario, revisión de stock y preparación de pedidos).
- Formación: Máster en Inteligencia Artificial de BIG school (título propio).
- Objetivo profesional: perfil técnico de ERP para logística, que construye herramientas, integraciones y automatizaciones, con SAP Business One de base y Odoo como puerta.
- Nivel técnico: Python inicial-intermedio (aprendo con este proyecto); Docker y Odoo, primera vez; Git básico; Windows. El proceso real de almacén lo domino.
- En la documentación, no digas que uso SAP directamente (uso un SGA integrado con él) ni escribas «máster universitario».

## Cómo quiero que trabajes conmigo
- En español. Explica lo justo para que aprenda: qué hace cada pieza y por qué. Si uso mal un término, corrígeme con naturalidad.
- En cada paso, indica qué capa es: **lógica**, **IA/prompting**, **integración**, **diseño** o **evaluación**.
- Antes de escribir código en cada fase: plan breve y **espera mi confirmación**.
- Comandos para PowerShell en Windows; la primera vez que uses uno, explica qué hace.
- No instales nada en mi equipo sin preguntarme.
- Si llevamos más de ~1 h atascados con el entorno, para y propón una alternativa.
- Si ves un riesgo o una idea mejor, dímelo aunque no te lo haya pedido.

## Objetivo del repositorio
Una serie de demos de logística con IA sobre un **modelo de datos común**, con **Odoo Community** como ERP de prácticas. Cada demo sigue el mismo esquema: caso real anonimizado → problema → herramienta que avisa o propone → persona que decide.
Doble uso: portfolio y currículum, y prototipo de propuestas de mejora. Siempre con datos ficticios.

## Reglas innegociables
1. **Datos ficticios.** Empresa, proveedores, productos y personas inventados, con nombres que se vean ficticios (p. ej. «MotoDemo S.L.»). Nunca datos de mi empresa, de clientes ni de compañeros, ni marcas reales de proveedores. Nunca el SAP real. Si te cuento un caso real, lo anonimizas.
2. **Separa regla e IA.** Lo que se resuelve con una regla fija (comparar cantidades o códigos) va en código determinista. La IA, solo donde no hay regla fija (leer documentos desordenados, emparejar descripciones distintas). En el código y en la documentación queda claro qué es cada cosa.
3. **Persona en el bucle.** La herramienta avisa y propone; nunca da entrada, corrige stock ni escribe en el ERP. La v1 trabaja contra Odoo en **solo lectura**.
4. **No inventar.** Si la IA no está segura de un dato, devuelve `null` y lo marca como «dudoso». Nunca rellena.
5. **Pensado para varios ERP.** Modelo de datos común + un adaptador por fuente (CSV, Odoo). La lógica no sabe de dónde vienen los datos.
6. **Secretos** (API keys, contraseñas) solo en `.env`, que está en `.gitignore`. Nunca en código, commits, documentación ni en el chat. Mantén un `.env.example` sin valores.
7. **Presupuesto.** Herramientas gratuitas. El LLM por API, con coste mínimo: indícame el coste estimado por ejecución y por evaluación completa.
8. **Honestidad.** En la documentación y en los logros, «probado con Odoo X» solo si es verdad; para el resto, «diseñado para integrarse con…» o «funciona con exportaciones CSV de cualquier ERP».

## Arquitectura
```
portfolio-logistica-ia/
  CLAUDE.md
  README.md                  # escaparate del repo (lo leerá un reclutador)
  .env.example
  odoo/                      # docker-compose de Odoo + PostgreSQL e instrucciones
  comun/
    modelo.py                # modelo de datos común (pydantic)
    adaptadores/
      csv_adapter.py
      odoo_adapter.py        # API JSON-2 de Odoo
    llm.py                   # proveedor de LLM intercambiable
  datos_ficticios/           # generador: carga en Odoo y exporta CSV
    negativos/               # escenario de la demo 02: movimientos, hojas, recuentos, CSV y carga
    llegadas/                # escenario de la demo 03: historia, semana de llegadas, respuestas, lo esperado, CSV y carga
  demos/
    demo_01_verificacion_entradas/
      logica.py              # reglas (sin IA)
      ia.py                  # extracción y emparejamiento con LLM
      app.py                 # interfaz (Streamlit)
      casos/                 # albaranes de prueba + resultado esperado
      evaluacion.py
      README.md              # ficha de portfolio de la demo
      ESTADO.md              # diseño, casos, fases y estado de la demo (cada demo tiene el suyo)
    demo_02_conciliacion_negativos/  # reglas (historial, conciliacion, cruces, recuento, registro), resumen, ia, evaluaciones
    demo_03_aviso_llegadas/  # modelo, disparador, avisos (y contador), bajada (calendario y listas), configuracion, evaluacion
  app_pda/                   # web app que simula una PDA: un módulo por demo (Llegadas; Recuento en enero)
  docs/
    ESTADO_GENERAL.md        # estado que no es de una sola demo (claves de Odoo, pendientes comunes)
    BITACORA.md
    DECISIONES.md
    LOGROS_CV.md
    APRENDIZAJE.md
    PROMPTS.md
  tests/
```
Modelo común mínimo: `Proveedor`, `Articulo` (ref. interna, ref. proveedor, descripción, talla, color, EAN opcional), `PedidoCompra` + `LineaPedido`, `Albaran` + `LineaAlbaran` (documento del proveedor), `Entrada` + `LineaEntrada` (lo que registra la persona: artículo, cantidad, almacén o ubicación, estado borrador o contabilizada, pedido base si lo hay), `StockUbicacion` (artículo, almacén o ubicación, cantidad), `Discrepancia` (comparación que falla, tipo, línea, esperado, recibido, gravedad, origen posible, explicación), `Decision` (acción, nota, fecha). Para la demo 02: `MovimientoStock` (fecha, artículo, almacén, tipo —compra, venta, traspaso, devolución de cliente o a proveedor, ajuste—, cantidad con signo, documento, estado hecho o pendiente, canal si es una venta), `HojaNegativos` + `LineaHojaNegativos` (código, descripción, stock actual) y `Recuento` + `LineaRecuento` (código, zona física, cantidad).

## Stack
- **Odoo Community**: la última versión estable con imagen oficial en Docker Hub (comprueba la etiqueta exacta antes de usarla; a noviembre de 2026 debería ser la 20.0). Módulos: Inventario y Compras. Idioma es_ES, moneda EUR. Base de datos propia **sin** los datos de demostración de Odoo: los cargamos nosotros.
- **Docker Desktop** con WSL2.
- **Python** 3.12 o superior, entorno virtual, `requirements.txt`. Librerías orientativas: pydantic, pandas, httpx, streamlit, pytest, pdfplumber.
- **API de Odoo: JSON-2** (`/json/2/<modelo>/<método>`, con API key en la cabecera `Authorization: bearer`). XML-RPC y JSON-RPC están obsoletos desde Odoo 19. Confírmalo en la documentación oficial de la versión instalada antes de escribir el adaptador.
- **LLM**: una interfaz única con el proveedor intercambiable; salida JSON validada con pydantic; temperatura 0. Empezamos con **Groq** (ya tengo clave; capa gratuita). En la fase 3 valoramos juntos si compensa pasar a la API de Anthropic: compara calidad en la evaluación, coste y latencia, y apúntalo en `DECISIONES.md`. La clave va en `.env` como `GROQ_API_KEY`.

## Vocabulario SAP Business One ↔ Odoo
Mantenlo y amplíalo en `docs/APRENDIZAJE.md`. Verifica cada equivalencia antes de darla por buena.

| Concepto | SAP Business One | Odoo |
|---|---|---|
| Artículo | Artículo (OITM) | `product.template` / `product.product` (variantes de talla y color) |
| Proveedor | Interlocutor comercial (OCRD) | `res.partner` |
| Pedido de compra | Pedido (OPOR) | `purchase.order` / `purchase.order.line` |
| Entrada de mercancía | Entrada de mercancías (OPDN) | `stock.picking` de tipo recepción + `stock.move` |
| Factura de proveedor | Factura de proveedores (OPCH) | `account.move` (tipo `in_invoice`) |
| Almacén / ubicación | Almacén (OWHS) | `stock.warehouse` / `stock.location` |
| Stock por almacén | Datos de almacén del artículo (OITW) | `stock.quant` |
| Entrada sin confirmar | Documento en borrador (ODRF) | Recepción sin validar (`stock.picking` en estado «Listo») |

## Seguimiento para currículum y portfolio (obligatorio)
Al final de cada sesión, o cuando diga «cerramos»:
1. **docs/BITACORA.md**: entrada nueva con fecha, fase, qué hicimos, decisiones, errores y cómo se resolvieron, qué he aprendido, **tiempo invertido (pregúntamelo, no lo inventes)** y siguiente paso.
2. **docs/DECISIONES.md**: una entrada por decisión técnica relevante: contexto, opciones, elección y por qué.
3. **docs/PROMPTS.md**: los prompts del LLM que funcionaron, con su versión y su resultado en la evaluación.
4. **docs/LOGROS_CV.md**: solo cuando haya un logro real. Fórmula: verbo de acción + qué + con qué + resultado. Sin cifra, escribe `[MÉTRICA?]`. Palabras clave reales (Odoo, Inventario, Compras, recepción de mercancía, exactitud de inventario, Python, API, Docker, LLM, evaluación). Nada inflado.
5. **docs/APRENDIZAJE.md**: cada concepto nuevo en 2–3 líneas, con su equivalencia en SAP Business One cuando la haya.
6. Commit pequeño con mensaje en español.
El estado de cada demo se actualiza en su `ESTADO.md`, y lo general en `docs/ESTADO_GENERAL.md`; en este archivo solo el «Estado» corto.
Si una sesión termina sin este cierre, recuérdamelo.

## Web app de la PDA

Una web app que simula una PDA y reúne los módulos de las demos. Vive en `app_pda/`. Nace con la demo 03 y en enero recibe el recuento de la demo 02 como segundo módulo, así que tiene que nacer preparada para varias secciones.
- **Diseño propio**, para una pantalla de PDA o móvil (unos 360–480 px de ancho), con botones grandes y legibles con guantes. Es un «prototipo de PDA» con nombre y aspecto ficticios: **no imita la aplicación de SAP ni la imagen de ninguna empresa real**.
- **Pantalla de inicio con secciones:** «Llegadas», con su número en rojo; un hueco preparado para «Recuento» (demo 02); y una vista para el almacén con la lista de bajada.
- **Tecnología (decidida, D-034 y D-040):** FastAPI 0.165 + Jinja2 + HTMX 2.0.11 (en `app_pda/estaticos/`, sin CDN) + SQLite de la librería estándar, en Python para reutilizar el modelo común y los adaptadores. Se eligió frente a Streamlit, Flask y React o Vue porque enseña cómo funciona una web app de verdad. Nombre y aspecto ficticios: «Andén · prototipo de PDA».
- **Estado:** módulos «Llegadas» y «Bajadas» hechos (demo 03); «Recuento» desactivado hasta enero (demo 02). La app solo guarda las respuestas de la tienda, las bajadas marcadas y la hora de la demo; los avisos se recalculan con las reglas. Cómo arrancarla: `app_pda/README.md`.
- **Desde el móvil:** se abre desde el móvil de Pau en la misma red Wi-Fi para probarla, en `http://192.168.1.89:8000` (la IP del ordenador; puede cambiar). Hace falta que la red de Windows sea privada y que el firewall permita Python solo en redes privadas (hecho el 22 nov). Solo la web app queda visible en la red local; Odoo sigue escuchando solo en `127.0.0.1`. Sin datos reales, sin usuarios y nunca expuesta fuera de casa. Seguridad mínima: CSRF por origen, CSP y sin `/docs`.
- **Misma regla 3:** la web app nunca escribe en el ERP. Su estado propio (avisos, respuestas, peticiones) va en un archivo local fuera de Git.

## Estado
- Las tres demos están terminadas (fases 0–5): 01 verificación de entradas, 02 conciliación de stock negativo y 03 aviso de llegadas (primer módulo de la web app de la PDA). Las tres tienen su vídeo de 30 s en `docs/videos/`; pendiente, si se quiere, grabar el largo con voz (guiones en `docs/`).
- Diseño, casos y estado de cada una: `demos/demo_01_verificacion_entradas/ESTADO.md`, `demos/demo_02_conciliacion_negativos/ESTADO.md` y `demos/demo_03_aviso_llegadas/ESTADO.md`.
- Lo general (demo de la PDA cancelada, API keys de Odoo, pendientes comunes): `docs/ESTADO_GENERAL.md`.
- Las demos cerradas no se tocan sin motivo: sus tests tienen que seguir pasando en todo momento.
