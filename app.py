import streamlit as st
import difflib
import re
import csv
import io
from datetime import datetime

# --- KONFIGURASI HALAMAN ---
st.set_page_config(
    page_title="خريطة الإملاء - الإملاء المنظور (الباب ٣)",
    page_icon="✍️",
    layout="centered"
)

# --- CSS TEMA PASTEL MINT & RTL ARAB ---
st.markdown("""
<style>
    .stApp {
        background-color: #FAF9F6;
    }
    .arabic-title {
        direction: rtl;
        text-align: center;
        color: #2B5B6C;
        font-family: 'Amiri', 'Traditional Arabic', 'Arial', sans-serif;
        font-size: 32px;
        font-weight: bold;
        margin-bottom: 5px;
    }
    .arabic-subtitle {
        direction: rtl;
        text-align: center;
        background-color: #DDF2EE;
        color: #1F4E5F;
        padding: 8px 20px;
        border-radius: 20px;
        font-size: 18px;
        font-weight: bold;
        display: inline-block;
        margin: 0 auto 15px auto;
    }
    .arabic-card {
        direction: rtl;
        text-align: right;
        background-color: #FFFFFF;
        border-right: 5px solid #68B0AB;
        border-radius: 10px;
        padding: 18px 22px;
        margin: 12px 0;
        font-family: 'Amiri', 'Traditional Arabic', 'Arial', sans-serif;
        font-size: 24px;
        line-height: 2.0;
        box-shadow: 0 2px 6px rgba(0,0,0,0.05);
        color: #222;
    }
    .instruction-box {
        direction: rtl;
        text-align: right;
        background-color: #F2F7F6;
        padding: 12px 18px;
        border-radius: 8px;
        color: #333;
        font-size: 17px;
        margin-bottom: 18px;
    }
    textarea {
        direction: rtl !important;
        text-align: right !important;
        font-family: 'Amiri', 'Traditional Arabic', 'Arial', sans-serif !important;
        font-size: 22px !important;
        line-height: 1.8 !important;
    }
    .badge-ok { color: #1E7E34; font-weight: bold; }
    .badge-err { color: #C82333; font-weight: bold; }
</style>
""", unsafe_allow_html=True)

# --- DATA MATERI DARI GAMBAR (3 MUSTAWA) ---
DATA_LATIHAN = {
    "المستوى ١ (مبتدئ)": {
        "desc": "مفردات وتراكيب إضافية (Kata & Idhafah)",
        "items": [
            "ذٰلِكَ",
            "أُولُو",
            "أُولَاتُ",
            "ابْنُ عَمْرٍو",
            "مُعَلِّمُو الْمَدْرَسَةِ",
            "مِائَةُ طَالِبٍ",
            "لَمْ يَنْسَ",
            "اِسْتَدْعَى",
            "نَدْعُو اللَّهَ"
        ]
    },
    "المستوى ٢ (متوسط)": {
        "desc": "جمل كاملة (Kalimat Lengkap)",
        "items": [
            "هٰؤُلَاءِ الطُّلَّابُ خَرَجُوا مِنَ الْقَاعَةِ بَعْدَ أَنْ أَنْهَوُا الِاخْتِبَارَ",
            "لَمْ يَنْسَ الْبَاحِثُ مَرَاجِعَهُ، وَرَأَيْتُ عَمْرًا فِي الْمَكْتَبَةِ",
            "مَنْ يَتَّقِ اللَّهَ يَجْعَلْ لَهُ مَخْرَجًا، وَيَدْعُو رَبَّهُ بِإِخْلَاصٍ",
            "سَلَّمْتُ عَلَى ابْنِ عَمْرٍو"
        ]
    },
    "المستوى ٣ (متقدم)": {
        "desc": "نصوص أكاديمية (Teks Akademik)",
        "items": [
            "تُشِيرُ الدِّرَاسَاتُ الْبِيبْلِيُومِتْرِيَّةُ وَاللِّسَانِيَّةُ الْحَدِيثَةُ إِلَى أَنَّ إِهْمَالَ حَذْفِ النُّونِ عِنْدَ الْإِضَافَةِ فِي مِثْلِ «مُعَلِّمُو الْجَامِعَةِ» أَوِ الْتِبَاسِ وَاوِ «أُولِي» بِالْحُرُوفِ الْأَصْلِيَّةِ يُؤَدِّي إِلَى اضْطِرَابٍ تَرْكِيبِيٍّ، خُصُوصًا فِي النُّصُوصِ الْمُتَرْجَمَةِ وَالْبِيئَاتِ الرَّقْمِيَّةِ غَيْرِ الْمَضْبُوطَةِ بِالشَّكْلِ.",
            "يُعَدُّ إِثْبَاتُ الْوَاوِ الْفَارِقَةِ فِي «عَمْرُو بْنِ الْعَاصِ» وَإِسْقَاطُهَا فِي «عَمْرًا» شَاهِدًا تَطْبِيقِيًّا عَلَى ارْتِبَاطِ الْإِمْلَاءِ بِالْإِعْرَابِ وَالِاحْتِرَازِ مِنَ اللَّبْسِ مَعَ «عُمَرَ» فِي الْمُدَوَّنَاتِ التُّرَاثِيَّةِ وَالْحَدِيثَةِ."
        ]
    }
}

