"""Gambar ke Video (Streamlit + Veo 3.1 lewat Gemini API)

Pasang   : pip install streamlit google-genai
API key  : export GEMINI_API_KEY="kunci_anda"   (Windows: set GEMINI_API_KEY=kunci_anda)
Sandi    : set juga APP_PASSWORD
Jalankan : streamlit run app.py
"""
import os
import tempfile
import time

import streamlit as st
from google import genai
from google.genai import types

MODEL = "veo-3.1-generate-preview"
BATAS_TUNGGU = 600  # detik


def ke_gambar(berkas):
    return types.Image(image_bytes=berkas.getvalue(), mime_type=berkas.type)


def buat_video(berkas, situasi, rasio):
    client = genai.Client()
    prompt = f"{situasi}. Gerakan halus, pencahayaan alami, gaya sinematik."
    opsi = {"aspect_ratio": rasio, "person_generation": "allow_adult"}
    argumen = {"model": MODEL, "prompt": prompt}

    if len(berkas) == 1:  # satu gambar menjadi frame pertama
        argumen["image"] = ke_gambar(berkas[0])
    else:  # 2-3 gambar menjadi referensi subjek, durasi wajib 8 detik
        opsi["duration_seconds"] = 8
        opsi["reference_images"] = [
            types.VideoGenerationReferenceImage(
                image=ke_gambar(b), reference_type="asset")
            for b in berkas
        ]

    operasi = client.models.generate_videos(
        config=types.GenerateVideosConfig(**opsi), **argumen)

    mulai = time.time()
    while not operasi.done:
        if time.time() - mulai > BATAS_TUNGGU:
            raise TimeoutError("Proses terlalu lama, coba lagi.")
        time.sleep(10)
        operasi = client.operations.get(operasi)

    if operasi.error:
        raise RuntimeError(operasi.error)
    hasil = operasi.response.generated_videos
    if not hasil:
        raise RuntimeError("Video ditolak filter keamanan. Ubah gambar atau teks.")

    video = hasil[0].video
    client.files.download(file=video)
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as f:
        jalur = f.name
    video.save(jalur)
    return jalur


st.title("Gambar ke Video AI")
sandi = os.environ.get("APP_PASSWORD")
if not sandi:
    st.error("APP_PASSWORD belum diisi di Secrets.")
    st.stop()
if st.text_input("Kata sandi", type="password") != sandi:
    st.stop()
berkas = st.file_uploader(
    "Unggah 1-3 gambar", type=["jpg", "jpeg", "png"], accept_multiple_files=True)
situasi = st.text_area(
    "Situasi yang diinginkan",
    placeholder="Contoh: panel surya di atap rumah, awan bergerak, matahari terbit")
rasio = st.selectbox("Rasio video", ["16:9", "9:16"])
izin = st.checkbox("Saya berhak memakai gambar ini dan orang di dalamnya sudah mengizinkan")

if st.button("Buat Video", disabled=not izin):
    if not berkas or len(berkas) > 3 or not situasi.strip():
        st.warning("Isi 1-3 gambar dan tulis situasinya.")
    else:
        try:
            with st.spinner("Sedang membuat video, mohon tunggu..."):
                jalur = buat_video(berkas, situasi.strip(), rasio)
            st.video(jalur)
            with open(jalur, "rb") as f:
                st.download_button("Unduh video", f.read(), "hasil.mp4", "video/mp4")
        except Exception as e:
            st.error(f"Gagal: {e}")
