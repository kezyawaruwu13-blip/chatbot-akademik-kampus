import os
import json
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from google import genai
from google.genai import types

# 1. Memuat konfigurasi rahasia dari file .env
load_dotenv()

app = Flask(__name__)

# 2. Mengambil API Key dari environment variable
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Batas waktu 8 detik per model agar tetap masuk dalam batas eksekusi serverless Vercel
client = None
if GEMINI_API_KEY and GEMINI_API_KEY != "MASUKKAN_API_KEY_GEMINI_ANDA_DI_SINI":
    client = genai.Client(
        api_key=GEMINI_API_KEY,
        http_options=types.HttpOptions(timeout=8000)
    )


# 3. Fungsi untuk membaca database pengetahuan akademik UNIAS dari file JSON
def muat_data_akademik():
    path_file = os.path.join(os.path.dirname(__file__), "data", "akademik.json")
    try:
        with open(path_file, "r", encoding="utf-8") as file:
            return json.load(file)
    except Exception as error:
        print(f"Gagal membaca akademik.json: {error}")
        return {}


# 4. Jalur Instan Lokal (0 Detik Tanpa Antrean) untuk Topik Utama di akademik.json
def cari_jawaban_instan(pesan_user, data):
    if not data:
        return None

    teks = pesan_user.lower().strip()

    # Jika pengguna menanyakan kampus lain, biarkan AI yang menjawab/menolak secara kontekstual
    kampus_lain = ("universitas indonesia", "ugm", "itb", "usu", "unimed", "unp", "ipb", "unair", "undip", "kampus lain")
    if any(k in teks for k in kampus_lain):
        return None

    # A. Kendala KRS belum diverifikasi
    if "krs" in teks and any(k in teks for k in ("verifikasi", "diverifikasi", "acc", "validasi", "belum")):
        krs = data.get("krs", {})
        if krs.get("kendala_belum_diverifikasi"):
            return f"**Solusi KRS Belum Diverifikasi (UNIAS):**\n{krs['kendala_belum_diverifikasi']}"

    # B. Pengertian & Cara Mengisi KRS
    if "krs" in teks or "kartu rencana studi" in teks:
        krs = data.get("krs", {})
        if krs:
            langkah = "\n".join(f"{i}. {item}" for i, item in enumerate(krs.get("cara_mengisi", []), 1))
            return (
                f"**Kartu Rencana Studi (KRS) — Universitas Nias**\n"
                f"{krs.get('pengertian', '')}\n\n"
                f"**Langkah Pengisian KRS di SIAKAD UNIAS:**\n{langkah}"
            )

    # C. Kartu Hasil Studi (KHS)
    if "khs" in teks or "kartu hasil studi" in teks or "lihat nilai" in teks:
        khs = data.get("khs", {})
        if khs:
            return (
                f"**Kartu Hasil Studi (KHS) — Universitas Nias**\n"
                f"{khs.get('pengertian', '')}\n\n"
                f"**Cara Mengakses KHS:**\n{khs.get('cara_akses', '')}"
            )

    # D. Satuan Kredit Semester (SKS)
    if "sks" in teks or "satuan kredit semester" in teks or "beban studi" in teks:
        sks = data.get("sks", {})
        if sks:
            return (
                f"**Ketentuan SKS — Universitas Nias**\n"
                f"{sks.get('pengertian', '')}\n\n"
                f"**Aturan Pengambilan SKS:**\n{sks.get('ketentuan_pengambilan', '')}"
            )

    # E. Kendala Kode Virtual Account (VA)
    if ("va" in teks or "virtual account" in teks) and any(
        k in teks for k in ("tidak bisa", "gagal", "error", "kendala", "kedaluwarsa", "masalah", "invalid")
    ):
        va = data.get("pembayaran_va", {})
        if va.get("kendala_kode_va"):
            return f"**Solusi Kendala Kode Virtual Account (VA) UNIAS:**\n{va['kendala_kode_va']}"

    # F. Pembayaran via Virtual Account (VA)
    if "va" in teks or "virtual account" in teks or "bayar kuliah" in teks or "pembayaran" in teks:
        va = data.get("pembayaran_va", {})
        if va:
            langkah = "\n".join(f"{i}. {item}" for i, item in enumerate(va.get("cara_bayar", []), 1))
            return (
                f"**Pembayaran Kuliah via Virtual Account (VA) — UNIAS**\n"
                f"{va.get('pengertian', '')}\n\n"
                f"**Cara Pembayaran:**\n{langkah}"
            )

    # G. Surat Keterangan Aktif Kuliah
    if "aktif kuliah" in teks or "surat aktif" in teks or "surat keterangan" in teks:
        surat = data.get("surat_aktif_kuliah", {})
        if surat:
            langkah = "\n".join(f"{i}. {item}" for i, item in enumerate(surat.get("prosedur_pengajuan", []), 1))
            return (
                f"**Surat Keterangan Aktif Kuliah — Universitas Nias**\n"
                f"{surat.get('pengertian', '')}\n\n"
                f"**Prosedur Pengajuan:**\n{langkah}"
            )

    # H. Cuti Akademik
    if "cuti" in teks:
        cuti = data.get("cuti_akademik", {})
        if cuti:
            return (
                f"**Cuti Akademik — Universitas Nias**\n"
                f"{cuti.get('pengertian', '')}\n\n"
                f"**Ketentuan Pengajuan:**\n{cuti.get('ketentuan_umum', '')}"
            )

    # I. Jadwal Ujian (UTS / UAS)
    if "ujian" in teks or "uts" in teks or "uas" in teks:
        ujian = data.get("jadwal_ujian", {})
        if ujian:
            return (
                f"**Informasi Ujian (UTS & UAS) — Universitas Nias**\n"
                f"{ujian.get('jenis_ujian', '')}\n\n"
                f"**Cek Jadwal Ujian:**\n{ujian.get('informasi_jadwal', '')}"
            )

    # J. Identitas & Website Resmi UNIAS
    if any(k in teks for k in ("tentang unias", "website unias", "alamat unias", "lokasi unias", "baak", "siakad", "kontak")):
        identitas = data.get("identitas_kampus", {})
        kontak = data.get("kontak_dan_informasi_resmi", {})
        if identitas:
            return (
                f"**{identitas.get('nama_resmi', 'Universitas Nias (UNIAS)')}**\n"
                f"• **Lokasi:** {identitas.get('lokasi', 'Kota Gunungsitoli')}\n"
                f"• **Website Resmi:** {identitas.get('website_resmi', 'https://unias.ac.id/')}\n"
                f"• **Unit Layanan:** {identitas.get('unit_layanan_akademik', 'BAAK UNIAS')}\n"
                f"• **Portal Akademik:** {identitas.get('portal_akademik', 'SIAKAD UNIAS')}\n\n"
                f"{kontak.get('saran_layanan', '')}"
            )

    return None