# --- FUNGSI NORMALISASI TEKS ARAB ---
def hapus_harakat(teks):
    # Menghapus harakat & tatweel untuk perbandingan rasm/huruf yang adil
    harakat_pattern = re.compile(r'[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]')
    teks = harakat_pattern.sub('', teks)
    # Normalisasi tanda baca & spasi ganda
    teks = re.sub(r'[«»"،.؛:؟!—\-]', ' ', teks)
    teks = re.sub(r'\s+', ' ', teks).strip()
    return teks

def hitung_akurasi(target, jawaban, abaikan_harakat=True):
    if abaikan_harakat:
        t = hapus_harakat(target)
        j = hapus_harakat(jawaban)
    else:
        t = re.sub(r'\s+', ' ', target).strip()
        j = re.sub(r'\s+', ' ', jawaban).strip()
    ratio = difflib.SequenceMatcher(None, t, j).ratio() * 100
    return round(ratio, 1), t, j

# --- INISIALISASI SESSION STATE ---
if "tersembunyi" not in st.session_state:
    st.session_state.tersembunyi = False
if "riwayat" not in st.session_state:
    st.session_state.riwayat = []

# --- HEADER ---
st.markdown('<div class="arabic-title">التَّدْرِيبَاتُ — خَرِيطَةُ الْإِمْلَاءِ</div>', unsafe_allow_html=True)
st.markdown('<div style="text-align:center;"><span class="arabic-subtitle">الْإِمْلَاءُ الْمَنْظُورُ (الْحَذْفُ وَالزِّيَادَةُ)</span></div>', unsafe_allow_html=True)

st.markdown("""
<div class="instruction-box">
    <b>التعليمات:</b> انْظُرْ إِلَى الْكَلِمَاتِ وَالْجُمَلِ التَّالِيَةِ جَيِّدًا، ثُمَّ اضْغَطْ عَلَى زِرِّ <b>«إِخْفَاءُ النَّصِّ»</b> وَاكْتُبْهَا بِدِقَّةٍ مِنَ الذَّاكِرَةِ!
</div>
""", unsafe_allow_html=True)

# --- SIDEBAR PENGATURAN ---
with st.sidebar:
    st.header("Pengaturan Latihan")
    nama_siswa = st.text_input("Nama / NIM (Opsional)", value="")
    level_pilih = st.selectbox("Pilih Mustawa:", list(DATA_LATIHAN.keys()))
    abaikan_harakat = st.checkbox("Abaikan Harakat saat menilai (fokus Rasm)", value=True)
    st.divider()
    st.caption("Jika hasil sudah selesai, kamu bisa mengunduh rekap nilainya di bagian bawah.")

data_level = DATA_LATIHAN[level_pilih]
st.subheader(f"{level_pilih} — {data_level['desc']}")

# --- TOMBOL KONTROL LIHAT / SEMBUNYIKAN ---
col_btn1, col_btn2 = st.columns(2)
with col_btn1:
    if st.button("👁️ إِظْهَارُ النَّصِّ (Lihat Teks)", use_container_width=True):
        st.session_state.tersembunyi = False
