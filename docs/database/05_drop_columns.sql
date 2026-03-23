-- ============================================================
-- PROYECTO: Almacén Pyme — Simulación 2023-2026
-- ARCHIVO:  05_drop_columns.sql
-- DESC:     Elimina columnas que son solo de uso interno
--           (simulación/cálculo) y no deben exponerse en las tablas.
--           Además hace nullable costo_reposicion en usr_inventario.
-- ============================================================

-- ------------------------------------------------------------
-- 1. usr_productos: eliminar clasificacion_abc y afinidad_clima
--    Estos valores se usan en Python para calcular lambdas
--    de venta y filtros climáticos, pero no son datos de negocio.
-- ------------------------------------------------------------
ALTER TABLE public.usr_productos DROP COLUMN IF EXISTS clasificacion_abc;
ALTER TABLE public.usr_productos DROP COLUMN IF EXISTS afinidad_clima;

-- ------------------------------------------------------------
-- 2. usr_sedes: eliminar cluster_clima
--    Usado internamente para la lógica de afinidad de productos,
--    no es un dato operativo del almacén.
-- ------------------------------------------------------------
ALTER TABLE public.usr_sedes DROP COLUMN IF EXISTS cluster_clima;

-- ------------------------------------------------------------
-- 3. usr_inventario: hacer costo_reposicion nullable
--    ~1% de registros no tienen el costo capturado al momento
--    del alta del producto en la sede.
-- ------------------------------------------------------------
ALTER TABLE public.usr_inventario
  ALTER COLUMN costo_reposicion DROP NOT NULL;

COMMENT ON COLUMN public.usr_inventario.costo_reposicion IS
  'Costo actual de reposición. NULL en ~1% de casos (dato no capturado al alta).';

-- ------------------------------------------------------------
-- VERIFICACIÓN
-- ------------------------------------------------------------
-- SELECT column_name, is_nullable
-- FROM information_schema.columns
-- WHERE table_name IN ('usr_productos', 'usr_sedes', 'usr_inventario')
-- ORDER BY table_name, ordinal_position;
