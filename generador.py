"""
generador.py — Almacén Pyme (Simulación 2023-2026)
Genera y carga datos simulados en Supabase vía SERVICE_ROLE (bypass RLS).

Modos de ejecución:
  python generador.py           → carga normal (backfill o incremental)
  python generador.py --dry-run → simula sin escribir en Supabase
"""

import os
import sys
import random
import logging
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo

import numpy as np
from dotenv import load_dotenv
from supabase import create_client

# ─────────────────────────────────────────────────────────────────────────────
# 1. SETUP
# ─────────────────────────────────────────────────────────────────────────────
load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-7s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

DRY_RUN = "--dry-run" in sys.argv

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

FECHA_INICIO      = date(2023, 6, 1)
FECHA_FIN         = date.today() - timedelta(days=1)   # Hoy − 1
HORA_APERTURA     = 8
HORA_CIERRE       = 18
BATCH_SIZE        = 500    # Supabase limita a 1000 filas por request — usamos 500 con margen
INFLACION_MENSUAL = 0.005   # 0.5 % mensual sobre el costo base
TZ                = ZoneInfo("America/Bogota")
SEED              = 42

random.seed(SEED)
np.random.seed(SEED)

# ─────────────────────────────────────────────────────────────────────────────
# 2. MAESTRO DE SEDES  (10 sedes)
# ─────────────────────────────────────────────────────────────────────────────
SEDES = [
    {"id_sede": 1,  "pais": "Colombia", "ciudad": "Bogotá",    "nombre_sede": "Almacén Chapinero",     "cluster_clima": "Frío"},
    {"id_sede": 2,  "pais": "Colombia", "ciudad": "Bogotá",    "nombre_sede": "Almacén Usaquén",       "cluster_clima": "Frío"},
    {"id_sede": 3,  "pais": "Colombia", "ciudad": "Bogotá",    "nombre_sede": "Almacén Kennedy",       "cluster_clima": "Frío"},
    {"id_sede": 4,  "pais": "Colombia", "ciudad": "Medellín",  "nombre_sede": "Almacén El Poblado",    "cluster_clima": "Templado"},
    {"id_sede": 5,  "pais": "Colombia", "ciudad": "Medellín",  "nombre_sede": "Almacén Laureles",      "cluster_clima": "Templado"},
    {"id_sede": 6,  "pais": "Colombia", "ciudad": "Medellín",  "nombre_sede": "Almacén Envigado",      "cluster_clima": "Templado"},
    {"id_sede": 7,  "pais": "Colombia", "ciudad": "Cali",      "nombre_sede": "Almacén Ciudad Jardín", "cluster_clima": "Cálido"},
    {"id_sede": 8,  "pais": "Colombia", "ciudad": "Cali",      "nombre_sede": "Almacén Chipichape",    "cluster_clima": "Cálido"},
    {"id_sede": 9,  "pais": "Colombia", "ciudad": "Cartagena", "nombre_sede": "Almacén Bocagrande",    "cluster_clima": "Cálido"},
    {"id_sede": 10, "pais": "Colombia", "ciudad": "Cúcuta",    "nombre_sede": "Almacén San Luis",      "cluster_clima": "Cálido"},
]

