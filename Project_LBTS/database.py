"""
============================================================
DATABASE.PY — Koneksi & Query MySQL
Sistem Estimasi Biaya Produksi Sheetmetal — LBTS
============================================================
Setup:
  1. Install XAMPP → Start MySQL
  2. Buka phpMyAdmin → buat database "db_rfq"
  3. Isi konfigurasi di bagian KONFIGURASI di bawah
  4. Jalankan: python database.py
     → tabel akan dibuat otomatis

Tabel yang dibuat:
  - t_rfq       : histori semua RFQ yang dihitung
  - t_tarif     : tarif harga proses (bisa diupdate)
============================================================
"""

import mysql.connector
from mysql.connector import Error
from datetime import datetime


# ============================================================
# KONFIGURASI — ISI INI KALAU MYSQL SUDAH SIAP
# ============================================================

DB_CONFIG = {
    "host":     "localhost",   # jangan diubah kalau pakai XAMPP
    "user":     "root",        # default XAMPP
    "password": "",            # default XAMPP kosong
    "database": "db_rfq",      # nama database yang dibuat di phpMyAdmin
    "port":     3306,          # default MySQL
}


# ============================================================
# KONEKSI
# ============================================================

def get_connection():
    """
    Buat koneksi ke MySQL.
    Return: connection object atau None kalau gagal.
    """
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        if conn.is_connected():
            return conn
    except Error as e:
        print(f"❌ Gagal koneksi ke MySQL: {e}")
        return None


def test_koneksi() -> bool:
    """
    Test apakah koneksi ke MySQL berhasil.
    Return: True kalau berhasil, False kalau gagal.
    """
    conn = get_connection()
    if conn:
        print("✅ Koneksi ke MySQL berhasil!")
        print(f"   Host     : {DB_CONFIG['host']}")
        print(f"   Database : {DB_CONFIG['database']}")
        conn.close()
        return True
    else:
        print("❌ Koneksi gagal. Pastikan XAMPP MySQL sudah dijalankan.")
        return False


# ============================================================
# SETUP TABEL — JALANKAN SEKALI SAAT PERTAMA KALI
# ============================================================

SQL_BUAT_TABEL_RFQ = """
CREATE TABLE IF NOT EXISTS t_rfq (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    tanggal             DATETIME        NOT NULL,

    -- Identitas (UPDATE v2)
    pon_indukan         VARCHAR(100)    DEFAULT '',
    so                  VARCHAR(100)    DEFAULT '',
    pon                 VARCHAR(100)    DEFAULT '',
    artikel_id          INT             DEFAULT 0,
    item_code           VARCHAR(100)    DEFAULT '',
    item_name           VARCHAR(255)    NOT NULL,
    customer            VARCHAR(255)    NOT NULL,
    material            VARCHAR(100)    DEFAULT '',
    jenis_material      VARCHAR(20)     DEFAULT 'MS',

    -- Qty (UPDATE v2)
    target_qty          INT             NOT NULL,
    actual_qty          INT             DEFAULT 0,
    weight_per_unit     FLOAT           DEFAULT 0,
    total_weight        FLOAT           NOT NULL,

    -- Biaya per proses
    biaya_programming   FLOAT           DEFAULT 0,
    biaya_laser         FLOAT           DEFAULT 0,
    biaya_bending       FLOAT           DEFAULT 0,
    biaya_welding       FLOAT           DEFAULT 0,
    biaya_finishing     FLOAT           DEFAULT 0,
    biaya_material      FLOAT           DEFAULT 0,

    -- Total
    total_biaya_proses  FLOAT           NOT NULL,
    total_biaya_produksi FLOAT          NOT NULL,
    biaya_per_unit      FLOAT           NOT NULL,
    biaya_per_kg        FLOAT           DEFAULT 0,

    -- Waktu
    total_jam           FLOAT           DEFAULT 0,
    jam_per_kg          FLOAT           DEFAULT 0,
    jam_per_unit        FLOAT           DEFAULT 0,

    -- Fulfillment & analisis (UPDATE v2)
    fulfillment_rate    FLOAT           DEFAULT 0,
    pct_biaya_proses    FLOAT           DEFAULT 0,
    pct_biaya_material  FLOAT           DEFAULT 0,
    komponen_dominan    VARCHAR(50)     DEFAULT '',

    created_at          TIMESTAMP       DEFAULT CURRENT_TIMESTAMP
)
"""

