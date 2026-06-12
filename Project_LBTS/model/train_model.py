"""
============================================================
TRAIN_MODEL.PY — Machine Learning Training
Sistem Estimasi Biaya Produksi Sheetmetal — LBTS
============================================================
Fase 4 — Bonus (jalankan setelah Fase 1-3 selesai)

Cara pakai:
  Mode 1 — Pakai Mock Data (untuk demo/belajar):
    python train_model.py --mode mock

  Mode 2 — Pakai data dari MySQL (untuk production):
    python train_model.py --mode db

Output:
  model/model.pkl          ← model terlatih
  model/scaler.pkl         ← scaler normalisasi
  model/hasil_training.png ← grafik feature importance
  model/laporan_model.txt  ← laporan akurasi lengkap

Catatan:
  - Mock data hanya 50 baris → akurasi rendah, wajar
  - Data nyata dari MySQL butuh minimal 500+ baris
  - Semakin banyak data → semakin akurat model
============================================================
"""

import os
import sys
import argparse
import pickle
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)


# ============================================================
# KONFIGURASI
# ============================================================

MOCK_DATA_PATH  = "tests/Mock_Data_LBTS_v6.xlsx"
MODEL_DIR       = "model"
MODEL_PATH      = os.path.join(MODEL_DIR, "model.pkl")
SCALER_PATH     = os.path.join(MODEL_DIR, "scaler.pkl")
GRAFIK_PATH     = os.path.join(MODEL_DIR, "hasil_training.png")
LAPORAN_PATH    = os.path.join(MODEL_DIR, "laporan_model.txt")

# Fitur input yang dipakai untuk prediksi
FITUR = [
    "Biaya Programming",
    "Biaya Laser",
    "Biaya Bending",
    "Biaya Welding",
    "Biaya Finishing",
    "Biaya Material",
    "Target Qty",
]

# Target yang diprediksi
TARGET = "Biaya Per Unit"


# ============================================================
# LOAD DATA
# ============================================================

def load_data_mock() -> pd.DataFrame:
    """
    Load data dari file Excel mock untuk demo & testing.
    Gunakan ini saat database belum punya cukup data.
    """
    print("Membaca data dari Mock Excel...")

    # Coba beberapa path
    paths = [
        MOCK_DATA_PATH,
        "Mock_Data_LBTS_v6.xlsx",
        "Mock_Data_LBTS_v6__1_.xlsx",
    ]

    df = None
    for path in paths:
        if os.path.exists(path):
            df = pd.read_excel(path, sheet_name="Rekap Total per Barang", header=1)
            print(f"   File ditemukan: {path}")
            break

    if df is None:
        print("   File mock tidak ditemukan!")
        print("   Pastikan Mock_Data_LBTS_v6.xlsx ada di folder tests/")
        sys.exit(1)

    df.columns = [str(c).strip() for c in df.columns]
    # Hapus baris yang kolom numerik utamanya tidak valid
    df["Biaya Programming"] = pd.to_numeric(df["Biaya Programming"], errors="coerce")
    df["Biaya Laser"]       = pd.to_numeric(df["Biaya Laser"],       errors="coerce")
    df["Biaya Per Unit"]    = pd.to_numeric(df["Biaya Per Unit"],    errors="coerce")
    df["Target Qty"]        = pd.to_numeric(df["Target Qty"],        errors="coerce")
    df = df.dropna(subset=["Biaya Programming", "Biaya Per Unit"])
    df = df.reset_index(drop=True)

    print(f"   Total data: {len(df)} baris")
    return df


def load_data_mysql() -> pd.DataFrame:
    """
    Load data dari MySQL database.
    Gunakan ini saat database sudah punya data histori nyata.
    """
    print("Membaca data dari MySQL...")

    try:
        from database import get_semua_rfq
        data = get_semua_rfq()

        if not data:
            print("   Database kosong! Belum ada data RFQ.")
            print("   Jalankan app dulu dan input beberapa RFQ.")
            sys.exit(1)

        df = pd.DataFrame(data)

        # Rename kolom dari DB ke nama yang dipakai ML
        df = df.rename(columns={
            "biaya_programming": "Biaya Programming",
            "biaya_laser":       "Biaya Laser",
            "biaya_bending":     "Biaya Bending",
            "biaya_welding":     "Biaya Welding",
            "biaya_finishing":   "Biaya Finishing",
            "biaya_material":    "Biaya Material",
            "target_qty":        "Target Qty",
            "biaya_per_unit":    "Biaya Per Unit",
        })

        print(f"   Data dari MySQL: {len(df)} baris")

        if len(df) < 50:
            print(f"   Data hanya {len(df)} baris — akurasi mungkin rendah")
            print("   Idealnya minimal 500 baris untuk akurasi yang baik")

        return df

    except ImportError:
        print("    database.py tidak ditemukan!")
        sys.exit(1)
    except Exception as e:
        print(f"   Gagal load dari MySQL: {e}")
        sys.exit(1)


