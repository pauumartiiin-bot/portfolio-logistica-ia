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

## Conceptos

Cada concepto en 2–3 líneas, con su equivalencia en SAP Business One cuando la haya.

<!-- Plantilla:
### Concepto
Qué es y para qué sirve. Equivalencia en SAP Business One: …
-->
