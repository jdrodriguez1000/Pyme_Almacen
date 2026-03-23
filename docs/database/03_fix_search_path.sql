-- ============================================================
-- PROYECTO: Almacén Pyme — Simulación 2023-2026
-- ARCHIVO:  03_fix_search_path.sql
-- DESC:     Corrige el warning "Function Search Path Mutable"
--           en public.set_updated_at
--
-- CAUSA:    Cuando una función no tiene search_path fijo,
--           un usuario malintencionado podría crear objetos
--           en otro schema con el mismo nombre y redirigir
--           la ejecución (schema injection).
--
-- SOLUCIÓN: Recrear la función con:
--           • SET search_path = '' (path vacío — más seguro)
--           • Nombres completamente calificados (public.xxx)
--           • SECURITY INVOKER (ejecuta con permisos del llamador)
-- ============================================================

CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$;

-- ============================================================
-- VERIFICACIÓN — Confirmar que ya no aparece el warning
-- ============================================================
-- SELECT proname, prosecdef, proconfig
-- FROM pg_proc
-- WHERE proname = 'set_updated_at'
--   AND pronamespace = 'public'::regnamespace;
--
-- Esperado:
--   proname        | prosecdef | proconfig
--   set_updated_at | false     | {search_path=}
