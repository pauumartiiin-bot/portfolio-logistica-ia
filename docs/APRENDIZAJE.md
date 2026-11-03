# Aprendizaje

## Vocabulario SAP Business One ↔ Odoo

Punto de partida copiado de `CLAUDE.md`. Cada equivalencia se marca como verificada cuando se comprueba contra la instalación real o la documentación oficial.

| Concepto | SAP Business One | Odoo | Verificada |
|---|---|---|---|
| Artículo | Artículo (OITM) | `product.template` / `product.product` (variantes de talla y color) | Pendiente |
| Proveedor | Interlocutor comercial (OCRD) | `res.partner` | Pendiente |
| Pedido de compra | Pedido (OPOR) | `purchase.order` / `purchase.order.line` | Pendiente |
| Entrada de mercancía | Entrada de mercancías (OPDN) | `stock.picking` de tipo recepción + `stock.move` | Pendiente |
| Factura de proveedor | Factura de proveedores (OPCH) | `account.move` (tipo `in_invoice`) | Pendiente |
| Almacén / ubicación | Almacén (OWHS) | `stock.warehouse` / `stock.location` | Pendiente |
| Stock por almacén | Datos de almacén del artículo (OITW) | `stock.quant` | Pendiente |
| Entrada sin confirmar | Documento en borrador (ODRF) | Recepción sin validar (`stock.picking` en estado «Listo») | Pendiente: «Listo» no es un borrador exacto, porque Odoo rellena la cantidad con la demanda |

A 2026-11-03 solo está comprobado que estos modelos de Odoo existen o responden en la instalación; la equivalencia funcional se verifica en la Fase 1, con la recepción a mano.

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