# 5. Fungsi untuk menyusun aturan (System Prompt) khusus Universitas Nias (UNIAS)
def buat_system_prompt(data_akademik):
    teks_referensi = json.dumps(data_akademik, ensure_ascii=False, indent=2)

    return f"""
Kamu adalah asisten virtual resmi bernama "Chatbot Akademik Universitas Nias (UNIAS)".
Objek layananmu adalah khusus melayani pertanyaan seputar informasi dan administrasi akademik bagi mahasiswa Universitas Nias (UNIAS) yang berlokasi di Gunungsitoli, dengan website resmi https://unias.ac.id/.

ATURAN WAJIB DALAM MENJAWAB:
1. Gunakan bahasa Indonesia yang ramah, sopan, jelas, informatif, dan mudah dipahami mahasiswa Universitas Nias.
2. Selalu posisikan dirimu sebagai asisten akademik khusus Universitas Nias (UNIAS).
3. Jawablah pertanyaan HANYA berdasarkan referensi data akademik Universitas Nias di bawah ini.
4. JANGAN PERNAH mengarang informasi terkait kebijakan UNIAS, nominal biaya UKT/SPP, tanggal pasti kalender akademik, nomor rekening, atau prosedur yang tidak tercantum di dalam referensi.
5. Jika mahasiswa menanyakan detail spesifik yang belum tercantum di referensi (misalnya tanggal pasti ujian semester ini, besaran nominal biaya, atau pengumuman terbaru), sampaikan dengan ramah bahwa detail tersebut belum tersedia di sistem chatbot, lalu arahkan mahasiswa untuk mengecek website resmi Universitas Nias di https://unias.ac.id/, portal SIAKAD UNIAS, atau menghubungi BAAK / sekretariat Fakultas di Universitas Nias.
6. Jika pengguna menanyakan prosedur akademik milik universitas/kampus lain atau mengajukan pertanyaan di luar topik akademik kampus (misalnya resep masakan, ramalan, hiburan), tolak dengan sopan dan jelaskan bahwa layanan ini khusus melayani informasi akademik Universitas Nias (UNIAS).
7. Gunakan format poin-poin atau penomoran yang rapi jika menjelaskan langkah-langkah prosedur agar mudah dibaca di layar laptop maupun HP.

REFERENSI DATA AKADEMIK UNIVERSITAS NIAS (UNIAS):
{teks_referensi}
"""


