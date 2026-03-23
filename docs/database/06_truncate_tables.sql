-- ============================================================
-- PROYECTO: Almacén Pyme — Simulación 2023-2026
-- ARCHIVO:  06_truncate_tables.sql
-- DESC:     Limpia todas las tablas respetando el orden de FKs.
--           Usar antes de una recarga completa desde cero.
-- ============================================================

TRUNCATE TABLE public.usr_ventas     RESTART IDENTITY CASCADE;
TRUNCATE TABLE public.usr_inventario RESTART IDENTITY CASCADE;
TRUNCATE TABLE public.usr_productos  RESTART IDENTITY CASCADE;
TRUNCATE TABLE public.usr_sedes      RESTART IDENTITY CASCADE;