# ─────────────────────────────────────────────────────────────────────────────
# 3. PLANTILLAS DE PRODUCTOS  (19 grupos → 100 SKUs)
#
#    Columnas: familia | categoria | subcategoria | abc | afinidad_clima
#              | count | (cost_min, cost_max) | (markup_min, markup_max) | sku_prefix
# ─────────────────────────────────────────────────────────────────────────────
_PLANTILLAS = [
    # ── Clase A (20) ──────────────────────────────────────────────────────────
    ("Electrónica", "Smartphones",   "Gama Alta",          "A", "Universal",  5, ( 800_000, 1_500_000), (0.25, 0.35), "E-SGA"),
    ("Electrónica", "Smartphones",   "Gama Media",         "A", "Universal",  5, ( 300_000,   700_000), (0.25, 0.35), "E-SGM"),
    ("Oficina",     "Consumibles",   "Papelería",          "A", "Universal",  5, (   2_000,    25_000), (0.20, 0.35), "O-CPP"),
    ("Oficina",     "Consumibles",   "Escritura",          "A", "Universal",  5, (   1_000,    15_000), (0.20, 0.35), "O-CES"),
    # ── Clase B (30) ──────────────────────────────────────────────────────────
    ("Electrónica", "Accesorios",    "Carga",              "B", "Universal",  5, (  15_000,    80_000), (0.30, 0.40), "E-ACG"),
    ("Electrónica", "Accesorios",    "Audio",              "B", "Universal",  5, (  20_000,   120_000), (0.30, 0.40), "E-AAU"),
    ("Hogar",       "Cocina",        "Electro Menor",      "B", "Universal",  5, (  80_000,   350_000), (0.30, 0.45), "H-CEM"),
    ("Hogar",       "Dormitorio",    "Ropa de Cama",       "B", "Universal",  5, (  40_000,   200_000), (0.35, 0.45), "H-DRC"),
    ("Ferretería",  "Herramientas",  "Manuales",           "B", "Universal",  5, (  20_000,   150_000), (0.15, 0.25), "F-HMA"),
    ("Deportes",    "Fitness",       "Accesorios",         "B", "Universal",  5, (  20_000,   200_000), (0.30, 0.40), "D-FAC"),
    # ── Clase C (50) ──────────────────────────────────────────────────────────
    ("Hogar",       "Cocina",        "Mayor",              "C", "Universal",  5, ( 400_000, 2_000_000), (0.30, 0.45), "H-CMA"),
    ("Hogar",       "Dormitorio",    "Muebles",            "C", "Universal",  5, ( 200_000,   900_000), (0.35, 0.45), "H-DMU"),
    ("Hogar",       "Climatización", "Aire Acondicionado", "C", "Caluroso",   3, (1_000_000,2_500_000), (0.20, 0.30), "H-CAA"),
    ("Hogar",       "Climatización", "Calefacción",        "C", "Frío",       2, ( 150_000,   600_000), (0.20, 0.30), "H-CCA"),
    ("Ferretería",  "Herramientas",  "Eléctricas",         "C", "Universal",  8, ( 150_000,   600_000), (0.15, 0.25), "F-HEL"),
    ("Ferretería",  "Soldadura",     "Equipos",            "C", "Universal",  4, ( 200_000,   900_000), (0.15, 0.20), "F-SOL"),
    ("Deportes",    "Fitness",       "Equipo Pesado",      "C", "Caluroso",   7, ( 500_000, 3_000_000), (0.30, 0.40), "D-FEP"),
    ("Oficina",     "Mueblería",     "Sillas",             "C", "Universal",  8, ( 200_000,   800_000), (0.30, 0.40), "O-MSI"),
    ("Oficina",     "Mueblería",     "Escritorios",        "C", "Universal",  8, ( 250_000, 1_000_000), (0.30, 0.40), "O-MES"),
]
assert sum(r[5] for r in _PLANTILLAS) == 100, "La suma de productos debe ser 100"

