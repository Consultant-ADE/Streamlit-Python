"""
============================================================
COASTING ENGINE LBTS — Sheetmetal Production Cost Calculator
============================================================
Hasil pemetaan rumus dari file: Mock_Data_LBTS_v6.xlsx

UPDATE v2:
  + Tambah kolom identitas: PON, SO, Item Code, AgaID
  + Tambah Actual Qty untuk fulfillment rate akurat
  + Tambah Jenis Material (MS/SS)
  + Tambah Workplace ID & Workplace per proses
  + Fulfillment rate pakai Actual Qty yang benar

Sheet yang dipetakan:
  - Harga Proses   → TARIF
  - Programming    → hitung_biaya_programming()
  - Laser          → hitung_biaya_laser()
  - Bending        → hitung_biaya_bending()
  - Welding        → hitung_biaya_welding()
  - Finishing      → hitung_biaya_finishing()
  - Rekap Total    → hitung_total_biaya()
============================================================
"""

# ============================================================
# TARIF REFERENSI — dari sheet "Harga Proses"
# ============================================================

TARIF = {
    "programming": 150_000,    # Rp/jam
    "laser":     1_000_000,    # Rp/jam
    "bending":     600_000,    # Rp/jam
    "welding":     250_000,    # Rp/jam
    "finishing":   250_000,    # Rp/jam
    "material":     23_000,    # Rp/kg
}

# Workplace ID per proses (dari sheet Excel)
WORKPLACE = {
    "programming": {"id": 106, "nama": "Programming"},
    "laser":       {"id": 133, "nama": "TruLaser1030_L94"},
    "bending":     {"id": 75,  "nama": "Bending"},
    "welding":     {"id": 72,  "nama": "Welding"},
    "finishing":   {"id": 45,  "nama": "Finishing"},
}

# Kode urutan proses
KODE_URUTAN = {
    "programming": 10,
    "laser":       20,
    "bending":     40,
    "welding":     50,
    "finishing":   60,
}


# ============================================================
# RUMUS INTI
# ============================================================

def hitung_biaya_proses(lead_time_jam: float, harga_per_jam: float) -> float:
    """Biaya Proses = Lead Time × Harga/Jam"""
    return lead_time_jam * harga_per_jam


def hitung_biaya_material(weight_per_unit: float, target_qty: int) -> dict:
    """
    Total Weight   = Weight/Unit × Target Qty
    Biaya Material = Total Weight × Rp23.000/kg
    """
    total_weight   = weight_per_unit * target_qty
    biaya_material = total_weight * TARIF["material"]
    return {
        "total_weight":   round(total_weight, 5),
        "biaya_material": round(biaya_material, 2),
    }


def hitung_fulfillment_rate(actual_qty: int, target_qty: int) -> float:
    """% Fulfillment = Actual Qty ÷ Target Qty × 100"""
    if target_qty == 0:
        return 0.0
    return round((actual_qty / target_qty) * 100, 2)


# ============================================================
# HITUNG PER PROSES
# ============================================================

def hitung_biaya_programming(lead_time_jam: float) -> dict:
    biaya = hitung_biaya_proses(lead_time_jam, TARIF["programming"])
    return {
        "proses":        "Programming",
        "workplace_id":  WORKPLACE["programming"]["id"],
        "workplace":     WORKPLACE["programming"]["nama"],
        "kode_urutan":   KODE_URUTAN["programming"],
        "lead_time":     lead_time_jam,
        "harga_per_jam": TARIF["programming"],
        "biaya_proses":  round(biaya, 2),
    }


def hitung_biaya_laser(lead_time_jam: float) -> dict:
    biaya = hitung_biaya_proses(lead_time_jam, TARIF["laser"])
    return {
        "proses":        "TruLaser1030_L94",
        "workplace_id":  WORKPLACE["laser"]["id"],
        "workplace":     WORKPLACE["laser"]["nama"],
        "kode_urutan":   KODE_URUTAN["laser"],
        "lead_time":     lead_time_jam,
        "harga_per_jam": TARIF["laser"],
        "biaya_proses":  round(biaya, 2),
    }


def hitung_biaya_bending(lead_time_jam: float) -> dict:
    biaya = hitung_biaya_proses(lead_time_jam, TARIF["bending"])
    return {
        "proses":        "Bending",
        "workplace_id":  WORKPLACE["bending"]["id"],
        "workplace":     WORKPLACE["bending"]["nama"],
        "kode_urutan":   KODE_URUTAN["bending"],
        "lead_time":     lead_time_jam,
        "harga_per_jam": TARIF["bending"],
        "biaya_proses":  round(biaya, 2),
    }


def hitung_biaya_welding(lead_time_jam: float) -> dict:
    biaya = hitung_biaya_proses(lead_time_jam, TARIF["welding"])
    return {
        "proses":        "Welding",
        "workplace_id":  WORKPLACE["welding"]["id"],
        "workplace":     WORKPLACE["welding"]["nama"],
        "kode_urutan":   KODE_URUTAN["welding"],
        "lead_time":     lead_time_jam,
        "harga_per_jam": TARIF["welding"],
        "biaya_proses":  round(biaya, 2),
    }