# ============================================================
# PREPROCESSING
# ============================================================

def preprocessing(df: pd.DataFrame) -> tuple:
    """
    Siapkan data untuk training:
    1. Pilih kolom fitur dan target
    2. Handle missing values
    3. Split train/test
    4. Normalisasi fitur

    Return: X_train, X_test, y_train, y_test, scaler, fitur_tersedia
    """
    print("\n🔧 Preprocessing data...")

    # Cek fitur yang tersedia
    fitur_tersedia = [f for f in FITUR if f in df.columns]
    fitur_hilang   = [f for f in FITUR if f not in df.columns]

    if fitur_hilang:
        print(f"   Fitur tidak ditemukan: {fitur_hilang}")
        print(f"   Melanjutkan dengan fitur: {fitur_tersedia}")

    if TARGET not in df.columns:
        print(f"   Kolom target '{TARGET}' tidak ditemukan!")
        sys.exit(1)

    # Ambil fitur & target
    X = df[fitur_tersedia].copy()
    y = df[TARGET].copy()

    # Handle missing values
    X = X.fillna(0)
    y = y.fillna(y.median())

    # Hapus outlier ekstrem (opsional — hati-hati dengan data kecil)
    if len(df) > 100:
        q_low  = y.quantile(0.01)
        q_high = y.quantile(0.99)
        mask   = (y >= q_low) & (y <= q_high)
        X, y   = X[mask], y[mask]
        print(f"   Outlier dihapus: {(~mask).sum()} baris")

    # Split train/test
    n = len(X)
    if n < 10:
        X_arr = X.values; y_arr = y.values
        X_train, X_test, y_train, y_test = X_arr, X_arr, y_arr, y_arr
        print(f"   Data sangat kecil ({n} baris) — test set = train set")
    else:
        test_size = 0.2 if n >= 20 else 0.15
        Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=test_size, random_state=42)
        X_train = Xtr.values; X_test = Xte.values
        y_train = ytr.values; y_test = yte.values

    # Normalisasi
    scaler  = StandardScaler()
    X_train = scaler.fit_transform(X_train)
    X_test  = scaler.transform(X_test)

    print(f"   Train: {len(X_train)} baris | Test: {len(X_test)} baris")
    print(f"   Fitur dipakai: {fitur_tersedia}")

    return X_train, X_test, y_train, y_test, scaler, fitur_tersedia


# ============================================================
# TRAINING
# ============================================================

