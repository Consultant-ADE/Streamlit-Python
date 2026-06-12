"""
============================================================
APP.PY — Streamlit UI
Sistem Estimasi Biaya Produksi Sheetmetal — LBTS
============================================================
Cara jalankan:
    streamlit run app.py

Halaman:
    1. Upload & Hitung   → upload Excel, hitung semua biaya
    2. Histori RFQ       → tabel semua RFQ yang pernah dihitung
    3. Ringkasan         → KPI & chart summary
============================================================
"""

import streamlit as st
import pandas as pd
from datetime import datetime

from costing_engine import hitung_total_biaya
from utils import (
    format_rupiah,
    format_persen,
    format_jam,
    format_kg,
    interpretasi_jam_per_kg,
    interpretasi_fulfillment,
    baca_sheet_rekap,
)

# ============================================================
# KONFIGURASI HALAMAN
# ============================================================

st.set_page_config(
    page_title="Estimasi Biaya Produksi — LBTS",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# SESSION STATE — penyimpanan sementara tanpa database
# ============================================================
# Selama database belum disambungkan, histori RFQ disimpan
# di session_state (data hilang kalau browser ditutup).
# Nanti tinggal ganti dengan panggilan database.py

if "histori_rfq" not in st.session_state:
    st.session_state.histori_rfq = []

if "hasil_terakhir" not in st.session_state:
    st.session_state.hasil_terakhir = []


# ============================================================
# SIDEBAR — NAVIGASI
# ============================================================

with st.sidebar:
    st.markdown("### Sistem LBTS")
    st.markdown("Estimasi Biaya Produksi Sheetmetal")
    st.divider()

    halaman = st.radio(
        "Menu",
        options=["Upload & Hitung", "Histori RFQ", "Ringkasan", "Asisten AI"],
        label_visibility="collapsed",
    )
    st.divider()
    st.caption(f"{datetime.now().strftime('%d %B %Y')}")
    st.caption(f"Total RFQ: {len(st.session_state.histori_rfq)}")


# ============================================================
# HALAMAN 1 — UPLOAD & HITUNG
# ============================================================

if halaman == "Upload & Hitung":

    st.title("📤 Upload & Hitung Biaya")
    st.caption("Upload file Excel LBTS → sistem menghitung semua biaya otomatis")

    # --- Step indicator ---
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.info("**1.** Upload Excel")
    with col2:
        st.info("**2.** Preview data")
    with col3:
        st.info("**3.** Hitung biaya")
    with col4:
        st.info("**4.** Hasil & simpan")

    st.divider()

    # --- Upload file ---
    st.subheader("1️⃣ Upload File Excel")
    uploaded_file = st.file_uploader(
        "Drag & drop file Excel LBTS di sini",
        type=["xlsx", "xls"],
        help="File harus mengandung sheet 'Rekap Total per Barang'"
    )

    if uploaded_file is not None:

        # --- Baca Excel ---
        try:
            df = baca_sheet_rekap(uploaded_file)

            st.success(f"File **{uploaded_file.name}** berhasil diupload — "
                       f"**{len(df)} item** ditemukan")

            # --- Preview ---
            st.subheader("Preview Data")
            st.caption("Menampilkan 5 baris pertama")

            kolom_preview = [
                "Item Name", "Customer", "Target Qty",
                "Biaya Programming", "Biaya Laser", "Biaya Bending",
                "Biaya Welding", "Biaya Finishing",
                "TOTAL BIAYA PRODUKSI", "Biaya Per Unit"
            ]
            kolom_ada = [k for k in kolom_preview if k in df.columns]
            st.dataframe(
                df[kolom_ada].head(5),
                use_container_width=True,
                hide_index=True,
            )

            st.divider()

            # --- Tombol hitung ---
            st.subheader("Hitung Semua Biaya")

            if st.button("Hitung Biaya Sekarang", type="primary", use_container_width=True):

                hasil_list = []
                progress = st.progress(0, text="Menghitung...")
                total = len(df)
                errors = []

                for i, (_, row) in enumerate(df.iterrows()):
                    try:
                        item = {
                            # Identitas (UPDATE v2)
                            "pon_indukan":    str(row.get("PON Indukan", "")).strip(),
                            "so":             str(row.get("SO", "")).strip(),
                            "pon":            str(row.get("PON", "")).strip(),
                            "artikel_id":     int(float(row.get("ArtikelID", 0))) if row.get("ArtikelID") else 0,
                            "item_code":      str(row.get("Item Code", "")).strip(),
                            "item_name":      str(row.get("Item Name", "")).strip(),
                            "customer":       str(row.get("Customer", row.get("Customer Name", ""))).strip(),
                            "material":       str(row.get("Material", "")).strip(),
                            "jenis_material": str(row.get("Jenis Material", "MS")).strip(),

                            # Qty (UPDATE v2)
                            "target_qty":     int(float(row.get("Target Qty", 1))),
                            "actual_qty":     int(float(row.get("Actual Qty", row.get("Target Qty", 1)))),
                            "weight_per_unit":float(row.get("Weight / Unit", row.get("Weight/Unit (kg)", 0.3))),

                            # Lead time proses
                            "jam_programming": float(row.get("Biaya Programming", 0)) / 150_000,
                            "jam_laser":       float(row.get("Biaya Laser", 0)) / 1_000_000,
                            "jam_bending":     float(row.get("Biaya Bending", 0)) / 600_000,
                            "jam_welding":     float(row.get("Biaya Welding", 0)) / 250_000,
                            "jam_finishing":   float(row.get("Biaya Finishing", 0)) / 250_000,
                        }
                        hasil = hitung_total_biaya(item)
                        hasil["tanggal"] = datetime.now().strftime("%d-%m-%Y %H:%M")
                        hasil_list.append(hasil)

                    except Exception as e:
                        errors.append(f"Baris {i+1} ({row.get('Item Name', '?')}): {e}")

                    progress.progress((i + 1) / total, text=f"Menghitung {i+1}/{total}...")

                progress.empty()

                if hasil_list:
                    st.session_state.hasil_terakhir = hasil_list
                    # Simpan ke histori session
                    st.session_state.histori_rfq.extend(hasil_list)
                    st.success(f"**{len(hasil_list)} item** berhasil dihitung dan disimpan ke histori!")

                    if errors:
                        with st.expander(f"⚠️ {len(errors)} baris gagal diproses"):
                            for e in errors:
                                st.warning(e)

            # --- Tampil hasil ---
            if st.session_state.hasil_terakhir:
                hasil_list = st.session_state.hasil_terakhir

                st.divider()
                st.subheader("Hasil Kalkulasi")

                # KPI summary
                total_biaya_all  = sum(h["total_biaya_produksi"] for h in hasil_list)
                avg_biaya_unit   = sum(h["biaya_per_unit"] for h in hasil_list) / len(hasil_list)
                total_item       = len(hasil_list)

                k1, k2, k3 = st.columns(3)
                k1.metric("Total Item Dihitung", f"{total_item} item")
                k2.metric("Total Biaya Produksi", format_rupiah(total_biaya_all))
                k3.metric("Rata-rata Biaya/Unit", format_rupiah(avg_biaya_unit))

                st.divider()

                # Tabel hasil lengkap
                st.markdown("##### Detail per Item")
                rows_display = []
                for h in hasil_list:
                    rows_display.append({
                        "Item Code":       h.get("item_code", "-"),
                        "Item":            h["item_name"],
                        "Customer":        h["customer"],
                        "Material":        h.get("jenis_material", "MS"),
                        "Target Qty":      h["target_qty"],
                        "Actual Qty":      h.get("actual_qty", h["target_qty"]),
                        "Fulfillment":     format_persen(h.get("fulfillment_rate", 100)),
                        "Programming":     format_rupiah(h["biaya_programming"]),
                        "Laser":           format_rupiah(h["biaya_laser"]),
                        "Bending":         format_rupiah(h["biaya_bending"]),
                        "Welding":         format_rupiah(h["biaya_welding"]),
                        "Finishing":       format_rupiah(h["biaya_finishing"]),
                        "Material Biaya":  format_rupiah(h["biaya_material"]),
                        "Total":           format_rupiah(h["total_biaya_produksi"]),
                        "Per Unit":        format_rupiah(h["biaya_per_unit"]),
                        "Efisiensi":       interpretasi_jam_per_kg(h["jam_per_kg"]),
                    })

                st.dataframe(
                    pd.DataFrame(rows_display),
                    use_container_width=True,
                    hide_index=True,
                )

                # Detail satu item
                st.divider()
                st.markdown("##### Breakdown Detail per Item")
                nama_items = [h["item_name"] for h in hasil_list]
                item_pilihan = st.selectbox("Pilih item:", nama_items)

                item_detail = next((h for h in hasil_list if h["item_name"] == item_pilihan), None)
                if item_detail:
                    col_a, col_b = st.columns(2)

                    with col_a:
                        st.markdown("**Breakdown Biaya**")
                        breakdown_data = {
                            "Proses": ["Programming", "Laser", "Bending", "Welding", "Finishing", "Material"],
                            "Biaya": [
                                item_detail["biaya_programming"],
                                item_detail["biaya_laser"],
                                item_detail["biaya_bending"],
                                item_detail["biaya_welding"],
                                item_detail["biaya_finishing"],
                                item_detail["biaya_material"],
                            ]
                        }
                        df_breakdown = pd.DataFrame(breakdown_data)
                        df_breakdown["Biaya (Rp)"] = df_breakdown["Biaya"].apply(format_rupiah)
                        df_breakdown["%"] = (df_breakdown["Biaya"] / item_detail["total_biaya_produksi"] * 100).round(1).astype(str) + "%"
                        st.dataframe(
                            df_breakdown[["Proses", "Biaya (Rp)", "%"]],
                            use_container_width=True,
                            hide_index=True,
                        )

                    with col_b:
                        st.markdown("**Ringkasan**")
                        st.markdown(f"- **Customer:** {item_detail['customer']}")
                        st.markdown(f"- **Target Qty:** {item_detail['target_qty']} unit")
                        st.markdown(f"- **Total Weight:** {format_kg(item_detail['total_weight'])}")
                        st.markdown(f"- **Total Biaya:** {format_rupiah(item_detail['total_biaya_produksi'])}")
                        st.markdown(f"- **Biaya per Unit:** {format_rupiah(item_detail['biaya_per_unit'])}")
                        st.markdown(f"- **Biaya per Kg:** {format_rupiah(item_detail['biaya_per_kg'])}")
                        st.markdown(f"- **Total Jam:** {format_jam(item_detail['total_jam'])}")
                        st.markdown(f"- **Efisiensi:** {interpretasi_jam_per_kg(item_detail['jam_per_kg'])}")
                        st.markdown(f"- **Dominan:** {item_detail['komponen_dominan']}")

                # Download hasil
                st.divider()
                df_export = pd.DataFrame([{
                    "Tanggal":          h["tanggal"],
                    "Item Name":        h["item_name"],
                    "Customer":         h["customer"],
                    "Target Qty":       h["target_qty"],
                    "Biaya Programming":h["biaya_programming"],
                    "Biaya Laser":      h["biaya_laser"],
                    "Biaya Bending":    h["biaya_bending"],
                    "Biaya Welding":    h["biaya_welding"],
                    "Biaya Finishing":  h["biaya_finishing"],
                    "Biaya Material":   h["biaya_material"],
                    "Total Biaya":      h["total_biaya_produksi"],
                    "Biaya Per Unit":   h["biaya_per_unit"],
                } for h in hasil_list])

                st.download_button(
                    label="Download Hasil (.xlsx)",
                    data=df_export.to_csv(index=False).encode("utf-8"),
                    file_name=f"hasil_rfq_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

        except Exception as e:
            st.error(f"Gagal membaca file: {e}")
            st.info("Pastikan file Excel mengandung sheet **'Rekap Total per Barang'**")


# ============================================================
# HALAMAN 2 — HISTORI RFQ
# ============================================================

elif halaman == "Histori RFQ":

    st.title("Histori RFQ")
    st.caption("Semua RFQ yang sudah dihitung dalam sesi ini")

    if not st.session_state.histori_rfq:
        st.info("Belum ada data. Upload file Excel di halaman **Upload & Hitung** terlebih dahulu.")
    else:
        histori = st.session_state.histori_rfq

        # Filter
        col_f1, col_f2 = st.columns(2)
        with col_f1:
            customers = ["Semua"] + list(set(h["customer"] for h in histori))
            filter_customer = st.selectbox("Filter customer:", customers)
        with col_f2:
            search = st.text_input("Cari item:", placeholder="Ketik nama item...")

        # Apply filter
        filtered = histori
        if filter_customer != "Semua":
            filtered = [h for h in filtered if h["customer"] == filter_customer]
        if search:
            filtered = [h for h in filtered if search.lower() in h["item_name"].lower()]

        st.caption(f"Menampilkan {len(filtered)} dari {len(histori)} data")

        # Tabel histori
        rows = []
        for h in filtered:
            rows.append({
                "Tanggal":   h.get("tanggal", "-"),
                "Item":      h["item_name"],
                "Customer":  h["customer"],
                "Qty":       h["target_qty"],
                "Total Biaya": format_rupiah(h["total_biaya_produksi"]),
                "Per Unit":  format_rupiah(h["biaya_per_unit"]),
                "Efisiensi": interpretasi_jam_per_kg(h["jam_per_kg"]),
            })

        st.dataframe(
            pd.DataFrame(rows),
            use_container_width=True,
            hide_index=True,
        )

        # Tombol hapus histori
        if st.button("🗑️ Hapus semua histori sesi ini", type="secondary"):
            st.session_state.histori_rfq = []
            st.session_state.hasil_terakhir = []
            st.rerun()


# ============================================================
# HALAMAN 3 — RINGKASAN
# ============================================================

elif halaman == "Ringkasan":

    st.title("Ringkasan")
    st.caption("KPI dan analisis dari semua RFQ yang sudah dihitung")

    if not st.session_state.histori_rfq:
        st.info("Belum ada data. Upload file Excel di halaman **Upload & Hitung** terlebih dahulu.")
    else:
        histori = st.session_state.histori_rfq

        # KPI
        total_rfq        = len(histori)
        total_biaya      = sum(h["total_biaya_produksi"] for h in histori)
        avg_per_unit     = sum(h["biaya_per_unit"] for h in histori) / total_rfq
        avg_welding_pct  = sum(h["biaya_welding"] / h["total_biaya_produksi"] * 100 for h in histori) / total_rfq

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Total RFQ",           f"{total_rfq}")
        k2.metric("Total Biaya",          format_rupiah(total_biaya))
        k3.metric("Rata-rata/Unit",       format_rupiah(avg_per_unit))
        k4.metric("% Welding rata-rata",  format_persen(avg_welding_pct))

        st.divider()

        col_l, col_r = st.columns(2)

        with col_l:
            # Top customer
            st.markdown("##### Top Customer by Jumlah RFQ")
            from collections import Counter
            customer_count = Counter(h["customer"] for h in histori)
            df_cust = pd.DataFrame(customer_count.most_common(5), columns=["Customer", "Jumlah RFQ"])
            st.dataframe(df_cust, use_container_width=True, hide_index=True)

        with col_r:
            # Top item
            st.markdown("##### Top Item by Total Biaya")
            item_biaya = {}
            for h in histori:
                item_biaya[h["item_name"]] = item_biaya.get(h["item_name"], 0) + h["total_biaya_produksi"]
            top_items = sorted(item_biaya.items(), key=lambda x: x[1], reverse=True)[:5]
            df_items = pd.DataFrame(top_items, columns=["Item", "Total Biaya"])
            df_items["Total Biaya"] = df_items["Total Biaya"].apply(format_rupiah)
            st.dataframe(df_items, use_container_width=True, hide_index=True)

        st.divider()

        # Breakdown rata-rata biaya per proses
        st.markdown("##### Rata-rata Kontribusi Biaya per Proses")
        proses_list = ["biaya_programming", "biaya_laser", "biaya_bending", "biaya_welding", "biaya_finishing", "biaya_material"]
        label_list  = ["Programming", "Laser", "Bending", "Welding", "Finishing", "Material"]

        avg_proses = {}
        for proses, label in zip(proses_list, label_list):
            avg_proses[label] = sum(h[proses] for h in histori) / total_rfq

        df_proses = pd.DataFrame(list(avg_proses.items()), columns=["Proses", "Rata-rata Biaya"])
        df_proses["Biaya (Rp)"] = df_proses["Rata-rata Biaya"].apply(format_rupiah)
        df_proses["%"] = (df_proses["Rata-rata Biaya"] / df_proses["Rata-rata Biaya"].sum() * 100).round(1).astype(str) + "%"
        st.dataframe(
            df_proses[["Proses", "Biaya (Rp)", "%"]].sort_values("Biaya (Rp)", ascending=False),
            use_container_width=True,
            hide_index=True,
        )
elif halaman == "Asisten AI":
    from chatbot import tampilkan_chatbot
    tampilkan_chatbot()
        