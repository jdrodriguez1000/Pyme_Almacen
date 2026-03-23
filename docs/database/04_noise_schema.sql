-- ============================================================
-- PROYECTO: Almacén Pyme — Simulación 2023-2026
-- ARCHIVO:  04_noise_schema.sql
-- DESC:     Agrega columnas y relaja constraints para simular
--           ruido realista en los datos transaccionales.
-- ============================================================

-- ------------------------------------------------------------
-- 1. usr_ventas: hacer costo nullable
--    Motivo: ~5% de tickets no tienen el costo registrado
--    (error operativo del cajero o sistema desconectado).
-- ------------------------------------------------------------
ALTER TABLE public.usr_ventas
  ALTER COLUMN costo DROP NOT NULL;

COMMENT ON COLUMN public.usr_ventas.costo IS
  'Costo histórico al momento del ticket. NULL en ~5% de casos por error operativo.';

-- ------------------------------------------------------------
-- VERIFICACIÓN
-- ------------------------------------------------------------
-- SELECT column_name, is_nullable, data_type
-- FROM information_schema.columns
-- WHERE table_name = 'usr_ventas'
-- ORDER BY ordinal_position;