def hitung_biaya_finishing(lead_time_jam: float) -> dict:
    biaya = hitung_biaya_proses(lead_time_jam, TARIF["finishing"])
    return {
        "proses":        "Finishing",
        "workplace_id":  WORKPLACE["finishing"]["id"],
        "workplace":     WORKPLACE["finishing"]["nama"],
        "kode_urutan":   KODE_URUTAN["finishing"],
        "lead_time":     lead_time_jam,
        "harga_per_jam": TARIF["finishing"],
        "biaya_proses":  round(biaya, 2),
    }


# ============================================================
# FUNGSI UTAMA — REKAP TOTAL
# ============================================================

def hitung_total_biaya(item: dict) -> dict:
    """
    Fungsi utama: menghitung total biaya produksi per item.

    INPUT (dict) — UPDATE v2:
        # Identitas (baru)
        pon_indukan     : str   — nomor PON indukan
        so              : str   — Sales Order number
        pon             : str   — Production Order Number
        artikel_id      : int   — ID artikel internal
        item_code       : str   — kode unik part
        jenis_material  : str   — MS / SS / dll

        # Identitas lama
        item_name       : str
        customer        : str
        target_qty      : int
        actual_qty      : int   — qty aktual (BARU, untuk fulfillment rate akurat)
        weight_per_unit : float

        # Lead time proses
        jam_programming : float
        jam_laser       : float
        jam_bending     : float
        jam_welding     : float
        jam_finishing   : float

    OUTPUT (dict):
        Semua hasil kalkulasi lengkap
    """

    # Hitung tiap proses
    prog  = hitung_biaya_programming(item["jam_programming"])
    laser = hitung_biaya_laser(item["jam_laser"])
    bend  = hitung_biaya_bending(item["jam_bending"])
    weld  = hitung_biaya_welding(item["jam_welding"])
    fin   = hitung_biaya_finishing(item["jam_finishing"])
    mat   = hitung_biaya_material(item["weight_per_unit"], item["target_qty"])

    # Rekap total
    total_biaya_proses   = (
        prog["biaya_proses"]  +
        laser["biaya_proses"] +
        bend["biaya_proses"]  +
        weld["biaya_proses"]  +
        fin["biaya_proses"]
    )
    total_biaya_produksi = total_biaya_proses + mat["biaya_material"]
    biaya_per_unit       = total_biaya_produksi / item["target_qty"]
    biaya_per_kg         = total_biaya_produksi / mat["total_weight"]

    # Waktu
    total_jam   = (
        item["jam_programming"] + item["jam_laser"] +
        item["jam_bending"]     + item["jam_welding"] +
        item["jam_finishing"]
    )
    jam_per_kg   = total_jam / mat["total_weight"]
    jam_per_unit = total_jam / item["target_qty"]

    # Fulfillment rate — pakai actual_qty (UPDATE v2)
    actual_qty       = item.get("actual_qty", item["target_qty"])
    fulfillment_rate = hitung_fulfillment_rate(actual_qty, item["target_qty"])

    # Analisis kontribusi
    pct_proses   = round(total_biaya_proses   / total_biaya_produksi * 100, 2)
    pct_material = round(mat["biaya_material"] / total_biaya_produksi * 100, 2)
    komponen_dominan = "Biaya Proses" if pct_proses > pct_material else "Biaya Material"

    return {
        # ── Identitas (UPDATE v2) ──────────────────────────
        "pon_indukan":    item.get("pon_indukan", ""),
        "so":             item.get("so", ""),
        "pon":            item.get("pon", ""),
        "artikel_id":     item.get("artikel_id", 0),
        "item_code":      item.get("item_code", ""),
        "item_name":      item["item_name"],
        "customer":       item["customer"],
        "jenis_material": item.get("jenis_material", "MS"),
        "material":       item.get("material", ""),

        # ── Qty ───────────────────────────────────────────
        "target_qty":     item["target_qty"],
        "actual_qty":     actual_qty,
        "total_weight":   mat["total_weight"],
        "weight_per_unit":item["weight_per_unit"],

        # ── Biaya per proses ──────────────────────────────
        "biaya_programming": prog["biaya_proses"],
        "biaya_laser":       laser["biaya_proses"],
        "biaya_bending":     bend["biaya_proses"],
        "biaya_welding":     weld["biaya_proses"],
        "biaya_finishing":   fin["biaya_proses"],

        # ── Total ─────────────────────────────────────────
        "total_biaya_proses":    round(total_biaya_proses, 2),
        "biaya_material":        mat["biaya_material"],
        "total_biaya_produksi":  round(total_biaya_produksi, 2),

        # ── Per unit & per kg ─────────────────────────────
        "biaya_per_unit": round(biaya_per_unit, 2),
        "biaya_per_kg":   round(biaya_per_kg, 2),

        # ── Waktu ─────────────────────────────────────────
        "total_jam":    round(total_jam, 5),
        "jam_per_unit": round(jam_per_unit, 5),
        "jam_per_kg":   round(jam_per_kg, 5),

        # ── Fulfillment (UPDATE v2) ───────────────────────
        "fulfillment_rate": fulfillment_rate,

        # ── Analisis ──────────────────────────────────────
        "pct_biaya_proses":   pct_proses,
        "pct_biaya_material": pct_material,
        "komponen_dominan":   komponen_dominan,

        # ── Workplace info (UPDATE v2) ────────────────────
        "workplace_programming": WORKPLACE["programming"]["nama"],
        "workplace_laser":       WORKPLACE["laser"]["nama"],
        "workplace_bending":     WORKPLACE["bending"]["nama"],
        "workplace_welding":     WORKPLACE["welding"]["nama"],
        "workplace_finishing":   WORKPLACE["finishing"]["nama"],
    }


