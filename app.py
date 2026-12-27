import json
import os
import time
import pandas as pd
import requests
import streamlit as st
from google import genai
from google.genai import types

# ==========================================
# KONFIGURASI HALAMAN & GAYA (PASTEL MINT)
# ==========================================
st.set_page_config(
    page_title="خريطة الإملاء — الحذف والزيادة (المنظور)",
    page_icon="👁️",
    layout="centered",
)

st.markdown(
    """
    <style>
    .stApp { background-color: #f6faf8; }
    .hero-card {
        background: #ffffff;
        border: 1.5px solid #cde7dc;
        border-radius: 14px;
        padding: 18px 22px;
        margin-bottom: 14px;
    }
    .rtl-box {
        direction: rtl;
        text-align: right;
        font-size: 1.25rem;
        line-height: 2.1;
        background-color: #ffffff;
        border: 1.5px solid #b8e0d2;
        border-radius: 12px;
        padding: 16px 20px;
        margin: 10px 0 14px 0;
        color: #1c3831;
    }
    .hidden-box {
        direction: rtl;
        text-align: center;
        font-size: 1.05rem;
        background-color: #eef6f2;
        border: 1.5px dashed #7fb9a6;
        border-radius: 12px;
        padding: 18px;
        margin: 10px 0 14px 0;
        color: #2f5e50;
    }
    .stTextArea textarea, .stTextInput input {
        direction: rtl;
        text-align: right;
        font-size: 1.15rem !important;
    }
    .hint-bar {
        background-color: #e8f5ef;
        border-left: 4px solid #3d8b74;
        padding: 10px 14px;
        border-radius: 6px;
        font-size: 0.94rem;
        color: #1c3831;
        margin-bottom: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ==========================================
# BANK SOAL MANDZHUR (BAB 3 - الحذف والزيادة)
# ==========================================
SOAL_MANDZHUR = {
    "المستوى ١ — كلمات وعبارات": {
        "kode": "m1",
        "teks": "ذٰلِكَ — أُولُو — أُولَاتِ — ابْنُ عَمْرٍو — مُعَلِّمُو المَدْرَسَةِ — مِائَةُ طَالِبٍ — لَمْ يَنْسَ — اِسْتَدْعَى — نَدْعُو اللَّهَ",
        "fokus": "ألف الإشارة (ذٰلِكَ)، واو الزيادة (أُولُو، أُولَاتِ، عَمْرٍو)، حذف النون في الإضافة (مُعَلِّمُو)، ألف مِائَة، والألف اللينة (يَنْسَ، اِسْتَدْعَى، نَدْعُو).",
    },
    "المستوى ٢ — جمل": {
        "kode": "m2",
        "teks": (
            "• هٰؤُلَاءِ الطُّلَّابُ خَرَجُوا مِنَ القَاعَةِ بَعْدَ أَنْ أَنْهَوُا الاِخْتِبَارَ.\n"
            "• لَمْ يَنْسَ البَاحِثُ مَرَاجِعَهُ، وَرَأَيْتُ عَمْرًا فِي المَكْتَبَةِ.\n"
            "• مَنْ يَتَّقِ اللَّهَ يَجْعَلْ لَهُ مَخْرَجًا، وَيَدْعُو رَبَّهُ بِإِخْلَاصٍ.\n"
            "• سَلَّمْتُ عَلَى ابْنِ عَمْرٍو."
        ),
        "fokus": "ألف الفارقة بعد واو الجماعة (خَرَجُوا، أَنْهَوُا)، سقوط واو عمرو في النصب (عَمْرًا)، واو عمرو في الجر (عَمْرٍو)، وحذف همزة ابْن بين علمين/سياقها.",
    },
    "المستوى ٣ — نص أكاديمي": {
        "kode": "m3",
        "teks": (
            "• تُشِيرُ الدِّرَاسَاتُ البِبْلِيُومِتْرِيَّةُ وَاللِّسَانِيَّةُ الحَدِيثَةُ إِلَى أَنَّ إِهْمَالَ حَذْفِ النُّونِ عِنْدَ الإِضَافَةِ فِي مِثْلِ «مُعَلِّمُو الجَامِعَةِ» أَوِ الْتِبَاسَ وَاوِ «أُولِي» بِالحُرُوفِ الأَصْلِيَّةِ يُؤَدِّي إِلَى اضْطِرَابٍ تَرْكِيبِيٍّ، خُصُوصًا فِي النُّصُوصِ المُتَرْجَمَةِ وَالبِيئَاتِ الرَّقْمِيَّةِ غَيْرِ المَضْبُوطَةِ بِالشَّكْلِ.\n"
            "• يُعَدُّ إِثْبَاتُ الوَاوِ الفَارِقَةِ فِي «عَمْرُو بْنِ العَاصِ» وَإِسْقَاطُهَا فِي «عَمْرًا» شَاهِدًا تَطْبِيقِيًّا عَلَى ارْتِبَاطِ الإِمْلَاءِ بِالإِعْرَابِ وَالِاحْتِرَازِ مِنَ اللَّبْسِ مَعَ «عُمَرَ» فِي المَدَوَّنَاتِ التُّرَاثِيَّةِ وَالحَدِيثَةِ."
        ),
        "fokus": "دقة الرسم الإملائي في الحذف والزيادة داخل سياق علمي متكامل (مُعَلِّمُو، أُولِي، عَمْرُو بْنِ العَاصِ، عَمْرًا، عُمَرَ).",
    },
}


# ==========================================
# FUNGSI BANTUAN
# ==========================================
def get_secret(key: str, default: str = "") -> str:
    try:
        val = st.secrets[key]
        return "" if val is None else str(val)
    except Exception:
        return os.environ.get(key, default)


def nilai_mandzhur(mustawa: str, soal: dict, jawaban: str) -> dict:
    api_key = get_secret("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY belum diatur di Secrets.")

    client = genai.Client(api_key=api_key)
    prompt = f"""
Nilai latihan *Imla' Mandzhur* mahasiswa pada BAB 3: الحذف والزيادة ({mustawa}).
Fokus kaidah: {soal["fokus"]}

TEKS ACUAN:
{soal["teks"]}

JAWABAN MAHASISWA:
{jawaban}

Balas HANYA JSON valid:
{{
  "skor": 0,
  "ringkasan": "ringkasan singkat bahasa Indonesia",
  "koreksi": [
    {{"ditulis": "...", "seharusnya": "...", "alasan": "..."}}
  ]
}}
"""
    res = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.2),
    )
    return json.loads(res.text)


def simpan_gsheet(payload: dict) -> tuple[bool, str]:
    url = get_secret("GSHEET_WEBHOOK_URL")
    token = get_secret("GSHEET_TOKEN")
    if not url:
        return False, "GSHEET_WEBHOOK_URL belum diatur."
    try:
        r = requests.post(url, json={**payload, "token": token}, timeout=15)
        return (True, "Tersimpan ke Google Sheets.") if r.status_code == 200 else (False, f"HTTP {r.status_code}")
    except Exception as e:
        return False, f"Error: {e}"


def muat_gsheet() -> tuple[bool, pd.DataFrame | str]:
    url = get_secret("GSHEET_WEBHOOK_URL")
    token = get_secret("GSHEET_TOKEN")
    if not url:
        return False, "GSHEET_WEBHOOK_URL belum diatur."
    try:
        r = requests.get(url, params={"token": token}, timeout=15)
        if r.status_code != 200:
            return False, f"HTTP {r.status_code}"
        data = r.json()
        if not data.get("ok"):
            return False, data.get("error", "Respons tidak valid.")
        rows = data.get("rows", [])
        return True, pd.DataFrame(rows) if rows else pd.DataFrame()
    except Exception as e:
        return False, f"Error: {e}"


def render_admin_export(df: pd.DataFrame, filename: str = "kharitah-imla-mandzhur-3.csv"):
    if not st.session_state.get("is_admin_logged_in", False):
        return
    st.subheader("📥 Unduh Rekap Hasil Sesi Ini")
    st.download_button(
        label="Download CSV",
        data=df.to_csv(index=False).encode("utf-8-sig"),
        file_name=filename,
        mime="text/csv",
        key=f"dl_{filename}",
        use_container_width=True,
    )


# ==========================================
# STATE LOGIN ADMIN
# ==========================================
if "is_admin_logged_in" not in st.session_state:
    st.session_state["is_admin_logged_in"] = False

# ==========================================
# ANTARMUKA UTAMA
# ==========================================
st.markdown(
    """
    <div class="hero-card">
      <div style="font-size:1.75rem;font-weight:700;color:#18332c;direction:rtl;text-align:right;">خَرِيطَةُ الْإِمْلَاءِ</div>
      <div style="font-size:1.05rem;color:#3d6b5e;margin-top:4px;">الباب الثالث: الحذف والزيادة — الإملاء المنظور</div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_latihan, tab_admin = st.tabs(["👁️ Latihan Mandzhur", "🔐 Admin"])

with tab_latihan:
    st.markdown(
        '<div class="hint-bar"><strong>Petunjuk:</strong> Perhatikan teks terlebih dahulu, lalu sembunyikan dan tulis dari ingatan. Tidak perlu mengisi nama atau NIM.</div>',
        unsafe_allow_html=True,
    )

    mustawa = st.selectbox("Pilih Mustawa:", list(SOAL_MANDZHUR.keys()))
    soal = SOAL_MANDZHUR[mustawa]
    kode = soal["kode"]

    state_key = f"show_mandzhur_{kode}"
    timer_key = f"until_mandzhur_{kode}"
    if state_key not in st.session_state:
        st.session_state[state_key] = True

    c1, c2, c3 = st.columns([1, 1, 1])
    with c1:
        durasi = st.selectbox("Waktu hafal (detik)", [0, 10, 20, 30], index=0, key=f"dur_{kode}")
    with c2:
        if st.button("👁️ Tampilkan Teks", key=f"btn_show_{kode}", use_container_width=True):
            st.session_state[state_key] = True
            st.session_state[timer_key] = time.time() + durasi if durasi > 0 else 0
    with c3:
        if st.button("🙈 Sembunyikan", key=f"btn_hide_{kode}", use_container_width=True):
            st.session_state[state_key] = False
            st.session_state[timer_key] = 0

    until = st.session_state.get(timer_key, 0)
    if st.session_state[state_key] and until > 0:
        sisa = int(until - time.time())
        if sisa > 0:
            st.info(f"Teks akan otomatis tertutup dalam {sisa} detik...")
            time.sleep(1)
            st.rerun()
        else:
            st.session_state[state_key] = False
            st.session_state[timer_key] = 0
            st.rerun()

    if st.session_state[state_key]:
        st.markdown(f'<div class="rtl-box" style="white-space:pre-line;">{soal["teks"]}</div>', unsafe_allow_html=True)
    else:
        st.markdown(
            '<div class="hidden-box">النص مخفي الآن — اكتب ما حفظته في المربع أدناه.</div>',
            unsafe_allow_html=True,
        )

    with st.form(f"form_mandzhur_{kode}"):
        jawaban = st.text_area("اكتب ما حفظته هنا:", height=190, placeholder="اكتب هنا...")
        kirim = st.form_submit_button("✅ Periksa & Simpan", type="primary", use_container_width=True)

    if kirim:
        if not jawaban.strip():
            st.warning("Jawaban tidak boleh kosong.")
        else:
            with st.spinner("Memeriksa tulisan..."):
                try:
                    hasil = nilai_mandzhur(mustawa, soal, jawaban.strip())
                    skor = float(hasil.get("skor", 0))
                    st.success(f"Skor: **{skor:.1f} / 100**")
                    st.write(hasil.get("ringkasan", ""))

                    for item in hasil.get("koreksi", []):
                        st.markdown(
                            f"- `{item.get('ditulis', '-')}` → **`{item.get('seharusnya', '-')}`** — _{item.get('alasan', '')}_"
                        )

                    with st.expander("📖 Teks Acuan"):
                        st.markdown(f'<div class="rtl-box" style="white-space:pre-line;">{soal["teks"]}</div>', unsafe_allow_html=True)

                    ok, msg = simpan_gsheet(
                        {
                            "jenis": "Imla Mandzhur - Bab 3 (Al-Hadzf wa Az-Ziyadah)",
                            "mustawa": mustawa,
                            "skor": round(skor, 1),
                            "jawaban": jawaban.strip(),
                            "ringkasan": hasil.get("ringkasan", ""),
                        }
                    )
                    st.caption(f"{'📁' if ok else 'ℹ️'} {msg}")
                except Exception as e:
                    st.error(f"Gagal memeriksa: {e}")

with tab_admin:
    st.markdown("### Rekap Latihan Mandzhur Bab 3")
    expected_pass = get_secret("ADMIN_PASSWORD", get_secret("GSHEET_TOKEN", "kharitah-imla-mandzhur-3"))

    if not st.session_state["is_admin_logged_in"]:
        with st.form("form_login_admin"):
            pwd = st.text_input("Password Admin:", type="password")
            login_btn = st.form_submit_button("🔓 Masuk Admin", use_container_width=True)
        if login_btn:
            if pwd and pwd == expected_pass:
                st.session_state["is_admin_logged_in"] = True
                st.session_state.pop("df_mandzhur_bab3", None)
                st.rerun()
            else:
                st.error("Password salah.")
    else:
        col_top1, col_top2 = st.columns([1, 1])
        with col_top1:
            if st.button("🔄 Refresh Data", use_container_width=True):
                st.session_state.pop("df_mandzhur_bab3", None)
        with col_top2:
            if st.button("🚪 Logout Admin", use_container_width=True):
                st.session_state["is_admin_logged_in"] = False
                st.session_state.pop("df_mandzhur_bab3", None)
                st.rerun()

        if "df_mandzhur_bab3" not in st.session_state:
            ok, res = muat_gsheet()
            st.session_state.df_mandzhur_bab3 = res if ok else st.error(res)

        df = st.session_state.get("df_mandzhur_bab3")
        if isinstance(df, pd.DataFrame) and not df.empty:
            view = df.copy()
            skor_col = "Skor" if "Skor" in view.columns else ("skor" if "skor" in view.columns else None)
            if skor_col:
                view[skor_col] = pd.to_numeric(view[skor_col], errors="coerce").fillna(0)
                benar_pct = view[skor_col].mean()
                salah_pct = max(0.0, 100.0 - benar_pct)
            else:
                benar_pct, salah_pct = 0.0, 0.0

            k1, k2, k3 = st.columns(3)
            k1.metric("Total Masuk", len(view))
            k2.metric("Rata-rata Benar", f"{benar_pct:.1f}%")
            k3.metric("Rata-rata Salah", f"{salah_pct:.1f}%")

            st.dataframe(view, use_container_width=True)
            render_admin_export(view, filename="kharitah-imla-mandzhur-3.csv")
        elif isinstance(df, pd.DataFrame):
            st.info("Belum ada data masuk.")