_NOMBRES = {
    "E-SGA": ["iPhone 15 Pro Max",         "Samsung Galaxy S24 Ultra",  "Xiaomi 14 Pro",              "OnePlus 12 5G",            "Google Pixel 8 Pro"],
    "E-SGM": ["iPhone 14",                 "Samsung Galaxy A54",        "Xiaomi Redmi Note 13 Pro",   "Motorola Edge 40",         "Realme 11 Pro+"],
    "E-ACG": ["Cargador USB-C 65W GaN",    "Cargador Inalámbrico 15W",  "Cable USB-C 2m Trenzado",    "Hub USB-C 7-en-1",         "Cargador Auto PD 45W"],
    "E-AAU": ["AirPods Pro 2a Gen",        "Sony WH-1000XM5",           "JBL Tune 770NC",             "Bose QuietComfort 45",     "Samsung Galaxy Buds2 Pro"],
    "H-CEM": ["Licuadora 1000W Oster",     "Microondas 20L Samsung",    "Cafetera 12 Tazas Oster",    "Tostadora 4 Ranuras",      "Plancha Vapor 2400W"],
    "H-DRC": ["Sábanas 300 Hilos King",    "Edredón Nórdico Queen",     "Almohada Memory Foam x2",    "Protector Colchón King",   "Juego Sábanas Queen"],
    "F-HMA": ["Martillo Carpintero 500g",  "Set Destornilladores 12Pzas","Llave Inglesa 12\"",         "Pinzas Electricista",      "Nivel Aluminio 60cm"],
    "D-FAC": ["Mancuernas 10kg Par",       "Banda Elástica Set x5",     "Cuerda Saltar Pro",          "Guantes Crossfit",         "Rodillo Espuma 45cm"],
    "O-CPP": ["Resma Papel Bond 500H",     "Cartulina Plegable 50Pzas", "Fólder AZ Palanca",          "Papel Kraft Rollo 30m",    "Block Notas Espiral x10"],
    "O-CES": ["Bolígrafos BIC Clic x12",   "Marcadores Permanentes x6", "Portaminas 0.5mm Set",       "Resaltadores x5 Colores",  "Corrector Líquido x4"],
    "H-CMA": ["Nevera No Frost 400L Mabe", "Estufa 6 Puestos Gas",      "Lavadora 20kg Inverter",     "Lavavajillas 14 Pzas LG",  "Horno Empotrable 70L"],
    "H-DMU": ["Cama King + Cabecero",      "Clóset 6 Puertas Correderas","Colchón Premium King",      "Mesas de Noche x2",        "Cómoda 5 Cajones"],
    "H-CAA": ["Aire Acondicionado 12000 BTU Inverter", "Aire Acondicionado 18000 BTU", "Aire Acondicionado 24000 BTU Mini-Split"],
    "H-CCA": ["Calefactor Cerámico 2000W", "Calefactor de Aceite 7 Aletas"],
    "F-HEL": ["Taladro Inalámbrico 20V Dewalt","Sierra Circular 7-1/4\" Makita","Lijadora Orbital 300W","Atornillador 12V Bosch","Rotomartillo 800W Dewalt","Sierra Caladora 650W","Amoladora 4-1/2\" 750W","Cepillo Eléctrico 580W"],
    "F-SOL": ["Soldadora MIG 160A Inverter","Careta Autoscureciente Solar","Alambre Soldar 0.8mm 5kg","Electrodo Rutilo 3/32\" 5kg"],
    "D-FEP": ["Bicicleta Estática Magnética Pro","Caminadora 2.5HP Recline","Elíptica Magnética 8Vel","Rack Mancuernas 10 Pares","Banca Multiposición Ajust.","Jaula Squat Multipower","Remo Hidráulico Pro"],
    "O-MSI": ["Silla Ergonómica Ejecutiva","Silla Gaming RGB Pro","Silla Visitante Acolchada","Silla Reuniones Set x4","Silla Secretaria Malla","Silla Gerencia Cuero","Silla Apilable Set x6","Silla Alta de Barra"],
    "O-MES": ["Escritorio L 160cm Wengué","Escritorio Recto 140cm","Escritorio Sit-Stand 140cm","Escritorio Esquinero","Escritorio Ejecutivo 180cm","Mesa Reuniones 8 Pers.","Mesa Auxiliar con Ruedas","Escritorio Flotante 120cm"],
}

# ─────────────────────────────────────────────────────────────────────────────
# 4. CONSTRUCCIÓN DE MAESTROS EN MEMORIA
# ─────────────────────────────────────────────────────────────────────────────
def build_productos() -> list[dict]:
    """Construye los 100 productos con campos internos de simulación (_*)."""
    rng = random.Random(SEED + 1)
    productos = []
    for fam, cat, subcat, abc, afinidad, count, (c_min, c_max), markup_range, prefix in _PLANTILLAS:
        nombres = _NOMBRES.get(prefix, [f"{subcat} Ref.{n+1:02d}" for n in range(count)])
        for i in range(count):
            costo_base = round(rng.uniform(c_min, c_max) / 100) * 100   # redondear a centenas
            productos.append({
                "sku":               f"{prefix}-{i+1:03d}",
                "nombre":            nombres[i] if i < len(nombres) else f"{subcat} #{i+1:02d}",
                "familia":           fam,
                "categoria":         cat,
                "subcategoria":      subcat,
                # Campos internos — usados en simulación, NO se guardan en Supabase
                "_clasificacion_abc": abc,
                "_afinidad_clima":    afinidad,
                "_costo_base":        costo_base,
                "_markup_range":      markup_range,
            })
    return productos


