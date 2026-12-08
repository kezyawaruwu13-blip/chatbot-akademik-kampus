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

# Inisialisasi client Google Gemini dengan batas waktu 20 detik per percobaan model
client = None
if GEMINI_API_KEY and GEMINI_API_KEY != "MASUKKAN_API_KEY_GEMINI_ANDA_DI_SINI":
    client = genai.Client(
        api_key=GEMINI_API_KEY,
        http_options=types.HttpOptions(timeout=20000)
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


# 4. Fungsi untuk menyusun aturan (System Prompt) khusus Universitas Nias (UNIAS)
def buat_system_prompt():
    data_akademik = muat_data_akademik()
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


# Mencari daftar model Flash alternatif dari API jika model utama sedang padat
def ambil_daftar_model():
    daftar_model = [
        "gemini-3.8-flash",
        "gemini-3.8-flash-lite",
        "gemini-2.5-flash-lite"
    ]
    try:
        for m in client.models.list():
            nama = getattr(m, "name", "")
            nama_kecil = nama.lower()
            if "flash" in nama_kecil and not any(
                kata in nama_kecil for kata in ("embedding", "image", "audio", "tts", "veo", "imagen", "thinking")
            ):
                nama_bersih = nama.replace("models/", "")
                if nama_bersih not in daftar_model:
                    daftar_model.append(nama_bersih)
    except Exception:
        pass
    return daftar_model[:5]


# 5. Route Halaman Utama Website
@app.route("/")
def index():
    return render_template("index.html")


# 6. Endpoint API untuk Menerima dan Membalas Pesan Mahasiswa UNIAS
@app.route("/chat", methods=["POST"])
def chat():
    if client is None:
        return jsonify({
            "reply": "Konfigurasi API Key AI belum ditemukan. Silakan periksa environment variable server."
        }), 500

    data_masuk = request.get_json(silent=True) or {}
    pesan_user = data_masuk.get("message", "").strip()
    riwayat_chat = data_masuk.get("history", [])

    if not pesan_user:
        return jsonify({"reply": "Silakan ketik pertanyaan seputar akademik Universitas Nias terlebih dahulu."}), 400

    daftar_percakapan = []
    for item in riwayat_chat[-10:]:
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

    kandidat_model = ambil_daftar_model()
    for nama_model in kandidat_model:
        try:
            print(f"Mencoba mengirim pertanyaan ke model: {nama_model}...")
            response = client.models.generate_content(
                model=nama_model,
                contents=daftar_percakapan,
                config=types.GenerateContentConfig(
                    system_instruction=buat_system_prompt(),
                    temperature=0.3,
                )
            )

            jawaban_ai = response.text if response.text else "Maaf, saya belum bisa memproses jawaban saat ini."
            print(f"Berhasil dijawab oleh model: {nama_model}")
            return jsonify({"reply": jawaban_ai})

        except Exception as error:
            pesan_error = str(error)
            print(f"Model {nama_model} gagal: {pesan_error}")
            continue

    return jsonify({
        "reply": "Semua jalur server AI sedang mengalami antrean tinggi sementara waktu. Silakan coba kirim ulang pertanyaan Anda beberapa saat lagi."
    }), 503


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)