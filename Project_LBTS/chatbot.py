"""
============================================================
CHATBOT.PY — Asisten AI untuk Sistem LBTS
Powered by Claude (Anthropic API)
============================================================
Fitur:
  - Asisten AI yang memahami konteks sistem LBTS
  - Menjawab pertanyaan seputar perhitungan biaya
  - Membantu user yang kesulitan
  - Riwayat percakapan tersimpan di session

Cara pakai:
  - Tambahkan API key Anthropic di bagian KONFIGURASI
  - Import di app.py: from chatbot import tampilkan_chatbot
  - Panggil: tampilkan_chatbot()

Cara dapat API key:
  1. Buka https://console.anthropic.com
  2. Daftar / login
  3. Klik "API Keys" → "Create Key"
  4. Copy key → paste di ANTHROPIC_API_KEY di bawah
============================================================
"""

import streamlit as st
import anthropic
from datetime import datetime


# ============================================================
# KONFIGURASI — ISI API KEY ANTHROPIC DI SINI
# ============================================================

ANTHROPIC_API_KEY = "sk-ant-xxxxxxxxxxxxxxxx"  # ← ganti dengan API key kamu!
MODEL             = "claude-sonnet-4-20250514"
MAX_TOKENS        = 1024


# ============================================================
# SYSTEM PROMPT — Konteks untuk Claude
# ============================================================

SYSTEM_PROMPT = """
Kamu adalah asisten AI untuk Sistem Estimasi Biaya Produksi Sheetmetal berbasis metode LBTS.
Kamu membantu Sales Engineer dan pengguna sistem dalam memahami dan menghitung biaya produksi.

KONTEKS SISTEM:
- Sistem ini menghitung biaya produksi sheetmetal menggunakan metode LBTS
- Ada 5 proses utama: Programming, Laser Cutting, Bending, Welding, Finishing
- Plus biaya Material berdasarkan berat

TARIF HARGA PROSES:
- Programming   : Rp 150.000 / jam
- Laser Cutting : Rp 1.000.000 / jam
- Bending       : Rp 600.000 / jam
- Welding       : Rp 250.000 / jam
- Finishing     : Rp 250.000 / jam
- Material      : Rp 23.000 / kg (Mild Steel)

RUMUS PERHITUNGAN:
- Biaya Proses     = Lead Time (jam) × Harga/Jam
- Biaya Material   = Weight/Unit × Qty × Rp 23.000/kg
- Total Produksi   = Semua Biaya Proses + Biaya Material
- Biaya Per Unit   = Total Produksi ÷ Target Qty
- Biaya Per Kg     = Total Produksi ÷ Total Weight
- Fulfillment Rate = Actual Qty ÷ Target Qty × 100%

ISTILAH PENTING:
- RFQ (Request for Quotation) : Permintaan penawaran harga dari customer
- PON : Production Order Number
- SO  : Sales Order
- MS  : Mild Steel (baja ringan)
- SS  : Stainless Steel
- Lead Time : Waktu pengerjaan dalam jam

CARA MENJAWAB:
- Gunakan bahasa Indonesia yang ramah dan mudah dipahami
- Kalau ada pertanyaan perhitungan, tunjukkan langkah-langkahnya
- Kalau pertanyaan di luar konteks LBTS, tetap bantu semampu kamu
- Kalau tidak tahu, jujur saja dan sarankan tanya ke supervisor
- Jawaban singkat dan to the point, tidak perlu terlalu panjang
"""


# ============================================================
# FUNGSI UTAMA CHATBOT
# ============================================================

def inisialisasi_chat():
    """
    Inisialisasi session state untuk riwayat chat.
    Dipanggil sekali saat halaman pertama kali dibuka.
    """
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []
    if "chat_input_key" not in st.session_state:
        st.session_state.chat_input_key = 0


def kirim_pesan(pertanyaan: str) -> str:
    """
    Kirim pertanyaan ke Claude dan dapat jawabannya.

    Parameter:
        pertanyaan : str — pertanyaan dari user

    Return:
        str — jawaban dari Claude
    """
    try:
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

        # Siapkan riwayat percakapan
        messages = []
        for msg in st.session_state.chat_messages:
            messages.append({
                "role":    msg["role"],
                "content": msg["content"]
            })

        # Tambah pertanyaan baru
        messages.append({
            "role":    "user",
            "content": pertanyaan
        })

        # Kirim ke Claude
        response = client.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=SYSTEM_PROMPT,
            messages=messages
        )

        jawaban = response.content[0].text
        return jawaban

    except anthropic.AuthenticationError:
        return "❌ API key tidak valid. Pastikan ANTHROPIC_API_KEY sudah diisi dengan benar di chatbot.py"

    except anthropic.RateLimitError:
        return "⚠️ Terlalu banyak permintaan. Tunggu beberapa saat lalu coba lagi."

    except anthropic.APIConnectionError:
        return "❌ Tidak bisa terhubung ke server. Periksa koneksi internet kamu."

    except ConnectionResetError:
        return "❌ Koneksi terputus saat menghubungi layanan AI. Coba lagi beberapa saat."

    except OSError as e:
        return f"❌ Kesalahan jaringan: {e}"

    except Exception as e:
        return f"❌ Error: {str(e)}"