# ============================================================
# VALIDASI — cek hasil vs Excel asli
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("VALIDASI: Hasil Python vs Excel Asli (v2)")
    print("=" * 60)

    test_cases = [
        {
            "pon_indukan":    "261200002-008",
            "so":             "261200002",
            "pon":            "261200002-008-01",
            "artikel_id":     81091,
            "item_code":      "DMK-00025-001-01",
            "item_name":      "BOX AKI",
            "customer":       "PT. DAPUR MAMA KUSTOM",
            "target_qty":     15,
            "actual_qty":     15,
            "weight_per_unit":0.29651,
            "material":       "St37-10",
            "jenis_material": "MS",
            "jam_programming":0.02667,
            "jam_laser":      0.1185,
            "jam_bending":    0.175,
            "jam_welding":    2.6,
            "jam_finishing":  1.35,
            "_expected_total":    1_317_296.45,
            "_expected_per_unit": 87_819.76,
            "_expected_fulfillment": 100.0,
        },
        {
            "pon_indukan":    "261200003-005",
            "so":             "261200003",
            "pon":            "261200003-005-01",
            "artikel_id":     81092,
            "item_code":      "MJS-00031-002-01",
            "item_name":      "BRACKET MESIN",
            "customer":       "PT. MAJU JAYA STEEL",
            "target_qty":     20,
            "actual_qty":     19,
            "weight_per_unit":0.452,
            "material":       "St37-10",
            "jenis_material": "MS",
            "jam_programming":0.03,
            "jam_laser":      0.142,
            "jam_bending":    0.21,
            "jam_welding":    3.1,
            "jam_finishing":  1.6,
            "_expected_total":    1_655_420.0,
            "_expected_per_unit": 82_771.0,
            "_expected_fulfillment": 95.0,
        },
        {
            "pon_indukan":    "261200004-012",
            "so":             "261200004",
            "pon":            "261200004-012-01",
            "artikel_id":     81093,
            "item_code":      "SLG-00018-003-01",
            "item_name":      "PANEL COVER",
            "customer":       "PT. SURYA LOGAM",
            "target_qty":     10,
            "actual_qty":     10,
            "weight_per_unit":0.683,
            "material":       "St37-10",
            "jenis_material": "MS",
            "jam_programming":0.025,
            "jam_laser":      0.098,
            "jam_bending":    0.155,
            "jam_welding":    2.2,
            "jam_finishing":  1.1,
            "_expected_total":    1_176_840.0,
            "_expected_per_unit": 117_684.0,
            "_expected_fulfillment": 100.0,
        },
    ]

    semua_valid = True
    for tc in test_cases:
        expected_total       = tc.pop("_expected_total")
        expected_per_unit    = tc.pop("_expected_per_unit")
        expected_fulfillment = tc.pop("_expected_fulfillment")

        hasil = hitung_total_biaya(tc)
        ok = abs(hasil["total_biaya_produksi"] - expected_total) < 1.0

        status = "✅ VALID" if ok else "❌ SELISIH"
        if not ok:
            semua_valid = False

        print(f"\n{status} — {hasil['item_name']} ({hasil['item_code']})")
        print(f"  PON          : {hasil['pon']}")
        print(f"  Customer     : {hasil['customer']}")
        print(f"  Material     : {hasil['material']} ({hasil['jenis_material']})")
        print(f"  Qty          : {hasil['actual_qty']}/{hasil['target_qty']} unit")
        print(f"  Total Biaya  : Rp {hasil['total_biaya_produksi']:>15,.2f}  (Excel: Rp {expected_total:>15,.2f})")
        print(f"  Biaya/Unit   : Rp {hasil['biaya_per_unit']:>15,.2f}  (Excel: Rp {expected_per_unit:>15,.2f})")
        print(f"  Fulfillment  : {hasil['fulfillment_rate']}%  (Excel: {expected_fulfillment}%)")
        print(f"  Dominan      : {hasil['komponen_dominan']}")

    print("\n" + "=" * 60)
    if semua_valid:
        print("🎉 SEMUA HASIL COCOK DENGAN EXCEL ASLI!")
    else:
        print("⚠️  Ada selisih — cek rumus yang ditandai ❌")
    print("=" * 60)