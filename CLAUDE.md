# CLAUDE.md — Almacén Pyme (Simulación 2023-2026)

## Descripción del Proyecto

Sistema de control de inventarios y ventas para una cadena de 10 almacenes en Colombia. Los datos se generan mediante un script Python y se cargan en **Supabase** (PostgreSQL). El historial abarca **Junio 2023 – Marzo 2026** (34 meses).

---

## Stack Técnico

- **Base de datos:** Supabase (PostgreSQL)
- **Lenguaje:** Python
- **CI/CD:** GitHub Actions (carga diaria automatizada)

---

## Modelo de Datos (4 tablas)

| Tabla | PK | Descripción |
|---|---|---|
| `maestros_sede` | `id_sede` (S01–S10) | 10 sedes en 5 ciudades colombianas |
| `maestro_productos` | `sku` | 100 productos con jerarquía familia/categoría/subcategoría |
| `tabla_inventarios` | `(sku, id_sede)` | Stock físico y costo de reposición por sede |
| `tabla_ventas` | `id_venta` (SERIAL) | Historial transaccional con precio, costo y cantidad |

---

## Configuración Regional (10 Sedes)

| Ciudad | Sedes | Clima | Restricciones |
|---|:---:|---|---|
| Bogotá | 3 | Frío | Sin ventas de Aire Acondicionado |
| Medellín | 3 | Templado | Sin restricciones (centro logístico) |
| Cali | 2 | Cálido | Alta rotación Fitness y Climatización |
| Cartagena | 1 | Cálido/Marítimo | Sin ventas de Calefacción |
| Cúcuta | 1 | Cálido/Frontera | Alto volumen, herramientas |

---

## Productos (100 SKUs)

**Clasificación ABC:**
- **A (20%):** 70–80% de las filas de ventas
- **B (30%):** 15–20% del volumen
- **C (50%):** 5–10% de registros, alto valor

**Familias:** Electrónica, Hogar, Ferretería, Deportes, Oficina

---

## Reglas de Negocio Críticas

1. **Horario de operación:** Solo ventas entre **08:00 y 18:00**. Ninguna transacción fuera de ese rango.
2. **Afinidad climática:** Productos con `afinidad_clima` incompatible con la ciudad → probabilidad de venta = 0.
3. **Validación de stock:** No registrar ventas si `stock_fisico = 0` en esa sede/SKU.
4. **Descuento automático:** Cada venta reduce `stock_fisico` en `tabla_inventarios`.
5. **Estacionalidad:** Diciembre +40%, Junio/Julio +15%.
6. **Markup por familia:** 15% a 45% sobre el costo.

---

## Lógica de Carga Incremental

- **Día de corte:** La tabla de ventas llega hasta `Hoy - 1`.
- **Detección de huecos:** Si hay días faltantes entre la última carga y ayer, el script hace backfill automático.
- **Primera ejecución:** Genera todo el historial desde Junio 2023 hasta ayer.

---

## Convenciones de Código

- El script Python debe distinguir entre modo **backfill** (histórico) y **actualización diaria**.
- Los SKUs siguen el patrón: `{FAMILIA_ABREV}-{CATEGORIA_ABREV}-{NNN}` (ej: `E-CEL-001`).
- El `costo` en `tabla_ventas` es el costo histórico al momento de la transacción (no el de reposición actual).