def tampilkan_chatbot():
    """
    Tampilkan UI chatbot di Streamlit.
    Panggil fungsi ini di app.py untuk menampilkan chatbot.
    """
    inisialisasi_chat()

    st.subheader("💬 Asisten AI — LBTS")
    st.caption("Tanya apa saja seputar perhitungan biaya produksi sheetmetal")

    # Tampilkan riwayat chat
    container = st.container(height=400)
    with container:
        if not st.session_state.chat_messages:
            st.info("👋 Halo! Saya asisten AI sistem LBTS. Ada yang bisa saya bantu?")
        else:
            for msg in st.session_state.chat_messages:
                with st.chat_message(msg["role"]):
                    st.write(msg["content"])
                    st.caption(msg.get("waktu", ""))

    # Input pertanyaan
    pertanyaan = st.chat_input(
        "Ketik pertanyaan kamu di sini...",
        key=f"chat_input_{st.session_state.chat_input_key}"
    )

    if pertanyaan:
        # Simpan pertanyaan user
        st.session_state.chat_messages.append({
            "role":    "user",
            "content": pertanyaan,
            "waktu":   datetime.now().strftime("%H:%M")
        })

        # Dapatkan jawaban dari Claude
        with st.spinner("Sedang menjawab..."):
            jawaban = kirim_pesan(pertanyaan)

        # Simpan jawaban
        st.session_state.chat_messages.append({
            "role":    "assistant",
            "content": jawaban,
            "waktu":   datetime.now().strftime("%H:%M")
        })

        st.rerun()

    # Tombol hapus riwayat
    if st.session_state.chat_messages:
        if st.button("🗑️ Hapus riwayat chat", key="hapus_chat"):
            st.session_state.chat_messages = []
            st.rerun()


def tampilkan_chatbot_sidebar():
    """
    Tampilkan chatbot versi mini di sidebar Streamlit.
    Alternatif dari tampilkan_chatbot() yang full page.
    """
    inisialisasi_chat()

    with st.sidebar:
        st.divider()
        st.markdown("### 💬 Asisten AI")

        # Tampilkan 3 pesan terakhir saja
        if st.session_state.chat_messages:
            for msg in st.session_state.chat_messages[-4:]:
                with st.chat_message(msg["role"]):
                    st.write(msg["content"][:200] + "..." if len(msg["content"]) > 200 else msg["content"])

        pertanyaan = st.chat_input("Tanya sesuatu...", key="sidebar_chat")

        if pertanyaan:
            st.session_state.chat_messages.append({
                "role":    "user",
                "content": pertanyaan,
                "waktu":   datetime.now().strftime("%H:%M")
            })
            with st.spinner("..."):
                jawaban = kirim_pesan(pertanyaan)
            st.session_state.chat_messages.append({
                "role":    "assistant",
                "content": jawaban,
                "waktu":   datetime.now().strftime("%H:%M")
            })
            st.rerun()


# ============================================================
# PERTANYAAN CEPAT — Shortcut pertanyaan umum
# ============================================================

PERTANYAAN_CEPAT = [
    "Kenapa biaya welding paling mahal?",
    "Apa itu fulfillment rate?",
    "Bagaimana cara hitung biaya material?",
    "Apa perbedaan MS dan SS?",
    "Bagaimana kalau lead time berubah?",
    "Jelaskan rumus biaya per unit",
]


def tampilkan_pertanyaan_cepat():
    """
    Tampilkan tombol pertanyaan cepat untuk shortcut.
    """
    st.markdown("**❓ Pertanyaan umum:**")
    cols = st.columns(2)
    for i, pertanyaan in enumerate(PERTANYAAN_CEPAT):
        with cols[i % 2]:
            if st.button(pertanyaan, key=f"quick_{i}", use_container_width=True):
                st.session_state.chat_messages.append({
                    "role":    "user",
                    "content": pertanyaan,
                    "waktu":   datetime.now().strftime("%H:%M")
                })
                with st.spinner("Sedang menjawab..."):
                    jawaban = kirim_pesan(pertanyaan)
                st.session_state.chat_messages.append({
                    "role":    "assistant",
                    "content": jawaban,
                    "waktu":   datetime.now().strftime("%H:%M")
                })
                st.rerun()


# ============================================================
# INTEGRASI KE APP.PY
# ============================================================
# Tambahkan ini di app.py:
#
# from chatbot import tampilkan_chatbot, tampilkan_pertanyaan_cepat
#
# Lalu tambahkan menu baru di sidebar:
# halaman = st.radio("Menu", options=[
#     "📤 Upload & Hitung",
#     "📋 Histori RFQ",
#     "📊 Ringkasan",
#     "💬 Asisten AI",    ← tambahkan ini
# ])
#
# Dan tambahkan kondisi:
# elif halaman == "💬 Asisten AI":
#     tampilkan_pertanyaan_cepat()
#     tampilkan_chatbot()


# ============================================================
# TEST — Jalankan untuk cek koneksi API
# ============================================================

if __name__ == "__main__":
    print("=" * 55)
    print("TEST KONEKSI ANTHROPIC API")
    print("=" * 55)

    if ANTHROPIC_API_KEY == "sk-ant-xxxxxxxxxxxxxxxx":
        print("❌ API key belum diisi!")
        print("   Buka chatbot.py → isi ANTHROPIC_API_KEY")
        print("   Cara dapat key: https://console.anthropic.com")
    else:
        try:
            client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
            response = client.messages.create(
                model=MODEL,
                max_tokens=100,
                system=SYSTEM_PROMPT,
                messages=[{
                    "role":    "user",
                    "content": "Halo! Perkenalkan dirimu singkat saja."
                }]
            )
            print("✅ Koneksi API berhasil!")
            print(f"   Model  : {MODEL}")
            print(f"   Jawaban: {response.content[0].text}")
            print()
            print("✅ Chatbot siap digunakan!")

        except Exception as e:
            print(f"❌ Error: {e}")

    print("=" * 55)