SQL_BUAT_TABEL_TARIF = """
CREATE TABLE IF NOT EXISTS t_tarif (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    nama_proses     VARCHAR(100)    NOT NULL UNIQUE,
    harga_per_jam   FLOAT           NOT NULL,
    satuan          VARCHAR(50)     DEFAULT 'Rp/jam',
    updated_at      TIMESTAMP       DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
)
"""

SQL_INSERT_TARIF_DEFAULT = """
INSERT IGNORE INTO t_tarif (nama_proses, harga_per_jam, satuan) VALUES
    ('programming',  150000,  'Rp/jam'),
    ('laser',       1000000,  'Rp/jam'),
    ('bending',      600000,  'Rp/jam'),
    ('welding',      250000,  'Rp/jam'),
    ('finishing',    250000,  'Rp/jam'),
    ('material',      23000,  'Rp/kg')
"""


def setup_database():
    """
    Buat semua tabel yang dibutuhkan.
    Aman dijalankan berkali-kali (IF NOT EXISTS).
    Jalankan ini sekali saat pertama kali setup.
    """
    conn = get_connection()
    if not conn:
        return False

    try:
        cursor = conn.cursor()

        cursor.execute(SQL_BUAT_TABEL_RFQ)
        print("✅ Tabel t_rfq siap")

        cursor.execute(SQL_BUAT_TABEL_TARIF)
        print("✅ Tabel t_tarif siap")

        cursor.execute(SQL_INSERT_TARIF_DEFAULT)
        conn.commit()
        print("✅ Tarif default berhasil dimasukkan")

        print("\n🎉 Database setup selesai! Semua tabel siap dipakai.")
        return True

    except Error as e:
        print(f"❌ Error setup database: {e}")
        return False

    finally:
        cursor.close()
        conn.close()


# ============================================================
# SIMPAN RFQ — dipanggil otomatis dari app.py
# ============================================================

def simpan_rfq(hasil: dict) -> bool:
    """
    Simpan satu hasil kalkulasi RFQ ke tabel t_rfq.
    Dipanggil otomatis setelah hitung_total_biaya() selesai.

    Parameter:
        hasil : dict output dari coasting_engine.hitung_total_biaya()

    Return: True kalau berhasil, False kalau gagal.
    """
    conn = get_connection()
    if not conn:
        return False

    sql = """
    INSERT INTO t_rfq (
        tanggal,
        pon_indukan, so, pon, artikel_id, item_code,
        item_name, customer, material, jenis_material,
        target_qty, actual_qty, weight_per_unit, total_weight,
        biaya_programming, biaya_laser, biaya_bending,
        biaya_welding, biaya_finishing, biaya_material,
        total_biaya_proses, total_biaya_produksi,
        biaya_per_unit, biaya_per_kg,
        total_jam, jam_per_kg, jam_per_unit,
        fulfillment_rate, pct_biaya_proses, pct_biaya_material, komponen_dominan
    ) VALUES (
        %s,
        %s, %s, %s, %s, %s,
        %s, %s, %s, %s,
        %s, %s, %s, %s,
        %s, %s, %s,
        %s, %s, %s,
        %s, %s,
        %s, %s,
        %s, %s, %s,
        %s, %s, %s, %s
    )
    """

    values = (
        datetime.now(),

        # Identitas (UPDATE v2)
        hasil.get("pon_indukan", ""),
        hasil.get("so", ""),
        hasil.get("pon", ""),
        hasil.get("artikel_id", 0),
        hasil.get("item_code", ""),
        hasil["item_name"],
        hasil["customer"],
        hasil.get("material", ""),
        hasil.get("jenis_material", "MS"),

        # Qty (UPDATE v2)
        hasil["target_qty"],
        hasil.get("actual_qty", hasil["target_qty"]),
        hasil.get("weight_per_unit", 0),
        hasil["total_weight"],

        # Biaya per proses
        hasil["biaya_programming"],
        hasil["biaya_laser"],
        hasil["biaya_bending"],
        hasil["biaya_welding"],
        hasil["biaya_finishing"],
        hasil["biaya_material"],

        # Total
        hasil["total_biaya_proses"],
        hasil["total_biaya_produksi"],
        hasil["biaya_per_unit"],
        hasil["biaya_per_kg"],

        # Waktu
        hasil["total_jam"],
        hasil["jam_per_kg"],
        hasil["jam_per_unit"],

        # Fulfillment & analisis (UPDATE v2)
        hasil.get("fulfillment_rate", 0),
        hasil["pct_biaya_proses"],
        hasil["pct_biaya_material"],
        hasil["komponen_dominan"],
    )

    try:
        cursor = conn.cursor()
        cursor.execute(sql, values)
        conn.commit()
        return True

    except Error as e:
        print(f"❌ Gagal simpan RFQ: {e}")
        return False

    finally:
        cursor.close()
        conn.close()