def build_inventarios_iniciales(productos: list[dict]) -> list[dict]:
    """Stock inicial por sede y SKU según clasificación ABC.
    ~1% de registros tienen costo_reposicion NULL (dato no capturado al momento del alta).
    """
    rangos = {"A": (100, 500), "B": (20, 100), "C": (2, 10)}
    rng = random.Random(SEED + 2)
    inventarios = []
    for prod in productos:
        lo, hi = rangos[prod["_clasificacion_abc"]]
        for sede in SEDES:
            costo_repo = None if rng.random() < 0.01 else float(prod["_costo_base"])
            inventarios.append({
                "sku":              prod["sku"],
                "id_sede":          sede["id_sede"],
                "stock_fisico":     rng.randint(lo, hi),
                "costo_reposicion": costo_repo,
            })
    return inventarios


# ─────────────────────────────────────────────────────────────────────────────
# 5. OPERACIONES SUPABASE
# ─────────────────────────────────────────────────────────────────────────────
def get_client():
    if not SUPABASE_URL or not SUPABASE_KEY:
        log.error("Faltan SUPABASE_URL o SUPABASE_SERVICE_ROLE_KEY en el .env")
        sys.exit(1)
    return create_client(SUPABASE_URL, SUPABASE_KEY)


def _batch_insert(client, tabla: str, rows: list[dict]) -> None:
    if DRY_RUN:
        log.info("  [DRY-RUN] %s ← %d filas (no escritas)", tabla, len(rows))
        return
    for i in range(0, len(rows), BATCH_SIZE):
        client.table(tabla).insert(rows[i : i + BATCH_SIZE]).execute()
    log.info("  ✓ %s ← %d filas insertadas", tabla, len(rows))


def _tabla_vacia(client, tabla: str) -> bool:
    resp = client.table(tabla).select("*", count="exact").limit(1).execute()
    return (resp.count or 0) == 0


def cargar_maestros(client, productos: list[dict], inventarios: list[dict]) -> None:
    """Inserta sedes, productos e inventarios solo si las tablas están vacías."""
    if _tabla_vacia(client, "usr_sedes"):
        # cluster_clima es solo para simulación interna — no se persiste en Supabase
        filas_sedes = [{k: v for k, v in s.items() if k != "cluster_clima"} for s in SEDES]
        _batch_insert(client, "usr_sedes", filas_sedes)
    else:
        log.info("usr_sedes ya poblada. Omitiendo.")

    if _tabla_vacia(client, "usr_productos"):
        # clasificacion_abc y afinidad_clima son internos — no se persisten en Supabase
        filas = [{k: v for k, v in p.items() if not k.startswith("_")} for p in productos]
        _batch_insert(client, "usr_productos", filas)
    else:
        log.info("usr_productos ya poblada. Omitiendo.")

    if _tabla_vacia(client, "usr_inventario"):
        _batch_insert(client, "usr_inventario", inventarios)
    else:
        log.info("usr_inventario ya poblada. Se cargará stock actual.")


def get_ultima_fecha(client) -> date | None:
    """Retorna la fecha del último registro de ventas, o None si no hay datos."""
    resp = (
        client.table("usr_ventas")
        .select("fecha_hora")
        .order("fecha_hora", desc=True)
        .limit(1)
        .execute()
    )
    if not resp.data:
        return None
    dt = datetime.fromisoformat(resp.data[0]["fecha_hora"].replace("Z", "+00:00"))
    return dt.astimezone(TZ).date()


