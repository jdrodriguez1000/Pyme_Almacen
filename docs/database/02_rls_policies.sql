-- ============================================================
-- PROYECTO: Almacén Pyme — Simulación 2023-2026
-- ARCHIVO:  02_rls_policies.sql
-- DESC:     Habilitación de RLS y políticas de acceso por tabla
--
-- ESTRATEGIA:
--   • El script de Python se conecta con la SERVICE_ROLE key
--     (bypasa RLS — acceso total para insertar/actualizar datos).
--   • Las consultas de lectura del dashboard/analitica usan la
--     ANON key o un rol autenticado con acceso de solo lectura.
-- ============================================================


-- ============================================================
-- 1. HABILITAR RLS EN TODAS LAS TABLAS
-- ============================================================
ALTER TABLE public.usr_sedes       ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.usr_productos   ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.usr_inventario  ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.usr_ventas      ENABLE ROW LEVEL SECURITY;


-- ============================================================
-- 2. usr_sedes — Catálogo de sedes
--    Lectura pública | Sin escritura desde cliente
-- ============================================================
CREATE POLICY "usr_sedes: lectura pública"
  ON public.usr_sedes
  FOR SELECT
  USING (true);

CREATE POLICY "usr_sedes: inserción service role"
  ON public.usr_sedes
  FOR INSERT
  WITH CHECK (auth.role() = 'service_role');

CREATE POLICY "usr_sedes: actualización service role"
  ON public.usr_sedes
  FOR UPDATE
  USING (auth.role() = 'service_role');

CREATE POLICY "usr_sedes: eliminación service role"
  ON public.usr_sedes
  FOR DELETE
  USING (auth.role() = 'service_role');


-- ============================================================
-- 3. usr_productos — Catálogo de productos
--    Lectura pública | Sin escritura desde cliente
-- ============================================================
CREATE POLICY "usr_productos: lectura pública"
  ON public.usr_productos
  FOR SELECT
  USING (true);

CREATE POLICY "usr_productos: inserción service role"
  ON public.usr_productos
  FOR INSERT
  WITH CHECK (auth.role() = 'service_role');

CREATE POLICY "usr_productos: actualización service role"
  ON public.usr_productos
  FOR UPDATE
  USING (auth.role() = 'service_role');

CREATE POLICY "usr_productos: eliminación service role"
  ON public.usr_productos
  FOR DELETE
  USING (auth.role() = 'service_role');


-- ============================================================
-- 4. usr_inventario — Stock por sede
--    Lectura pública | Escritura solo service role
-- ============================================================
CREATE POLICY "usr_inventario: lectura pública"
  ON public.usr_inventario
  FOR SELECT
  USING (true);

CREATE POLICY "usr_inventario: inserción service role"
  ON public.usr_inventario
  FOR INSERT
  WITH CHECK (auth.role() = 'service_role');

CREATE POLICY "usr_inventario: actualización service role"
  ON public.usr_inventario
  FOR UPDATE
  USING (auth.role() = 'service_role');

CREATE POLICY "usr_inventario: eliminación service role"
  ON public.usr_inventario
  FOR DELETE
  USING (auth.role() = 'service_role');


-- ============================================================
-- 5. usr_ventas — Historial transaccional
--    Lectura pública | Escritura solo service role
--    (Nunca se deben borrar ni editar registros de ventas)
-- ============================================================
CREATE POLICY "usr_ventas: lectura pública"
  ON public.usr_ventas
  FOR SELECT
  USING (true);

CREATE POLICY "usr_ventas: inserción service role"
  ON public.usr_ventas
  FOR INSERT
  WITH CHECK (auth.role() = 'service_role');

-- UPDATE/DELETE intencionalmente bloqueados para todos
-- Las ventas son inmutables una vez registradas.
-- Si necesitas corregir un registro, usa una nota de crédito (nueva fila con cantidad negativa).


-- ============================================================
-- VERIFICACIÓN — Ejecutar después para confirmar políticas
-- ============================================================
-- SELECT tablename, policyname, cmd, roles
-- FROM pg_policies
-- WHERE schemaname = 'public'
-- ORDER BY tablename, cmd;