def simpan_banyak_rfq(hasil_list: list) -> dict:
    """
    Simpan banyak RFQ sekaligus (batch insert).
    Lebih efisien daripada simpan_rfq() satu per satu.

    Return dict:
        berhasil : int — jumlah yang berhasil disimpan
        gagal    : int — jumlah yang gagal
    """
    berhasil = 0
    gagal = 0

    for hasil in hasil_list:
        if simpan_rfq(hasil):
            berhasil += 1
        else:
            gagal += 1

    return {"berhasil": berhasil, "gagal": gagal}


# ============================================================
# AMBIL DATA — untuk halaman Histori & Ringkasan
# ============================================================

def get_semua_rfq() -> list:
    """
    Ambil semua data RFQ dari database.
    Return: list of dict, urut dari terbaru.
    """
    conn = get_connection()
    if not conn:
        return []

    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM t_rfq ORDER BY tanggal DESC")
        return cursor.fetchall()

    except Error as e:
        print(f"❌ Gagal ambil data: {e}")
        return []

    finally:
        cursor.close()
        conn.close()


def get_rfq_by_customer(customer: str) -> list:
    """
    Ambil semua RFQ dari customer tertentu.
    """
    conn = get_connection()
    if not conn:
        return []

    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM t_rfq WHERE customer = %s ORDER BY tanggal DESC",
            (customer,)
        )
        return cursor.fetchall()

    except Error as e:
        print(f"❌ Gagal ambil data: {e}")
        return []

    finally:
        cursor.close()
        conn.close()


def get_summary() -> dict:
    """
    Ambil data summary untuk halaman Ringkasan & Power BI.
    Return dict berisi KPI utama.
    """
    conn = get_connection()
    if not conn:
        return {}

    try:
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                COUNT(*)                        AS total_rfq,
                SUM(total_biaya_produksi)       AS total_biaya,
                AVG(biaya_per_unit)             AS avg_per_unit,
                AVG(biaya_welding /
                    total_biaya_produksi * 100) AS avg_pct_welding,
                MAX(total_biaya_produksi)       AS biaya_tertinggi,
                MIN(total_biaya_produksi)       AS biaya_terendah
            FROM t_rfq
        """)
        return cursor.fetchone()

    except Error as e:
        print(f"❌ Gagal ambil summary: {e}")
        return {}

    finally:
        cursor.close()
        conn.close()


def get_top_customers(limit: int = 5) -> list:
    """
    Ambil top customer berdasarkan jumlah RFQ.
    """
    conn = get_connection()
    if not conn:
        return []

    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT
                customer,
                COUNT(*)                    AS jumlah_rfq,
                SUM(total_biaya_produksi)   AS total_biaya
            FROM t_rfq
            GROUP BY customer
            ORDER BY jumlah_rfq DESC
            LIMIT %s
        """, (limit,))
        return cursor.fetchall()

    except Error as e:
        print(f"❌ Gagal ambil top customers: {e}")
        return []

    finally:
        cursor.close()
        conn.close()


