"""
============================================================
UTILS — Helper Functions
Sistem Estimasi Biaya Produksi Sheetmetal — LBTS
============================================================
Berisi:
  - Format tampilan (Rupiah, persen, jam)
  - Validasi kolom Excel
  - Interpretasi efisiensi
  - Warna status untuk Streamlit
============================================================
"""

import pandas as pd


# ============================================================
# FORMAT TAMPILAN
# ============================================================

def format_rupiah(angka: float) -> str:
    """
    Format angka ke format Rupiah Indonesia.
    Contoh: 1317296.45 → "Rp 1.317.296,45"
    """
    try:
        return f"Rp {angka:,.0f}".replace(",", ".")
    except (TypeError, ValueError):
        return "Rp 0"


def format_persen(angka: float, desimal: int = 1) -> str:
    """
    Format angka ke persen.
    Contoh: 94.3 → "94.3%"
    """
    try:
        return f"{angka:.{desimal}f}%"
    except (TypeError, ValueError):
        return "0%"


def format_jam(jam: float) -> str:
    """
    Format jam ke string yang mudah dibaca.
    Contoh: 2.6 → "2 jam 36 menit"
             0.027 → "1 menit 37 detik"
    """
    try:
        total_menit = jam * 60
        if total_menit < 1:
            detik = int(total_menit * 60)
            return f"{detik} detik"
        elif total_menit < 60:
            menit = int(total_menit)
            detik = int((total_menit - menit) * 60)
            return f"{menit} menit {detik} detik" if detik > 0 else f"{menit} menit"
        else:
            jam_bulat = int(jam)
            sisa_menit = int((jam - jam_bulat) * 60)
            return f"{jam_bulat} jam {sisa_menit} menit" if sisa_menit > 0 else f"{jam_bulat} jam"
    except (TypeError, ValueError):
        return "0 menit"


def format_kg(kg: float) -> str:
    """
    Format berat ke kg dengan 3 desimal.
    Contoh: 4.44765 → "4.448 kg"
    """
    try:
        return f"{kg:.3f} kg"
    except (TypeError, ValueError):
        return "0 kg"


# ============================================================
# VALIDASI EXCEL
# ============================================================

KOLOM_WAJIB_REKAP = [
    "Item Name",
    "Customer",
    "Target Qty",
    "Biaya Programming",
    "Biaya Laser",
    "Biaya Bending",
    "Biaya Welding",
    "Biaya Finishing",
    "Total Biaya Proses",
    "Biaya Material",
    "TOTAL BIAYA PRODUKSI",
    "Biaya Per Unit",
]


def validasi_kolom_excel(df: pd.DataFrame) -> dict:
    """
    Validasi apakah DataFrame hasil baca Excel
    memiliki semua kolom yang dibutuhkan.

    Return dict:
        valid     : bool
        missing   : list kolom yang tidak ada
        pesan     : string pesan untuk ditampilkan ke user
    """
    kolom_ada = [str(k).strip() for k in df.columns.tolist()]
    kolom_hilang = [k for k in KOLOM_WAJIB_REKAP if k not in kolom_ada]

    if not kolom_hilang:
        return {
            "valid": True,
            "missing": [],
            "pesan": "Semua kolom wajib ditemukan."
        }
    else:
        return {
            "valid": False,
            "missing": kolom_hilang,
            "pesan": f"Kolom tidak ditemukan: {', '.join(kolom_hilang)}"
        }


def validasi_baris(row: dict) -> dict:
    """
    Validasi satu baris data RFQ sebelum dihitung.
    Cek: tidak kosong, qty > 0, jam > 0.

    Return dict:
        valid : bool
        errors: list pesan error
    """
    errors = []

    if not row.get("item_name"):
        errors.append("Item Name tidak boleh kosong")
    if not row.get("customer"):
        errors.append("Customer tidak boleh kosong")
    if not row.get("target_qty") or float(row.get("target_qty", 0)) <= 0:
        errors.append("Target Qty harus lebih dari 0")
    if not row.get("weight_per_unit") or float(row.get("weight_per_unit", 0)) <= 0:
        errors.append("Weight per unit harus lebih dari 0")

    for proses in ["jam_programming", "jam_laser", "jam_bending", "jam_welding", "jam_finishing"]:
        val = row.get(proses, 0)
        try:
            if float(val) < 0:
                errors.append(f"{proses} tidak boleh negatif")
        except (TypeError, ValueError):
            errors.append(f"{proses} harus berupa angka")

    return {
        "valid": len(errors) == 0,
        "errors": errors
    }


# ============================================================
# INTERPRETASI EFISIENSI
# ============================================================