def training(X_train, y_train, X_test, y_test) -> tuple:
    """
    Training 2 model dan pilih yang terbaik:
    1. Random Forest
    2. Gradient Boosting

    Return: model_terbaik, nama_model, hasil_evaluasi
    """
    print("\nTraining model...")

    models = {
        "Random Forest": RandomForestRegressor(
            n_estimators=100,
            max_depth=10,
            min_samples_split=2,
            min_samples_leaf=1,
            random_state=42,
            n_jobs=-1
        ),
        "Gradient Boosting": GradientBoostingRegressor(
            n_estimators=100,
            learning_rate=0.1,
            max_depth=5,
            random_state=42
        ),
    }

    hasil = {}
    for nama, model in models.items():
        print(f"   Training {nama}...")

        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)

        r2  = r2_score(y_test, y_pred)
        mae = mean_absolute_error(y_test, y_pred)
        mse = mean_squared_error(y_test, y_pred)
        rmse = np.sqrt(mse)

        # Cross validation (skip kalau data terlalu kecil)
        if len(X_train) >= 10:
            cv_scores = cross_val_score(model, X_train, y_train, cv=min(5, len(X_train)//2), scoring='r2')
            cv_mean = cv_scores.mean()
        else:
            cv_mean = r2

        hasil[nama] = {
            "model": model,
            "r2":    r2,
            "mae":   mae,
            "rmse":  rmse,
            "cv":    cv_mean,
        }

        print(f"      R² Score : {r2*100:.1f}%")
        print(f"      MAE      : Rp {mae:,.0f}")
        print(f"      RMSE     : Rp {rmse:,.0f}")
        print(f"      CV Score : {cv_mean*100:.1f}%")

    # Pilih model terbaik berdasarkan R²
    model_terbaik_nama = max(hasil, key=lambda k: hasil[k]["r2"])
    model_terbaik      = hasil[model_terbaik_nama]["model"]

    print(f"\n   Model terbaik: {model_terbaik_nama}")
    return model_terbaik, model_terbaik_nama, hasil


# ============================================================
# EVALUASI & VISUALISASI
# ============================================================

def buat_grafik(model, fitur_tersedia: list, hasil: dict):
    """
    Buat grafik feature importance dan simpan ke file PNG.
    """
    print("\nMembuat grafik...")

    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    fig.suptitle("Hasil Training Model ML — Prediksi Biaya Produksi", fontsize=14, fontweight='bold')

    # --- Grafik 1: Feature Importance ---
    ax1 = axes[0]
    if hasattr(model, 'feature_importances_'):
        importance = pd.DataFrame({
            'Fitur':      fitur_tersedia,
            'Importance': model.feature_importances_
        }).sort_values('Importance', ascending=True)

        colors = ['#534AB7' if i == len(importance)-1 else '#AFA9EC'
                  for i in range(len(importance))]

        ax1.barh(importance['Fitur'], importance['Importance'], color=colors)
        ax1.set_title('Feature Importance\n(Fitur paling berpengaruh)', fontsize=11)
        ax1.set_xlabel('Importance Score')

        for bar, val in zip(ax1.patches, importance['Importance']):
            ax1.text(val + 0.001, bar.get_y() + bar.get_height()/2,
                     f'{val:.4f}', va='center', fontsize=9)

    # --- Grafik 2: Perbandingan Akurasi Model ---
    ax2 = axes[1]
    nama_models = list(hasil.keys())
    r2_scores   = [hasil[n]['r2'] * 100 for n in nama_models]
    colors2     = ['#534AB7', '#1D9E75']

    bars = ax2.bar(nama_models, r2_scores, color=colors2, width=0.4)
    ax2.set_title('Perbandingan R² Score\n(semakin tinggi = semakin akurat)', fontsize=11)
    ax2.set_ylabel('R² Score (%)')
    ax2.set_ylim(0, 110)

    for bar, val in zip(bars, r2_scores):
        ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1,
                 f'{val:.1f}%', ha='center', fontsize=11, fontweight='bold')

    plt.tight_layout()
    plt.savefig(GRAFIK_PATH, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"   Grafik disimpan → {GRAFIK_PATH}")


def buat_laporan(model_nama: str, hasil: dict, fitur_tersedia: list):
    """
    Buat laporan teks lengkap hasil training.
    """
    laporan = []
    laporan.append("=" * 55)
    laporan.append("LAPORAN TRAINING MODEL ML — SISTEM LBTS")
    laporan.append("=" * 55)
    laporan.append("")

    for nama, h in hasil.items():
        terbaik = "← TERPILIH" if nama == model_nama else ""
        laporan.append(f"Model: {nama} {terbaik}")
        laporan.append(f"  R² Score  : {h['r2']*100:.2f}%")
        laporan.append(f"  MAE       : Rp {h['mae']:,.0f}")
        laporan.append(f"  RMSE      : Rp {h['rmse']:,.0f}")
        laporan.append(f"  CV Score  : {h['cv']*100:.2f}%")
        laporan.append("")

    laporan.append(f"Fitur yang dipakai:")
    for f in fitur_tersedia:
        laporan.append(f"  - {f}")
    laporan.append("")
    laporan.append(f"Target prediksi : {TARGET}")
    laporan.append("")
    laporan.append("Interpretasi R² Score:")
    laporan.append("  > 90% → Sangat akurat")
    laporan.append("  > 75% → Akurat")
    laporan.append("  > 60% → Cukup akurat")
    laporan.append("  < 60% → Kurang akurat (tambah data)")
    laporan.append("")
    laporan.append("  Catatan:")
    laporan.append("  Akurasi akan meningkat dengan data historis")
    laporan.append("  lebih banyak dari database MySQL.")
    laporan.append("=" * 55)

    with open(LAPORAN_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(laporan))

    print(f"   Laporan disimpan → {LAPORAN_PATH}")
    print()
    print("\n".join(laporan))


# ============================================================
# SIMPAN & LOAD MODEL
# ============================================================

def simpan_model(model, scaler):
    """Simpan model dan scaler ke file .pkl"""
    os.makedirs(MODEL_DIR, exist_ok=True)

    with open(MODEL_PATH,  "wb") as f: pickle.dump(model,  f)
    with open(SCALER_PATH, "wb") as f: pickle.dump(scaler, f)

    print(f"\nModel disimpan → {MODEL_PATH}")
    print(f"Scaler disimpan → {SCALER_PATH}")


def load_model():
    """
    Load model dan scaler yang sudah ditraining.
    Dipakai oleh app.py untuk prediksi cepat.
    """
    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError(f"Model tidak ditemukan: {MODEL_PATH}")
    if not os.path.exists(SCALER_PATH):
        raise FileNotFoundError(f"Scaler tidak ditemukan: {SCALER_PATH}")

    with open(MODEL_PATH,  "rb") as f: model  = pickle.load(f)
    with open(SCALER_PATH, "rb") as f: scaler = pickle.load(f)

    return model, scaler


# ============================================================
# PREDIKSI CEPAT — dipanggil dari app.py
# ============================================================

def prediksi_biaya(input_data: dict) -> dict:
    """
    Prediksi biaya per unit untuk RFQ baru.
    Dipanggil dari app.py sebagai fitur prediksi cepat.

    Input:
        input_data: dict berisi nilai fitur
        Contoh:
        {
            "Biaya Programming": 4000,
            "Biaya Laser":      118500,
            "Biaya Bending":    105000,
            "Biaya Welding":    650000,
            "Biaya Finishing":  337500,
            "Biaya Material":   102296,
            "Target Qty":       15,
        }

    Output:
        dict berisi prediksi dan confidence
    """
    try:
        model, scaler = load_model()

        fitur_model = [
            "Biaya Programming",
            "Biaya Laser",
            "Biaya Bending",
            "Biaya Welding",
            "Biaya Finishing",
            "Biaya Material",
            "Target Qty",
        ]

        X = np.array([[input_data.get(f, 0) for f in fitur_model]])
        X_scaled  = scaler.transform(X)
        prediksi  = model.predict(X_scaled)[0]

        return {
            "prediksi_per_unit": round(prediksi, 2),
            "status": "success",
            "pesan":  f"Prediksi biaya per unit: Rp {prediksi:,.0f}"
        }

    except FileNotFoundError:
        return {
            "prediksi_per_unit": 0,
            "status": "error",
            "pesan":  "Model belum ditraining. Jalankan: python model/train_model.py"
        }
    except Exception as e:
        return {
            "prediksi_per_unit": 0,
            "status": "error",
            "pesan":  f"Error prediksi: {e}"
        }


# ============================================================
# MAIN
# ============================================================

def main():
    parser = argparse.ArgumentParser(
        description="Training model ML untuk prediksi biaya produksi LBTS"
    )
    parser.add_argument(
        "--mode",
        choices=["mock", "db"],
        default="mock",
        help="mock = pakai Excel mock, db = pakai MySQL (default: mock)"
    )
    args = parser.parse_args()

    print("=" * 55)
    print("TRAINING MODEL ML — SISTEM LBTS")
    print("=" * 55)
    print(f"Mode: {'Mock Data (Excel)' if args.mode == 'mock' else 'MySQL Database'}")
    print()

    # 1. Load data
    if args.mode == "mock":
        df = load_data_mock()
    else:
        df = load_data_mysql()

    # 2. Preprocessing
    X_train, X_test, y_train, y_test, scaler, fitur_tersedia = preprocessing(df)

    # 3. Training
    model, model_nama, hasil = training(X_train, y_train, X_test, y_test)

    # 4. Grafik & laporan
    buat_grafik(model, fitur_tersedia, hasil)
    buat_laporan(model_nama, hasil, fitur_tersedia)

    # 5. Simpan model
    simpan_model(model, scaler)

    print("\n" + "=" * 55)
    print("    TRAINING SELESAI!")
    print(f"   Model  : {MODEL_PATH}")
    print(f"   Scaler : {SCALER_PATH}")
    print(f"   Grafik : {GRAFIK_PATH}")
    print(f"   Laporan: {LAPORAN_PATH}")
    print()
    print("   Langkah selanjutnya:")
    print("   streamlit run app.py")
    print("   → fitur prediksi cepat sudah aktif!")
    print("=" * 55)


if __name__ == "__main__":
    main()