def get_tren_bulanan() -> list:
    """
    Ambil tren total biaya per bulan.
    Dipakai untuk line chart di Power BI & Streamlit.
    """
    conn = get_connection()
    if not conn:
        return []

    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT
                DATE_FORMAT(tanggal, '%Y-%m')   AS bulan,
                COUNT(*)                        AS jumlah_rfq,
                SUM(total_biaya_produksi)       AS total_biaya,
                AVG(biaya_per_unit)             AS avg_per_unit
            FROM t_rfq
            GROUP BY DATE_FORMAT(tanggal, '%Y-%m')
            ORDER BY bulan ASC
        """)
        return cursor.fetchall()

    except Error as e:
        print(f"❌ Gagal ambil tren: {e}")
        return []

    finally:
        cursor.close()
        conn.close()


# ============================================================
# UPDATE TARIF — dari halaman Pengaturan di Streamlit
# ============================================================

def get_tarif() -> dict:
    """
    Ambil semua tarif dari database.
    Return dict: {"programming": 150000, "laser": 1000000, ...}
    """
    conn = get_connection()
    if not conn:
        return {}

    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT nama_proses, harga_per_jam FROM t_tarif")
        rows = cursor.fetchall()
        return {r["nama_proses"]: r["harga_per_jam"] for r in rows}

    except Error as e:
        print(f"❌ Gagal ambil tarif: {e}")
        return {}

    finally:
        cursor.close()
        conn.close()


def update_tarif(nama_proses: str, harga_baru: float) -> bool:
    """
    Update harga tarif proses tertentu.
    Contoh: update_tarif("welding", 300000)
    """
    conn = get_connection()
    if not conn:
        return False

    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE t_tarif SET harga_per_jam = %s WHERE nama_proses = %s",
            (harga_baru, nama_proses)
        )
        conn.commit()
        return cursor.rowcount > 0

    except Error as e:
        print(f"❌ Gagal update tarif: {e}")
        return False

    finally:
        cursor.close()
        conn.close()


# ============================================================
# EXPORT UNTUK POWER BI
# ============================================================

def export_csv_untuk_powerbi(path: str = "rfq_export.csv"):
    """
    Export semua data RFQ ke CSV.
    File ini dibaca oleh Power BI saat refresh.

    Jalankan manual atau jadwalkan otomatis.
    """
    import csv

    data = get_semua_rfq()
    if not data:
        print("Tidak ada data untuk diexport.")
        return False

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)

    print(f"✅ Export selesai → {path} ({len(data)} baris)")
    return True


# ============================================================
# MAIN — JALANKAN UNTUK SETUP DATABASE
# ============================================================

if __name__ == "__main__":
    print("=" * 55)
    print("DATABASE SETUP — Sistem LBTS")
    print("=" * 55)
    print()

    print("1. Test koneksi...")
    if test_koneksi():
        print()
        print("2. Setup tabel...")
        setup_database()
        print()
        print("=" * 55)
        print("✅ Database siap! Sekarang jalankan: streamlit run app.py")
        print("=" * 55)
    else:
        print()
        print("=" * 55)
        print("⚠️  LANGKAH YANG HARUS DILAKUKAN:")
        print("   1. Buka XAMPP Control Panel")
        print("   2. Klik START di baris MySQL")
        print("   3. Buka http://localhost/phpmyadmin")
        print("   4. Buat database baru bernama: db_rfq")
        print("   5. Jalankan ulang: python database.py")
        print("=" * 55)