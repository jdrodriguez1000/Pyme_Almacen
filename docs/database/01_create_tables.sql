-- ============================================================
-- PROYECTO: Almacén Pyme — Simulación 2023-2026
-- ARCHIVO:  01_create_tables.sql
-- DESC:     Creación de las 4 tablas principales en Supabase
--           Incluye campos de auditoría y trigger updated_at
-- ============================================================

-- ------------------------------------------------------------
-- 0. FUNCIÓN UTILITARIA: auto-actualizar updated_at
-- ------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;


-- ============================================================
-- 1. TABLA: usr_sedes
-- ============================================================
CREATE TABLE IF NOT EXISTS public.usr_sedes (
  id_sede       SERIAL        PRIMARY KEY,
  pais          TEXT          NOT NULL DEFAULT 'Colombia',
  ciudad        TEXT          NOT NULL,
  nombre_sede   TEXT          NOT NULL,
  created_at    TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
  updated_at    TIMESTAMPTZ   NOT NULL DEFAULT NOW()
  -- cluster_clima: campo interno de simulación, no se persiste
);

CREATE TRIGGER trg_usr_sedes_updated_at
  BEFORE UPDATE ON public.usr_sedes
  FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

COMMENT ON TABLE  public.usr_sedes              IS '10 sedes distribuidas en 5 ciudades colombianas';
COMMENT ON COLUMN public.usr_sedes.cluster_clima IS 'Cálido | Frío | Templado — define afinidad de productos';


-- ============================================================
-- 2. TABLA: usr_productos
-- ============================================================
CREATE TABLE IF NOT EXISTS public.usr_productos (
  sku          TEXT          PRIMARY KEY,   -- Ej: E-SGA-001
  nombre       TEXT          NOT NULL,
  familia      TEXT          NOT NULL,      -- Electrónica | Hogar | Ferretería | Deportes | Oficina
  categoria    TEXT          NOT NULL,
  subcategoria TEXT          NOT NULL,
  created_at   TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
  updated_at   TIMESTAMPTZ   NOT NULL DEFAULT NOW()
  -- clasificacion_abc, afinidad_clima: campos internos de simulación, no se persisten
);

CREATE TRIGGER trg_usr_productos_updated_at
  BEFORE UPDATE ON public.usr_productos
  FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

COMMENT ON TABLE  public.usr_productos                  IS '100 SKUs con jerarquía familia/categoría/subcategoría';
COMMENT ON COLUMN public.usr_productos.clasificacion_abc IS 'A=alta rotación | B=media | C=baja rotación/alto valor';
COMMENT ON COLUMN public.usr_productos.afinidad_clima    IS 'Caluroso | Frío | Universal — filtra ventas por clima de sede';


-- ============================================================
-- 3. TABLA: usr_inventario
-- ============================================================
CREATE TABLE IF NOT EXISTS public.usr_inventario (
  sku                 TEXT          NOT NULL REFERENCES public.usr_productos(sku),
  id_sede             INT           NOT NULL REFERENCES public.usr_sedes(id_sede),
  stock_fisico        INT           NOT NULL DEFAULT 0 CHECK (stock_fisico >= 0),
  costo_reposicion    DECIMAL(10,2) CHECK (costo_reposicion > 0),  -- NULL en ~1% de casos
  created_at          TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
  updated_at          TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
  PRIMARY KEY (sku, id_sede)
);

CREATE TRIGGER trg_usr_inventario_updated_at
  BEFORE UPDATE ON public.usr_inventario
  FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

COMMENT ON TABLE  public.usr_inventario              IS 'Stock actual y costo de reposición por sede y SKU';
COMMENT ON COLUMN public.usr_inventario.stock_fisico  IS 'No puede ser negativo. Validación de existencia antes de cada venta';


-- ============================================================
-- 4. TABLA: usr_ventas
-- ============================================================
CREATE TABLE IF NOT EXISTS public.usr_ventas (
  id_venta    BIGSERIAL     PRIMARY KEY,
  fecha_hora  TIMESTAMPTZ   NOT NULL,             -- Rango: Jun 2023 – Mar 2026, entre 08:00 y 18:00
  sku         TEXT          NOT NULL REFERENCES public.usr_productos(sku),
  id_sede     INT           NOT NULL REFERENCES public.usr_sedes(id_sede),
  cantidad    INT           NOT NULL CHECK (cantidad > 0),
  precio      DECIMAL(10,2) NOT NULL CHECK (precio > 0),
  costo       DECIMAL(10,2) NOT NULL CHECK (costo > 0),  -- Costo histórico al momento del ticket
  created_at  TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
  updated_at  TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);

CREATE TRIGGER trg_usr_ventas_updated_at
  BEFORE UPDATE ON public.usr_ventas
  FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- Índices para consultas analíticas frecuentes
CREATE INDEX IF NOT EXISTS idx_usr_ventas_fecha_hora ON public.usr_ventas (fecha_hora);
CREATE INDEX IF NOT EXISTS idx_usr_ventas_sku        ON public.usr_ventas (sku);
CREATE INDEX IF NOT EXISTS idx_usr_ventas_id_sede    ON public.usr_ventas (id_sede);

COMMENT ON TABLE  public.usr_ventas            IS 'Historial transaccional Jun 2023 – Mar 2026';
COMMENT ON COLUMN public.usr_ventas.costo       IS 'Costo histórico en el momento de la venta, no el costo de reposición actual';
COMMENT ON COLUMN public.usr_ventas.fecha_hora  IS 'Siempre entre 08:00 y 18:00 por regla operativa';