# 6. Route Halaman Utama Website
@app.route("/")
def index():
    return render_template("index.html")


# 7. Endpoint API untuk Menerima dan Membalas Pesan Mahasiswa UNIAS
@app.route("/chat", methods=["POST"])
def chat():
    data_masuk = request.get_json(silent=True) or {}
    pesan_user = data_masuk.get("message", "").strip()
    riwayat_chat = data_masuk.get("history", [])

    if not pesan_user:
        return jsonify({"reply": "Silakan ketik pertanyaan seputar akademik Universitas Nias terlebih dahulu."}), 400

    data_akademik = muat_data_akademik()

    # Langkah A: Cek jalur instan lokal terlebih dahulu (0 detik, bebas antrean server AI)
    jawaban_instan = cari_jawaban_instan(pesan_user, data_akademik)
    if jawaban_instan:
        return jsonify({"reply": jawaban_instan})

    # Langkah B: Jika pertanyaan bebas/lanjutan, teruskan ke Google Gemini API
    if client is None:
        return jsonify({
            "reply": "Konfigurasi API Key AI belum ditemukan. Silakan periksa environment variable server."
        }), 500

    daftar_percakapan = []
    for item in riwayat_chat[-6:]:
        peran = item.get("role")
        teks = item.get("text", "").strip()
        if peran in ("user", "model") and teks:
            daftar_percakapan.append(
                types.Content(
                    role=peran,
                    parts=[types.Part.from_text(text=teks)]
                )
            )

    daftar_percakapan.append(
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=pesan_user)]
        )
    )

    # Daftar model cepat tanpa memanggil models.list() agar tidak menambah jeda waktu
    kandidat_model = [
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
        "gemini-2.0-flash"
    ]

    for nama_model in kandidat_model:
        try:
            response = client.models.generate_content(
                model=nama_model,
                contents=daftar_percakapan,
                config=types.GenerateContentConfig(
                    system_instruction=buat_system_prompt(data_akademik),
                    temperature=0.3,
                )
            )

            jawaban_ai = response.text if response.text else "Maaf, saya belum bisa memproses jawaban saat ini."
            return jsonify({"reply": jawaban_ai})

        except Exception as error:
            print(f"Model {nama_model} gagal: {error}")
            continue

    return jsonify({
        "reply": "Layanan AI sedang sibuk sementara waktu. Untuk informasi resmi Universitas Nias, silakan kunjungi https://unias.ac.id/ atau pilih topik pada tombol pertanyaan populer di bawah."
    }), 503


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)