with col_btn2:
    if st.button("🙈 إِخْفَاءُ النَّصِّ (Tutup & Mulai Tulis)", type="primary", use_container_width=True):
        st.session_state.tersembunyi = True

# --- TAMPILAN TEKS CONTOH ---
if not st.session_state.tersembunyi:
    st.info("Perhatikan penulisan huruf yang **dihapus (حذف)** dan **ditambahkan (زيادة)** sebelum menutup teks.")
    if level_pilih == "المستوى ١ (مبتدئ)":
        gabungan = " — ".join(data_level["items"])
        st.markdown(f'<div class="arabic-card" style="text-align:center;">{gabungan}</div>', unsafe_allow_html=True)
    else:
        for i, kalimat in enumerate(data_level["items"], 1):
            st.markdown(f'<div class="arabic-card"><b>{i}.</b> {kalimat}</div>', unsafe_allow_html=True)
else:
    st.warning("🔒 Teks disembunyikan. Silakan tulis ulang dari ingatanmu di kolom bawah!")

# --- FORM JAWABAN ---
st.markdown("---")
with st.form(key=f"form_{level_pilih}"):
    jawaban_user = {}
    for idx, item in enumerate(data_level["items"], 1):
        tinggi = 70 if level_pilih == "المستوى ١ (مبتدئ)" else (90 if level_pilih == "المستوى ٢ (متوسط)" else 130)
        jawaban_user[idx] = st.text_area(
            f"اكتب رقم {idx}:",
            height=tinggi,
            key=f"ans_{level_pilih}_{idx}",
            placeholder="اكتب هنا..."
        )
    submit_btn = st.form_submit_button("✅ تَصْحِيحُ الْإِجَابَةِ (Periksa Jawaban)", use_container_width=True)

# --- HASIL & PENILAIAN ---
if submit_btn:
    st.session_state.tersembunyi = False  # Tampilkan kembali teks asli untuk koreksi
    total_skor = 0
    st.markdown("### 📊 النَّتِيجَةُ وَالتَّقْيِيمُ (Hasil Koreksi)")
    
    for idx, target in enumerate(data_level["items"], 1):
        jwb = jawaban_user[idx]
        skor, t_norm, j_norm = hitung_akurasi(target, jwb, abaikan_harakat=abaikan_harakat)
        total_skor += skor
        
        status = "✅ ممتاز!" if skor == 100 else ("🟡 قريب جداً" if skor >= 80 else "❌ يحتاج مراجعة")
        with st.expander(f"Soal {idx} — Akurasi: {skor}% ({status})", expanded=(skor < 100)):
            st.markdown(f"**Teks Asli:**  \n<div class='arabic-card' style='font-size:20px; padding:10px;'>{target}</div>", unsafe_allow_html=True)
            st.markdown(f"**Tulisanmu:**  \n<div class='arabic-card' style='font-size:20px; padding:10px; border-right-color:#E07A5F;'>{jwb if jwb.strip() else '<i>(kosong)</i>'}</div>", unsafe_allow_html=True)
    
    rata_rata = round(total_skor / len(data_level["items"]), 1)
    st.success(f"🎯 **Rata-rata Akurasi ({level_pilih}):** {rata_rata}%")
    
    # Simpan ke riwayat sesi
    st.session_state.riwayat.append({
        "Waktu": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "Nama": nama_siswa if nama_siswa else "Anonim",
        "Mustawa": level_pilih,
        "Rata-rata (%)": rata_rata
    })

# --- EKSPOR CSV ---
if st.session_state.riwayat:
    st.markdown("---")
    st.markdown("#### 📥 Unduh Rekap Hasil Sesi Ini")
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["Waktu", "Nama", "Mustawa", "Rata-rata (%)"])
    writer.writeheader()
    writer.writerows(st.session_state.riwayat)
    st.download_button(
        label="Download CSV",
        data=output.getvalue().encode("utf-8-sig"),
        file_name=f"hasil_imla_mandzur_{datetime.now().strftime('%Y%m%d')}.csv",
        mime="text/csv"
    )