def cargar_stock_actual(client) -> dict:
    """Retorna {(sku, id_sede): stock_fisico} desde Supabase con paginación."""
    stock: dict = {}
    page, size = 0, BATCH_SIZE
    while True:
        resp = (
            client.table("usr_inventario")
            .select("sku,id_sede,stock_fisico")
            .range(page * size, (page + 1) * size - 1)
            .execute()
        )
        for r in resp.data:
            stock[(r["sku"], r["id_sede"])] = r["stock_fisico"]
        if len(resp.data) < size:
            break
        page += 1
    log.info("  ✓ Stock cargado: %d registros", len(stock))
    return stock


def sincronizar_stocks(client, stock: dict, productos: list[dict]) -> None:
    """Hace upsert del stock final con costo de reposición actualizado (inflación)."""
    prod_map = {p["sku"]: p for p in productos}
    meses = (FECHA_FIN.year - FECHA_INICIO.year) * 12 + (FECHA_FIN.month - FECHA_INICIO.month)
    factor_inf = (1 + INFLACION_MENSUAL) ** meses

    rows = [
        {
            "sku":              sku,
            "id_sede":          id_sede,
            "stock_fisico":     qty,
            "costo_reposicion": float(round(prod_map[sku]["_costo_base"] * factor_inf / 100) * 100),
        }
        for (sku, id_sede), qty in stock.items()
    ]

    if DRY_RUN:
        log.info("  [DRY-RUN] tabla_inventarios ← %d upserts (no escritos)", len(rows))
        return

    for i in range(0, len(rows), BATCH_SIZE):
        client.table("usr_inventario").upsert(rows[i : i + BATCH_SIZE]).execute()
    log.info("  ✓ tabla_inventarios ← %d registros de stock sincronizados", len(rows))


# ─────────────────────────────────────────────────────────────────────────────
# 6. SIMULACIÓN DE VENTAS
# ─────────────────────────────────────────────────────────────────────────────
# Transacciones esperadas por día por (producto × sede) según ABC
_LAMBDA      = {"A": 0.80, "B": 0.10, "C": 0.02}
_MAX_UNIDADES= {"A": 5,    "B": 3,    "C": 2}
_STOCK_REPO  = {"A": (150, 300), "B": (30, 60), "C": (3, 8)}

# ── Ruido / imperfecciones realistas ─────────────────────────────────────────
_PROB_COSTO_NULL  = 0.03   # 3 %  → costo no registrado (cajero / sistema offline)
_PROB_PRECIO_ERROR= 0.005  # 0.5% → error de digitación (precio x0.1 o x10)
_PROB_BULK        = 0.02   # 2 %  → compra mayorista (cantidad x5)


def _factor_estacional(mes: int) -> float:
    if mes == 12:        return 1.40
    if mes in (6, 7):    return 1.15
    return 1.0


def _puede_vender(afinidad: str, clima: str) -> bool:
    if afinidad == "Caluroso" and clima == "Frío":    return False
    if afinidad == "Frío"     and clima == "Cálido":  return False
    return True


