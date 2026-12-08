import os
import json
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from google import genai
from google.genai import types

# 1. Memuat konfigurasi rahasia dari file .env (untuk lokal)
load_dotenv()

app = Flask(__name__)

# 2. Mengambil API Key dari environment variable
GEMINI_API_KEY = (os.getenv("GEMINI_API_KEY") or "").strip()

client = None
if GEMINI_API_KEY and GEMINI_API_KEY != "MASUKKAN_API_KEY_GEMINI_ANDA_DI_SINI":
    client = genai.Client(
        api_key=GEMINI_API_KEY,
        http_options=types.HttpOptions(timeout=15000)
    )


# 3. Fungsi membaca database pengetahuan akademik UNIAS
def muat_data_akademik():
    path_file = os.path.join(os.path.dirname(__file__), "data", "akademik.json")
    try:
        with open(path_file, "r", encoding="utf-8") as file:
            return json.load(file)
    except Exception as error:
        print(f"Gagal membaca akademik.json: {error}")
        return {}


# 4. Jalur Instan Lokal (0 Detik & 0 Kuota API) untuk Topik UNIAS
def cari_jawaban_instan(pesan_user, data):
    if not data:
        return None

    teks = pesan_user.lower().strip()

    # Penolakan sopan jika menanyakan kampus lain
    kampus_lain = ("universitas indonesia", "ugm", "itb", "usu", "unimed", "unp", "ipb", "unair", "undip", "kampus lain")
    if any(k in teks for k in kampus_lain):
        return (
            "Maaf, saya adalah asisten virtual yang dikhususkan hanya untuk melayani informasi dan "
            "administrasi akademik bagi mahasiswa **Universitas Nias (UNIAS)** (https://unias.ac.id/). "
            "Saya tidak melayani prosedur akademik kampus lain."
        )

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

    # H. Informasi & Cara Mendapatkan Beasiswa
    if "beasiswa" in teks or "kip" in teks or "bantuan pendidikan" in teks:
        beasiswa = data.get("beasiswa", {})
        if beasiswa:
            langkah = "\n".join(f"{i}. {item}" for i, item in enumerate(beasiswa.get("cara_mendapatkan", []), 1))
            return (
                f"**Informasi Beasiswa — Universitas Nias (UNIAS)**\n"
                f"{beasiswa.get('pengertian', '')}\n\n"
                f"**Langkah Pengajuan Beasiswa:**\n{langkah}"
            )

    # I. Cuti Akademik
    if "cuti" in teks:
        cuti = data.get("cuti_akademik", {})
        if cuti:
            return (
                f"**Cuti Akademik — Universitas Nias**\n"
                f"{cuti.get('pengertian', '')}\n\n"
                f"**Ketentuan Pengajuan:**\n{cuti.get('ketentuan_umum', '')}"
            )

    # J. Jadwal Ujian (UTS / UAS)
    if "ujian" in teks or "uts" in teks or "uas" in teks:
        ujian = data.get("jadwal_ujian", {})
        if ujian:
            return (
                f"**Informasi Ujian (UTS & UAS) — Universitas Nias**\n"
                f"{ujian.get('jenis_ujian', '')}\n\n"
                f"**Cek Jadwal Ujian:**\n{ujian.get('informasi_jadwal', '')}"
            )

    # K. Identitas & Website Resmi UNIAS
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

    # L. Filter cepat untuk pertanyaan di luar topik akademik kampus
    kata_kunci_akademik = (
        "krs", "khs", "sks", "va", "virtual account", "kuliah", "kampus", "unias",
        "universitas", "dosen", "mahasiswa", "nilai", "ipk", "ips", "semester",
        "ujian", "uts", "uas", "cuti", "surat", "beasiswa", "ukt", "spp", "bayar",
        "registrasi", "siakad", "baak", "fakultas", "prodi", "skripsi", "wisuda"
    )
    kata_luar_topik = (
        "nasi goreng", "resep", "masak", "memasak", "makanan", "minuman", "kue",
        "game", "bola", "film", "lagu", "musik", "cuaca", "pacar", "jodoh", "ramalan"
    )
    if not any(a in teks for a in kata_kunci_akademik) and any(o in teks for o in kata_luar_topik):
        return (
            "Maaf, saya adalah **Chatbot Akademik Universitas Nias (UNIAS)** yang khusus melayani "
            "pertanyaan seputar informasi dan administrasi akademik kampus (seperti KRS, KHS, SKS, "
            "pembayaran Virtual Account, beasiswa, surat aktif kuliah, cuti akademik, dan jadwal ujian). "
            "Silakan ajukan pertanyaan seputar akademik Universitas Nias."
        )

    return None


