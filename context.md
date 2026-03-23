# Arquitectura de Datos: Almacén Pyme (Simulación 2023-2026)

Este documento contiene la lógica de negocio, arquitectura relacional y parámetros de simulación para el sistema de control de inventarios y ventas que se subirá a **Supabase**.

---

## 1. Modelo Relacional de Datos (Postgres/Supabase)

El sistema opera sobre cuatro tablas principales interconectadas:

### 1.1 `maestros_sede`
*   **id_sede**: SERIAL PRIMARY KEY (S01-S10)
*   **pais**: TEXT (Colombia)
*   **ciudad**: TEXT (Medellín, Bogotá, Cali, Cartagena, Cúcuta)
*   **nombre_sede**: TEXT (Ej: Almacén El Poblado)
*   **cluster_clima**: TEXT (Cálido, Frío, Templado)

### 1.2 `maestro_productos`
*   **sku**: TEXT PRIMARY KEY (E-CEL-001, etc.)
*   **nombre**: TEXT
*   **familia**: TEXT (Electrónica, Hogar, Ferretería, Deportes, Oficina)
*   **categoria**: TEXT (1 a 3 por familia)
*   **subcategoria**: TEXT (1 a 2 por categoría)
*   **clasificacion_abc**: TEXT (A, B, C)
*   **afinidad_clima**: TEXT (Caluroso, Frío, Universal)

### 1.3 `tabla_inventarios` (Stock por Sede)
*   **sku**: TEXT FK (maestro_productos.sku)
*   **id_sede**: INT FK (maestros_sede.id_sede)
*   **stock_fisico**: INT (Existencia actual)
*   **costo_reposicion**: DECIMAL(10,2) (Costo actual de compra)
*   *PRIMARY KEY (sku, id_sede)*

### 1.4 `tabla_ventas` (Historial Transaccional)
*   **id_venta**: SERIAL PRIMARY KEY
*   **fecha_hora**: TIMESTAMPTZ (Junio 2023 - Marzo 2026)
*   **sku**: TEXT FK (maestro_productos.sku)
*   **id_sede**: INT FK (maestros_sede.id_sede)
*   **cantidad**: INT
*   **precio**: DECIMAL(10,2)
*   **costo**: DECIMAL(10,2) (Costo histórico al momento del ticket)

---

## 2. Configuración Regional (10 Sedes)

La distribución geográfica del negocio sigue este patrón:

| Ciudad | Sedes | Cluster de Clima | Lógica Regional |
| :--- | :---: | :--- | :--- |
| **Bogotá** | 3 | Frío | Alta demanda de calefacción/prendas frías. 0 ventas de AC. |
| **Medellín**| 3 | Templado | Venta equilibrada de todas las categorías. Centro logístico. |
| **Cali** | 2 | Cálido | Alta rotación de productos de Fitness y Climatización. |
| **Cartagena**| 1 | Cálido/Marítimo| Especializado en Aire Acondicionado y artículos de verano. |
| **Cúcuta** | 1 | Cálido/Frontera | Mayor volumen de venta masiva y herramientas. |

---

## 3. Estrategia de Productos (100 SKUs) y Clasificación ABC

Para la simulación, los 100 productos se distribuyen así:

### 3.1 Clasificación por Rotación
*   **Clase A (20%):** Artículos de alta frecuencia. Generan el 70-80% de las filas de ventas.
*   **Clase B (30%):** Artículos de rotación media (semanal). Generan el 15-20% del volumen.
*   **Clase C (50%):** Artículos de bajo volumen pero alto valor/espacio. Generan el 5-10% de registros.

### 3.2 Familias y Jerarquías
1.  **Electrónica:** Smartphones (Gama Alta/Media), Accesorios (Carga/Audio).
2.  **Hogar:** Cocina (Electro Menores/Mayor), Dormitorio (Muebles/Ropa Cama), Climatización (AA/Calefacción).
3.  **Ferretería:** Herramientas (Manuales/Eléctricas), Soldadura.
4.  **Deportes:** Fitness (Equipo Pesado/Accesorios).
5.  **Oficina:** Consumibles (Papelería/Escritura), Mueblería (Sillas/Escritorios).

---

## 4. Lógica de Simulación de Ventas (Junio 2023 - Marzo 2026)

El generador de datos aplicará las siguientes reglas para cada transacción:

1.  **Periodo:** 34 meses de historia transaccional (Jun 2023 - Mar 2026).
2.  **Estacionalidad:**
    *   **Diciembre (+40%):** Pico máximo anual.
    *   **Junio/Julio (+15%):** Pico de mitad de año.
3.  **Afinidad de Clima:**
    *   Si Ciudad = "Bogotá" y Producto = "Aire Acondicionado" -> Probabilidad Venta = 0.
    *   Si Ciudad = "Cartagena" y Producto = "Calefacción" -> Probabilidad Venta = 0.
4.  **Rentabilidad:**
    *   **Precio de Venta:** Calculado con un Markup variable por familia (15% a 45%).
    *   **Costo:** Guardado en el registro de venta para permitir análisis de margen bruto por sede y tiempo.

---

## 5. Lógica de Inventarios

1.  **Stock Inicial:** Los productos A tendrán un stock promedio alto (ej. 100-500 unidades). Los C tendrán stock bajo (ej. 2-10 unidades).
2.  **Reposición:** Para efectos de la simulación, el stock se asume disponible, pero el `costo_reposicion` puede variar según la fecha de la última compra simulada.

---

## 6. Restricciones Operativas y de Horario
1.  **Ventana de Tiempo:** Las tiendas operan exclusivamente entre las **08:00 AM y las 06:00 PM (18:00)**.
2.  **Validación:** No se pueden generar ni registrar ventas fuera de este rango horario.

## 7. Integridad y Sincronización de Inventario
1.  **Descuento Automático:** Cada transacción en la `tabla_ventas` debe reducir automáticamente la cantidad correspondiente en el `stock_fisico` de la `tabla_inventarios` para la sede y SKU específicos.
2.  **Validación de Existencia:** No se permite el registro de una venta si el `stock_fisico` en la sede seleccionada es **cero (0)** para ese producto.

## 8. Automatización y Carga (GitHub Actions)
1.  **Carga Diaria:** Se implementará una GitHub Action que ejecute el script de Python diariamente.
2.  **Sincronización:** El script debe estar diseñado para detectar si es una carga de historial (Backfill) o una actualización diaria, asegurando que el stock en Supabase refleje la realidad operativa cada día.

---

## 9. Reglas de Carga Incremental y Relleno (Gap Filling)
1.  **Día de Corte (Día X-1):** El sistema garantiza que la `tabla_ventas` incluya información hasta el día anterior a la fecha actual (`Hoy - 1`). Las ventas del día en curso (`Hoy`) no se cargan hasta la siguiente ejecución programada.
2.  **Detección de Huecos:** Si entre la última carga registrada y el día actual (`Hoy`) existen uno o más días faltantes, el script generará y cargará automáticamente las ventas para cada uno de esos días intermedios.
3.  **Lógica de Backfill:** En la primera ejecución, el sistema detectará el vacío histórico y generará las ventas desde la fecha de inicio del proyecto (Junio 2023) hasta ayer.

---

Este archivo `context.md` servirá como referencia única para la fase de programación del archivo `.py`.