def interpretasi_jam_per_kg(jam_per_kg: float) -> str:
    """
    Interpretasi nilai jam/kg menjadi label teks.
    """
    if jam_per_kg < 0.01:
        return "Sangat Efisien"
    elif jam_per_kg < 0.05:
        return "Efisien"
    elif jam_per_kg < 0.2:
        return "Normal"
    elif jam_per_kg < 0.4:
        return "Cukup Lama"
    else:
        return "Intensif"


def interpretasi_fulfillment(pct: float) -> str:
    """
    Interpretasi fulfillment rate menjadi label status.
    """
    if pct >= 100:
        return "Terpenuhi"
    elif pct >= 90:
        return "Hampir Terpenuhi"
    elif pct >= 75:
        return "Sebagian"
    else:
        return "Tidak Terpenuhi"


# ============================================================
# WARNA STATUS (untuk Streamlit st.metric & badge)
# ============================================================

def warna_fulfillment(pct: float) -> str:
    """
    Return warna untuk badge fulfillment rate di Streamlit.
    Dipakai dengan st.markdown atau st.badge.
    """
    if pct >= 100:
        return "green"
    elif pct >= 90:
        return "orange"
    else:
        return "red"


def delta_metrik(nilai_baru: float, nilai_lama: float, format_fn=None) -> str:
    """
    Hitung delta untuk st.metric().
    Contoh: nilai_baru=4200000, nilai_lama=3750000 → "+Rp 450.000"
    """
    delta = nilai_baru - nilai_lama
    if format_fn:
        return f"+{format_fn(delta)}" if delta >= 0 else format_fn(delta)
    return f"+{delta:.2f}" if delta >= 0 else f"{delta:.2f}"


# ============================================================
# HELPER BACA EXCEL
# ============================================================

def baca_sheet_rekap(file) -> pd.DataFrame:
    """
    Baca sheet 'Rekap Total per Barang' dari file Excel yang diupload.
    Skip baris header judul (baris 1), ambil mulai baris 2.

    Return: DataFrame bersih siap diproses
    """
    df = pd.read_excel(file, sheet_name="Rekap Total per Barang", header=1)
    df.columns = [str(c).strip() for c in df.columns]
    df = df.dropna(subset=["Item Name"])
    df = df[df["Item Name"].astype(str).str.strip() != ""]
    df = df[pd.to_numeric(df["Biaya Programming"], errors="coerce") > 1]
    return df.reset_index(drop=True)


def df_ke_list_item(df: pd.DataFrame) -> list:
    """
    Konversi DataFrame rekap ke list of dict
    yang siap dipakai oleh costing_engine.py.

    Mapping kolom Excel → key dict costing engine.
    """
    items = []
    for _, row in df.iterrows():
        try:
            item = {
                "item_name":       str(row.get("Item Name", "")).strip(),
                "customer":        str(row.get("Customer", "")).strip(),
                "target_qty":      int(float(row.get("Target Qty", 1))),
                "weight_per_unit": float(row.get("Weight/Unit (kg)", 0)),
                "jam_programming": float(row.get("Biaya Programming", 0)) / 150_000,
                "jam_laser":       float(row.get("Biaya Laser", 0)) / 1_000_000,
                "jam_bending":     float(row.get("Biaya Bending", 0)) / 600_000,
                "jam_welding":     float(row.get("Biaya Welding", 0)) / 250_000,
                "jam_finishing":   float(row.get("Biaya Finishing", 0)) / 250_000,
            }
            items.append(item)
        except (ValueError, TypeError):
            continue
    return items


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":
    print("=" * 50)
    print("TEST utils.py")
    print("=" * 50)

    print(f"format_rupiah(1317296.45) → {format_rupiah(1317296.45)}")
    print(f"format_persen(94.3)       → {format_persen(94.3)}")
    print(f"format_jam(2.6)           → {format_jam(2.6)}")
    print(f"format_jam(0.02667)       → {format_jam(0.02667)}")
    print(f"format_kg(4.44765)        → {format_kg(4.44765)}")

    print()
    print(f"interpretasi_jam_per_kg(0.96) → {interpretasi_jam_per_kg(0.96)}")
    print(f"interpretasi_jam_per_kg(0.03) → {interpretasi_jam_per_kg(0.03)}")
    print(f"interpretasi_fulfillment(100) → {interpretasi_fulfillment(100)}")
    print(f"interpretasi_fulfillment(87)  → {interpretasi_fulfillment(87)}")

    print()
    test_row = {
        "item_name": "BOX AKI",
        "customer": "PT. DAPUR MAMA",
        "target_qty": 15,
        "weight_per_unit": 0.29651,
        "jam_programming": 0.02667,
        "jam_laser": 0.1185,
        "jam_bending": 0.175,
        "jam_welding": 2.6,
        "jam_finishing": 1.35,
    }
    hasil_validasi = validasi_baris(test_row)
    print(f"validasi_baris(BOX AKI) → valid={hasil_validasi['valid']}")

    print()
    print("✅ Semua test utils.py selesai!")