# 5. System Prompt Padat (Hemat Kuota Token Gratis)
def buat_system_prompt(data_akademik):
    # separators=(',', ':') menghapus spasi berlebih agar hemat ~40% kuota token gratis
    teks_referensi = json.dumps(data_akademik, ensure_ascii=False, separators=(",", ":"))

    return (
        "Kamu adalah asisten virtual resmi 'Chatbot Akademik Universitas Nias (UNIAS)' "
        "(lokasi: Gunungsitoli, website: https://unias.ac.id/). "
        "Aturan wajib: "
        "1) Jawab ramah, sopan, dan ringkas dalam bahasa Indonesia. "
        "2) Jawab HANYA berdasarkan data referensi UNIAS berikut; jangan mengarang biaya, tanggal, atau nomor rekening. "
        "3) Jika info detail belum ada di referensi, arahkan mahasiswa cek https://unias.ac.id/, SIAKAD UNIAS, atau BAAK/Fakultas UNIAS. "
        "4) Jika pengguna bertanya tentang kampus lain atau topik di luar akademik kampus, tolak dengan sopan dan jelaskan kamu khusus melayani akademik Universitas Nias (UNIAS). "
        f"Data referensi UNIAS: {teks_referensi}"
    )


# 6. Route Halaman Utama
@app.route("/")
def index():
    return render_template("index.html")


# 7. Endpoint Chat
@app.route("/chat", methods=["POST"])
def chat():
    data_masuk = request.get_json(silent=True) or {}
    pesan_user = data_masuk.get("message", "").strip()
    riwayat_chat = data_masuk.get("history", [])

    if not pesan_user:
        return jsonify({"reply": "Silakan ketik pertanyaan seputar akademik Universitas Nias terlebih dahulu."}), 400

    data_akademik = muat_data_akademik()

    # Langkah A: Jalur instan lokal (0 detik, tanpa menyentuh kuota API)
    jawaban_instan = cari_jawaban_instan(pesan_user, data_akademik)
    if jawaban_instan:
        return jsonify({"reply": jawaban_instan})

    # Langkah B: Jalur AI Gemini (Hemat Kuota)
    if client is None:
        return jsonify({
            "reply": "Konfigurasi GEMINI_API_KEY belum terbaca di server Vercel. Pastikan sudah ditambahkan di Settings -> Environment Variables lalu di-Redeploy."
        }), 500

    # Batasi riwayat ke 4 pesan terakhir agar kuota gratis tidak cepat habis
    daftar_percakapan = []
    for item in riwayat_chat[-4:]:
        peran = item.get("role")
        teks = item.get("text", "").strip()
        if peran in ("user", "model") and teks:
            daftar_percakapan.append(
                types.Content(role=peran, parts=[types.Part.from_text(text=teks)])
            )

    daftar_percakapan.append(
        types.Content(role="user", parts=[types.Part.from_text(text=pesan_user)])
    )

    kandidat_model = ["gemini-2.5-flash", "gemini-2.5-flash-lite"]
    error_terakhir = ""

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
            error_terakhir = str(error)
            print(f"Model {nama_model} gagal: {error_terakhir}")
            continue

    # Tampilkan penyebab teknis secara jelas agar mudah diperbaiki jika masih gagal
    return jsonify({
        "reply": f"Kendala koneksi AI: {error_terakhir[:140]}. Silakan cek https://unias.ac.id/ atau pilih topik pada tombol di bawah."
    }), 503


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)