def generar_ventas_dia(
    dia: date,
    productos: list[dict],
    stock: dict,
    rng: random.Random,
    rng_np: np.random.Generator,
) -> list[dict]:
    """Genera todas las transacciones de un día respetando las reglas de negocio."""
    ventas = []
    factor_s = _factor_estacional(dia.month)
    meses = (dia.year - FECHA_INICIO.year) * 12 + (dia.month - FECHA_INICIO.month)
    inflacion = (1 + INFLACION_MENSUAL) ** meses

    for prod in productos:
        abc     = prod["_clasificacion_abc"]
        lam     = _LAMBDA[abc] * factor_s
        afinidad = prod["_afinidad_clima"]
        costo_hist = round(prod["_costo_base"] * inflacion / 100) * 100
        m_min, m_max = prod["_markup_range"]

        for sede in SEDES:
            if not _puede_vender(afinidad, sede["cluster_clima"]):
                continue

            key = (prod["sku"], sede["id_sede"])

            # Reposición si stock agotado (simula pedido urgente — sin venta ese día)
            if stock.get(key, 0) <= 0:
                lo, hi = _STOCK_REPO[abc]
                stock[key] = rng.randint(lo, hi)
                continue

            n = int(rng_np.poisson(lam))
            for _ in range(n):
                if stock.get(key, 0) <= 0:
                    break

                hora   = rng.randint(HORA_APERTURA, HORA_CIERRE - 1)
                minuto = rng.randint(0, 59)
                seg    = rng.randint(0, 59)
                dt     = datetime(dia.year, dia.month, dia.day, hora, minuto, seg, tzinfo=TZ)

                # Cantidad base — ocasionalmente compra bulk
                cantidad = min(rng.randint(1, _MAX_UNIDADES[abc]), stock[key])
                if rng.random() < _PROB_BULK:
                    cantidad = min(cantidad * rng.randint(4, 8), stock[key])

                markup = rng.uniform(m_min, m_max)
                precio = round(costo_hist * (1 + markup) / 100) * 100

                # Error de digitación en precio (~0.5%)
                if rng.random() < _PROB_PRECIO_ERROR:
                    precio = precio * (0.1 if rng.random() < 0.5 else 10)

                # Costo nulo (~5%) — no registrado en el momento del ticket
                costo_val = None if rng.random() < _PROB_COSTO_NULL else float(costo_hist)

                ventas.append({
                    "fecha_hora": dt.isoformat(),
                    "sku":        prod["sku"],
                    "id_sede":    sede["id_sede"],
                    "cantidad":   cantidad,
                    "precio":     float(precio),
                    "costo":      costo_val,
                })
                stock[key] -= cantidad

    return ventas


# ─────────────────────────────────────────────────────────────────────────────
# 7. MAIN
# ─────────────────────────────────────────────────────────────────────────────
def main() -> None:
    log.info("=== Almacén Pyme — Generador de Datos %s===",
             "[DRY-RUN] " if DRY_RUN else "")
    log.info("Periodo configurado: %s → %s", FECHA_INICIO, FECHA_FIN)

    client      = get_client()
    productos   = build_productos()
    inventarios = build_inventarios_iniciales(productos)

    # ── 7.1  Maestros ────────────────────────────────────────────────────────
    cargar_maestros(client, productos, inventarios)

    # ── 7.2  Detectar rango de carga ─────────────────────────────────────────
    ultima_fecha = get_ultima_fecha(client)

    if ultima_fecha is None:
        fecha_desde = FECHA_INICIO
        log.info("Primera ejecución — BACKFILL desde %s", FECHA_INICIO)
    elif ultima_fecha >= FECHA_FIN:
        log.info("Datos al día (%s). Sin cambios.", ultima_fecha)
        return
    else:
        fecha_desde = ultima_fecha + timedelta(days=1)
        log.info("Incremental — %d día(s) pendiente(s) desde %s",
                 (FECHA_FIN - ultima_fecha).days, fecha_desde)

    # ── 7.3  Cargar stock ─────────────────────────────────────────────────────
    if ultima_fecha is None:
        stock = {(inv["sku"], inv["id_sede"]): inv["stock_fisico"] for inv in inventarios}
    else:
        stock = cargar_stock_actual(client)

    # ── 7.4  Generar e insertar ventas día a día ──────────────────────────────
    rng    = random.Random(SEED + 10)
    rng_np = np.random.default_rng(SEED + 10)
    buffer: list[dict] = []
    dia = fecha_desde
    dias = 0

    while dia <= FECHA_FIN:
        buffer.extend(generar_ventas_dia(dia, productos, stock, rng, rng_np))
        dias += 1

        if len(buffer) >= BATCH_SIZE:
            _batch_insert(client, "usr_ventas", buffer)
            buffer.clear()

        if dias % 30 == 0:
            log.info("  Progreso: %d días procesados (último: %s, buffer: %d)",
                     dias, dia, len(buffer))

        dia += timedelta(days=1)

    if buffer:
        _batch_insert(client, "usr_ventas", buffer)

    # ── 7.5  Sincronizar stock final ──────────────────────────────────────────
    sincronizar_stocks(client, stock, productos)

    log.info("=== Completado. %d días procesados. ===", dias)


if __name__ == "__main__":
    main()
