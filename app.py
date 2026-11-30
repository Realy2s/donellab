# -*- coding: utf-8 -*-
"""Math Lab — dönel cisim, genel fonksiyon hesaplama ve Gemini destekli soru okuma."""
from __future__ import annotations

import io
import os
import math
import re
import zipfile

import numpy as np
import plotly.graph_objects as go
import streamlit as st
import sympy as sp

import cozum as c
import gemini_servisi as gemini

st.set_page_config(
    page_title="Math Lab | Matematik Atölyesi",
    page_icon="∑",
    layout="wide",
    initial_sidebar_state="auto",
)


# -----------------------------------------------------------------------------
# Hafif matematik temalı arka plan süslemeleri
# NOT: Mevcut tema/arka plan rengi değiştirilmez; yalnızca saydam çizgi ve
# geometrik şekiller katmanı eklenir.
# -----------------------------------------------------------------------------
st.markdown(
    """
    <style>
    /* Renk paletine ve Streamlit tema arka planına dokunmadan dekor katmanı. */
    /* Dekor: hiçbir interaktif öğenin üzerinde katman oluşturma. */
    .stApp {
        background-image: radial-gradient(circle, rgba(118,167,194,.10) 1px, transparent 1.6px);
        background-size: 42px 42px;
    }
    [data-testid="stMainBlockContainer"] {padding-top: 4rem; padding-bottom: 2rem;}
    [data-testid="stColumn"] {min-width: 0;}
    [data-testid="stMetricValue"] {font-size: clamp(1.1rem, 2.3vw, 1.7rem);}
    [data-testid="stMetricValue"] > div {white-space: normal; overflow-wrap: anywhere; text-overflow: clip;}
    [data-testid="stMetricLabel"] p {white-space: normal; overflow-wrap: anywhere;}
    [data-testid="stMarkdownContainer"] p {overflow-wrap: anywhere;}
    [data-testid="stPopoverBody"] {max-width: calc(100vw - 2rem);}
    [data-testid="stDownloadButton"] button {white-space: normal;}
    .mathlab-banner {padding: 1.2rem 1.45rem; border: 1px solid rgba(110,160,190,.35);
        border-radius: 18px; background: linear-gradient(115deg,rgba(20,130,125,.09),rgba(70,130,180,.06));}
    .mathlab-kicker {font-size: .75rem; letter-spacing: .12em; font-weight: 700;}
    .mathlab-title {font-size: clamp(1.6rem, 4vw, 2rem); font-weight: 800; letter-spacing: -.04em; margin: .3rem 0;}
    @media (max-width: 700px) {
        [data-testid="stMainBlockContainer"] {padding-left: .85rem; padding-right: .85rem;}
        .mathlab-banner {padding: .9rem;}
        .st-key-mathlab_topbar [data-testid="stHorizontalBlock"] {flex-wrap: nowrap; align-items: flex-start;}
        .st-key-mathlab_topbar [data-testid="stColumn"]:first-child {flex: 1 1 0; width: auto;}
        .st-key-mathlab_topbar [data-testid="stColumn"]:last-child {flex: 0 0 6.5rem; width: 6.5rem;}
        .mathlab-kicker {letter-spacing: .04em;}
        [data-testid="stMetricValue"] {font-size: 1.15rem;}
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# -----------------------------------------------------------------------------
# Başlangıç ve ortak ayarlar
# -----------------------------------------------------------------------------
DEFAULTS = {
    "main_section": "Dönel Cisim ve STL",
    "f_in": "x^2+1", "a_in": "0", "b_in": "2", "tur": "",
    "soru_metni": "", "mesaj": "",
    "rot_n_disk": 8, "rot_birim_mm": 10.0, "rot_sigdir_mm": 80,
    "rot_model_kind": "Düz cisim", "rot_show_disks": True,
    "math_mode": "Tek Fonksiyon f(x)",
    "math_1d_expr": "x^2+3*x+1", "math_1d_a": "-2", "math_1d_b": "2",
    "math_2d_expr": "x^2+y^2", "math_2d_xmin": -3.0, "math_2d_xmax": 3.0,
    "math_2d_ymin": -3.0, "math_2d_ymax": 3.0,
    "math_2d_n": 61, "math_2d_scale": 5.0,
    "gemini_key_input": "", "gemini_session_key": "", "gemini_source": "server",
    "gemini_model": gemini.DEFAULT_MODEL, "gemini_connection_status": None,
    "gemini_question": "", "gemini_parsed": None,
}
for key, value in DEFAULTS.items():
    # Widget başka sayfada görünmese de değerini koru.
    st.session_state[key] = st.session_state.get(key, value)


def server_gemini_key() -> str:
    try:
        secret = st.secrets.get("GEMINI_API_KEY", "")
        if secret:
            return str(secret).strip()
    except (FileNotFoundError, KeyError):
        pass
    return str(os.getenv("GEMINI_API_KEY", "") or "").strip()


def get_gemini_key() -> str:
    source = st.session_state.get("gemini_source", "server")
    if source == "session":
        return str(st.session_state.get("gemini_session_key", "")).strip()
    if source == "server":
        return server_gemini_key()
    return ""


def clear_gemini_result():
    st.session_state["gemini_parsed"] = None
    st.session_state["gemini_import_note"] = ""
    st.session_state["gemini_connection_status"] = None


def save_gemini_key():
    entered = st.session_state.get("gemini_key_input", "").strip()
    if entered:
        st.session_state["gemini_session_key"] = entered
        st.session_state["gemini_source"] = "session"
        clear_gemini_result()
    st.session_state["gemini_key_input"] = ""


def disconnect_gemini():
    st.session_state["gemini_session_key"] = ""
    st.session_state["gemini_key_input"] = ""
    st.session_state["gemini_source"] = "off"
    clear_gemini_result()


def use_server_gemini():
    disconnect_gemini()
    st.session_state["gemini_source"] = "server"


def safe_api_error(exc):
    # SDK hatasının metni anahtar, URL veya soru içeriği içerebilir.
    code = getattr(exc, "code", None)
    return {
        400: "İstek veya model ayarı geçersiz.",
        401: "API anahtarını kontrol edin.",
        403: "API erişimi veya izinleri yetersiz.",
        404: "Seçilen model bulunamadı veya erişilemiyor.",
        429: "API kotası veya istek sınırı aşıldı.",
        503: "Gemini geçici olarak kullanılamıyor.",
    }.get(code, "Bağlantı, model, kota veya yanıt biçimi kontrol edilmeli.")


def render_settings():
    with st.popover("Ayarlar", icon=":material/settings:", use_container_width=True):
        st.subheader("Görünüm")
        st.caption("Sistem · Açık · Koyu")
        st.write("Temayı değiştirmek için sağ üstteki Streamlit ⋮ menüsündeki tema seçimini kullanın. Grafikler ve tüm bileşenler seçime otomatik uyum sağlar.")
        st.divider()
        st.subheader("Gemini API oturumu")
        key = get_gemini_key()
        source = st.session_state["gemini_source"]
        if key:
            st.success("Anahtar hazır · " + ("Kişisel oturum" if source == "session" else "Sunucu yapılandırması"))
        else:
            st.info("Gemini bağlı değil. Matematik hesaplamaları kullanılabilir.")
        st.text_input("Kişisel API anahtarı", type="password", key="gemini_key_input",
                      help="Yalnızca bu oturumda tutulur; GitHub'a veya diske kaydedilmez.")
        st.button("Anahtarı oturuma kaydet", on_click=save_gemini_key,
                  disabled=not bool(st.session_state.gemini_key_input.strip()), use_container_width=True)
        st.text_input("Gemini model adı", key="gemini_model", on_change=clear_gemini_result)
        if st.button("Bağlantıyı test et", disabled=not bool(key and st.session_state.gemini_model.strip()), use_container_width=True):
            try:
                with st.spinner("Gemini kontrol ediliyor…"):
                    gemini.test_connection(key, st.session_state.gemini_model)
                st.session_state["gemini_connection_status"] = (True, "Gemini bağlantısı doğrulandı.")
            except Exception as exc:
                st.session_state["gemini_connection_status"] = (False, safe_api_error(exc))
        status = st.session_state.get("gemini_connection_status")
        if status:
            (st.success if status[0] else st.error)(status[1])
        st.button("Oturum bağlantısını kes", on_click=disconnect_gemini, use_container_width=True)
        if server_gemini_key():
            st.button("Sunucu anahtarını kullan", on_click=use_server_gemini, use_container_width=True)
        st.caption("Anahtarınızı paylaşmayın. Sunucu anahtarı etkinse istekler sunucunun API kotasını kullanır.")


def clean_expression(value: str) -> str:
    return (value or "").strip().replace("**", "^")


def local_parse_single_question(text: str):
    """Basit ve açık f(x), a, b metnini yerel olarak ayıklar; belirsizse reddeder."""
    t = (text or "").strip().replace("−", "-").replace("×", "*").replace("²", "^2").replace("³", "^3")
    if not t:
        raise ValueError("Önce soru metnini yazın.")
    f_match = re.search(r"(?:f\s*\(\s*x\s*\)|y)\s*=\s*(.+?)(?=\s*[,;]\s*(?:a|b)\s*=|$)", t, re.I)
    a_match = re.search(r"\ba\s*=\s*([^,;\s]+)", t, re.I)
    b_match = re.search(r"\bb\s*=\s*([^,;\s]+)", t, re.I)
    if f_match and a_match and b_match:
        return f_match.group(1).strip(), a_match.group(1), b_match.group(1)
    integral = re.search(r"∫\s*_\s*\{?(-?\d+(?:\.\d+)?|pi)\}?\s*\^\s*\{?(-?\d+(?:\.\d+)?|pi)\}?\s*\((.*?)\)\s*d\s*x", t, re.I)
    if integral:
        return integral.group(3).strip(), integral.group(1), integral.group(2)
    raise ValueError("Soruyu şu biçimde yazın: f(x)=x^2+1, a=0, b=2")


def read_question_callback():
    """Yalnızca dönel cisim sorusunun metnini ayrıştırıp f(x), a ve b alanlarına aktarır.

    Bu bölümde yerel OCR/görsel okuma yoktur. Görsel soru analizi Gemini API
    çalışma alanında tutulur.
    """
    question = str(st.session_state.get("soru_metni", "") or "").strip()
    if not question:
        st.session_state["mesaj"] = "Dönel cisim sorusunu metin olarak yazın. Örnek: f(x)=x^2+1, a=0, b=2"
        return
    try:
        f, a, b = local_parse_single_question(question)
        st.session_state["f_in"] = f
        st.session_state["a_in"] = a
        st.session_state["b_in"] = b
        st.session_state["tur"] = "donel_hacim"
        st.session_state["mesaj"] = (
            f"Dönel cisim girdileri alındı: f(x)={f}, sınırlar [{a}, {b}]. "
            "Hacim ve STL oluşturmadan önce girdileri kontrol edin."
        )
    except Exception as exc:
        st.session_state["mesaj"] = str(exc)


def import_gemini_result():
    """Gemini'den çıkarılan alanları uygun hesaplama ekranına taşır."""
    data = st.session_state.get("gemini_parsed") or {}
    mode = data.get("mode", "unknown")
    expression = str(data.get("function", "") or "").strip()
    if mode == "rotational":
        st.session_state["main_section"] = "Dönel Cisim ve STL"
        st.session_state["f_in"] = expression
        st.session_state["a_in"] = data.get("a", "")
        st.session_state["b_in"] = data.get("b", "")
        st.session_state["tur"] = "donel_hacim"
    elif mode == "single":
        st.session_state["math_single_result"] = None
        st.session_state["math_single_error"] = ""
        st.session_state["main_section"] = "Matematik Hesaplama"
        st.session_state["math_mode"] = "Tek Fonksiyon f(x)"
        st.session_state["math_1d_expr"] = expression
        st.session_state["math_1d_a"] = data.get("a", "")
        st.session_state["math_1d_b"] = data.get("b", "")
    elif mode == "double":
        st.session_state["math_double_result"] = None
        st.session_state["math_double_error"] = ""
        st.session_state["main_section"] = "Matematik Hesaplama"
        st.session_state["math_mode"] = "Çift Değişkenli Fonksiyon f(x,y)"
        st.session_state["math_2d_expr"] = expression
        for source, target in (("x_min", "math_2d_xmin"), ("x_max", "math_2d_xmax"),
                               ("y_min", "math_2d_ymin"), ("y_max", "math_2d_ymax")):
            st.session_state[target] = None
            value = data.get(source)
            if value not in (None, ""):
                try:
                    numeric = float(c.sayi_oku(value))
                    if math.isfinite(numeric):
                        st.session_state[target] = numeric
                except (TypeError, ValueError):
                    pass
    else:
        st.session_state["gemini_import_note"] = "Gemini fonksiyon türünü kesin belirleyemedi. Alanları elle kontrol edin."
        return
    st.session_state["gemini_import_note"] = "Gemini'nin çıkardığı veriler ilgili hesaplama ekranına aktarıldı. Hesaplamadan önce sınırları kontrol edin."


# -----------------------------------------------------------------------------
# Üst bilgi ve ana menü
# -----------------------------------------------------------------------------
topbar = st.container(key="mathlab_topbar")
brand, settings = topbar.columns([4, 1.35], gap="small")
with brand:
    st.markdown("""
    <div class="mathlab-banner">
      <div class="mathlab-kicker">MATEMATİK • ANALİZ • 3B MODELLEME</div>
      <div class="mathlab-title">MATH LAB</div>
      <div>Fonksiyonları hesaplayın, görselleştirin, yapay zekâ ile soruları okuyun ve 3B çıktılar üretin.</div>
    </div>
    """, unsafe_allow_html=True)
with settings:
    render_settings()

with st.sidebar:
    st.title("MATH LAB")
    st.caption("Ana menü")
    section = st.radio("Bölüm seçin", ["Dönel Cisim ve STL", "Matematik Hesaplama", "Problem Çözme"],
                       key="main_section", label_visibility="collapsed")
    st.divider()
    if st.session_state.get("gemini_import_note"):
        st.info(st.session_state["gemini_import_note"])

# -----------------------------------------------------------------------------
# SAYFA 1 — DÖNEL CİSİM VE STL (önceki ayrıntılı ekranın korunmuş akışı)
# -----------------------------------------------------------------------------
def render_rotational_workspace():
    st.title("Dönel Cisim Hacmi ve STL Üretimi")
    st.caption("f(x) eğrisini x ekseni çevresinde döndürün; hacmi, disk yaklaşımını ve dokunsal 3B çıktıları inceleyin.")
    with st.sidebar:
        st.header("Dönel cisim girdileri")
        st.text_input("f(x)", key="f_in", help="Örnek: x, x^2, sqrt(x), sin(x), 2*x+1")
        ca, cb = st.columns(2)
        ca.text_input("Alt sınır (a)", key="a_in")
        cb.text_input("Üst sınır (b)", key="b_in")
        n_disk = st.number_input("Disk sayısı", min_value=1, max_value=100, step=1, key="rot_n_disk")
        c1, c2 = st.columns(2)
        birim_mm = c1.number_input("Birim (mm)", min_value=0.0, max_value=1000.0, help="0 ise otomatik sığdırılır.", key="rot_birim_mm")
        sigdir_mm = c2.number_input("Model boyutu (mm)", min_value=20, max_value=250, key="rot_sigdir_mm")
        st.divider()
        st.subheader("Dönel cisim sorusunu yazın")
        st.caption(
            "Bu alan, x ekseni etrafında döndürülecek fonksiyonun hacmini ve STL modelini "
            "hesaplamak içindir. Sorunuzu metin olarak girin. Fonksiyonu x^2 + 3*x + 1 "
            "gibi; +, -, *, /, ^ ve parantez sembollerini kullanarak yazın."
        )
        st.text_area(
            "Dönel cisim sorusu",
            key="soru_metni",
            height=100,
            placeholder="Örnek: f(x)=x^2+1, a=0, b=2. Eğriyi x ekseni etrafında döndürün.",
            help="Fonksiyonun f(x) ifadesini ve alt/üst sınırları a ve b değerleriyle belirtin.",
        )
        st.button(
            "Dönel cisim bilgilerini aktar",
            on_click=read_question_callback,
            use_container_width=True,
        )
        if st.session_state.get("mesaj"):
            st.info(st.session_state["mesaj"])

    try:
        inputs = (st.session_state["f_in"], st.session_state["a_in"], st.session_state["b_in"], int(n_disk))
        cached = st.session_state.get("rot_cached")
        if cached is None or cached[0] != inputs:
            cached = (inputs, c.hesapla(*inputs))
            st.session_state["rot_cached"] = cached
        s = cached[1]
        scale, shrunk = c.olcek_bul(s, float(birim_mm), float(sigdir_mm))
    except Exception as exc:
        st.session_state.pop("rot_cached", None)
        st.error(f"Hesaplama yapılamadı: {exc}")
        st.info("Örnek başlangıç girdisi: f(x)=x^2+1, a=0, b=2")
        return

    volume = float(s["hacim_say"])
    volume_ml = volume * scale ** 3 / 1000
    show_integral = st.session_state.get("tur") == "integral"
    st.subheader("Hesaplama sonuçları")
    if show_integral:
        st.success(f"Belirli integral / alan: {sp.sstr(s['alan_sem']) if s['alan_sem'] is not None else 'sayısal'} ≈ {s['alan_say']:.5f} birim²")
        st.caption(f"Aynı profil x ekseni etrafında döndürülürse hacim ≈ {volume:.5f} birim³")
    else:
        st.success(f"Dönel cisim hacmi: {sp.sstr(s['hacim_sem']) if s['hacim_sem'] is not None else 'sayısal'} ≈ {volume:.5f} birim³")
        st.caption(f"Eğri altındaki belirli integral ≈ {s['alan_say']:.5f} birim²")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Hacim", f"{volume:.4f}")
    disk_error = abs(s["disk_toplam"] - volume) / abs(volume) * 100 if abs(volume) > 1e-12 else 0.0
    m2.metric(f"{s['n']} disk toplamı", f"{s['disk_toplam']:.4f}", f"fark %{disk_error:.2f}", delta_color="off")
    m3.metric("Model ölçeği", f"{scale:.2f} mm/birim")
    m4.metric("Su hacmi benzetimi", f"{volume_ml:.1f} mL")
    if shrunk:
        st.warning("Model 250 mm baskı alanına sığması için otomatik küçültüldü.")

    tab3d, tab2d, tabdetail, tabstl = st.tabs(["3B model", "2B profil", "Hesap ayrıntıları", "STL ve Braille çıktıları"])
    with tab3d:
        left, right = st.columns([1.5, 1])
        with left:
            model_kind = st.radio("3B görünüm", ["Düz cisim", "Diskler"], horizontal=True, key="rot_model_kind")
            triangles = c.govde_ucgenleri(s, 1.0) if model_kind == "Düz cisim" else c.disk_ucgenleri(s, 1.0, s["dh"] * 0.12)
            if triangles:
                points = np.asarray([v for tri in triangles for v in tri], dtype=float)
                ids = np.arange(len(points)).reshape(-1, 3)
                fig = go.Figure(go.Mesh3d(x=points[:, 0], y=points[:, 1], z=points[:, 2], i=ids[:, 0], j=ids[:, 1], k=ids[:, 2], color="#3b82f6", opacity=1, flatshading=False))
                fig.update_layout(height=500, margin=dict(l=0, r=0, t=10, b=0), scene=dict(aspectmode="data", xaxis_title="x", yaxis_title="y", zaxis_title="z"))
                st.plotly_chart(fig, use_container_width=True, config={"displaylogo": False, "responsive": True})
            else:
                st.warning("3B model oluşturulamadı.")
        with right:
            st.markdown("**Model özellikleri**")
            st.write(f"Fonksiyon: `f(x)={s['f_metin']}`")
            st.write(f"Aralık: [{s['a']:g}, {s['b']:g}]")
            st.write(f"Maksimum yarıçap: {s['rmax']:.4f}")
            st.write(f"Disk kalınlığı: {s['dh']:.4f} birim")
            st.write("Model, üçgen yüzeylerden oluşan kapalı bir katı olarak oluşturulur.")
    with tab2d:
        show_disks = st.checkbox("Disk kesitlerini göster", key="rot_show_disks")
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(x=s["xs"], y=s["r"], name="|f(x)|", line=dict(color="#2563eb", width=3)))
        fig2.add_trace(go.Scatter(x=s["xs"], y=-s["r"], name="-|f(x)|", line=dict(color="#2563eb", dash="dash"), fill="tonexty", fillcolor="rgba(59,130,246,0.12)"))
        if show_disks:
            for i, radius in enumerate(s["disk_r"]):
                x0 = s["a"] + i * s["dh"]
                fig2.add_shape(type="rect", x0=x0, x1=x0+s["dh"], y0=-radius, y1=radius, line=dict(color="#6366f1"), fillcolor="rgba(99,102,241,0.12)")
        fig2.update_layout(height=470, margin=dict(l=5, r=5, t=15, b=5), xaxis_title="x", yaxis_title="Yarıçap")
        st.plotly_chart(fig2, use_container_width=True, config={"displaylogo": False, "responsive": True, "scrollZoom": False})
    with tabdetail:
        st.markdown("**Sembolik ifade ve integral ayrıntıları**")
        st.latex(r"V=\pi\int_a^b [f(x)]^2\,dx")
        st.write("Hacim integrali:", sp.sstr(s["hacim_sem"]) if s["hacim_sem"] is not None else "Sembolik integral bulunamadı; sayısal sonuç kullanıldı.")
        st.write("Profil integrali:", sp.sstr(s["alan_sem"]) if s["alan_sem"] is not None else "Sembolik integral bulunamadı; sayısal sonuç kullanıldı.")
        if s.get("ters_turev") is not None:
            st.write("Hacim integrandının ters türevi:", sp.sstr(s["ters_turev"]))
        st.caption("Hacim, Simpson 1/3 yöntemiyle sayısal olarak da doğrulanır. Disk toplamı orta nokta yaklaşımıdır.")
    with tabstl:
        st.markdown("**STL dışa aktarma**")
        files = c.zip_icerigi(s, scale)
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            for filename, content in files.items():
                archive.writestr(filename, content)
            archive.writestr("OKU.txt", f"f(x)={s['f_metin']}\nAralık=[{s['a']:g},{s['b']:g}]\nHacim={volume:.5f} birim3\nÖlçek={scale:.3f} mm/birim\n")
        safe_name = re.sub(r"[^A-Za-z0-9]+", "_", f"{s['f_metin']}_{s['a']:g}_{s['b']:g}")[:40]
        st.download_button("Dönel cisim ve dokunsal çıktıları ZIP olarak indir", zip_buffer.getvalue(), file_name=f"mathlab_donel_{safe_name}.zip", mime="application/zip", type="primary")
        bcols = st.columns(4)
        for col, (filename, content) in zip(bcols, files.items()):
            col.caption(filename)
            col.download_button("STL indir", content, file_name=filename, mime="model/stl", key=f"rot_dl_{filename}")
        st.subheader("Braille ve dokunsal bilgiler")
        for line in c.etiket_satirlari(s, scale):
            st.markdown(f"<span style='font-size:1.5rem;letter-spacing:.12em'>{c.braille_unicode(line)}</span> &nbsp; `{line}`", unsafe_allow_html=True)
        st.caption("ZIP içinde dönel_cisim, diskler, Braille eksen etiketi ve dokunsal 2B grafik STL dosyaları bulunur.")


# -----------------------------------------------------------------------------
# SAYFA 2 — MATEMATİK HESAPLAMA: TEK / ÇİFT FONKSİYON SEÇİMİ
# -----------------------------------------------------------------------------
def render_math_workspace():
    st.title("Matematik Hesaplama")
    st.caption("Tek değişkenli f(x) ve çift değişkenli f(x,y) fonksiyonlarını birbirinden bağımsız modlarda çözümleyin.")
    mode = st.radio(
        "Fonksiyon türü",
        ["Tek Fonksiyon f(x)", "Çift Değişkenli Fonksiyon f(x,y)"],
        horizontal=True,
        key="math_mode",
    )
    st.divider()

    if mode == "Tek Fonksiyon f(x)":
        st.subheader("Tek Fonksiyon Hesaplama")
        st.latex(r"f:\mathbb{R}\to\mathbb{R},\qquad f(x)")
        with st.form("math_single_form"):
            st.text_input("Fonksiyon f(x)", key="math_1d_expr", help="Örnek: x^3-4*x, sin(x), exp(x), ln(x+2)")
            a1, b1 = st.columns(2)
            with a1:
                st.text_input("Alt sınır (a)", key="math_1d_a")
            with b1:
                st.text_input("Üst sınır (b)", key="math_1d_b")
            submit_single = st.form_submit_button("Tek fonksiyonu hesapla", type="primary", use_container_width=True)
        if submit_single:
            try:
                result = c.hesapla_1b(st.session_state.math_1d_expr, st.session_state.math_1d_a, st.session_state.math_1d_b)
                st.session_state["math_single_result"] = result
                st.session_state["math_single_error"] = ""
            except Exception as exc:
                st.session_state["math_single_result"] = None
                st.session_state["math_single_error"] = str(exc)
        if st.session_state.get("math_single_error"):
            st.error(st.session_state["math_single_error"])
        result = st.session_state.get("math_single_result")
        if result:
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Belirli integral", f"{result['belirli_say']:.6g}")
            m2.metric("Mutlak alan", f"{result['alan_say']:.6g}")
            m3.metric("En küçük f(x)", f"{result['min_y']:.5g}")
            m4.metric("En büyük f(x)", f"{result['max_y']:.5g}")
            tgraph, tdetails = st.tabs(["Fonksiyon grafiği", "Sembolik hesap ayrıntıları"])
            with tgraph:
                curve = go.Figure()
                curve.add_trace(go.Scatter(x=result["xs"], y=result["ys"], mode="lines", name="f(x)", line=dict(width=3)))
                curve.add_hline(y=0, line_dash="dash", line_color="gray")
                curve.update_layout(height=480, xaxis_title="x", yaxis_title="f(x)", margin=dict(l=10, r=10, t=20, b=10))
                st.plotly_chart(curve, use_container_width=True, config={"displaylogo": False, "responsive": True})
            with tdetails:
                st.markdown("**Fonksiyon:**")
                st.latex("f(x)=" + sp.latex(result["f"]))
                st.markdown("**Birinci türev:**")
                st.latex("f'(x)=" + sp.latex(result["turev"]))
                if result["ters_turev"] is not None:
                    st.markdown("**Belirsiz integral:**")
                    st.latex(r"\int f(x)\,dx=" + sp.latex(result["ters_turev"]) + "+C")
                if result["belirli_sem"] is not None:
                    st.markdown("**Belirli integral:**")
                    st.latex(r"\int_a^b f(x)\,dx=" + sp.latex(result["belirli_sem"]))
                st.caption(f"Aralık: [{result['a']:g}, {result['b']:g}] · Sayısal integral: Simpson 1/3 · {result['n_nokta']} örnek nokta")
                st.info("Belirli integral işaretlidir. Mutlak alan, eğrinin x ekseninin altında kalan kısımlarını da pozitif alarak hesaplar.")
        else:
            st.info("Bir fonksiyon ve aralık girip hesapla düğmesine basın.")

    else:
        st.subheader("Çift Değişkenli Fonksiyon Hesaplama")
        st.latex(r"z=f(x,y),\qquad (x,y)\in D")
        with st.form("math_double_form"):
            st.text_input("Fonksiyon f(x,y)", key="math_2d_expr", help="Örnek: x^2+y^2, 2*x*y+sin(x), exp(x*y)+cos(y)")
            r1, r2, r3, r4 = st.columns(4)
            with r1:
                st.number_input("x alt", key="math_2d_xmin", step=0.5)
            with r2:
                st.number_input("x üst", key="math_2d_xmax", step=0.5)
            with r3:
                st.number_input("y alt", key="math_2d_ymin", step=0.5)
            with r4:
                st.number_input("y üst", key="math_2d_ymax", step=0.5)
            opt1, opt2 = st.columns(2)
            with opt1:
                st.number_input("Izgara noktası", min_value=25, max_value=151, step=2, key="math_2d_n")
            with opt2:
                st.number_input("STL ölçeği (mm/birim)", min_value=0.1, max_value=50.0, step=0.5, key="math_2d_scale")
            submit_double = st.form_submit_button("Çift değişkenli fonksiyonu hesapla", type="primary", use_container_width=True)
        if submit_double:
            try:
                result = c.hesapla_2b(
                    st.session_state.math_2d_expr,
                    float(st.session_state.math_2d_xmin), float(st.session_state.math_2d_xmax),
                    float(st.session_state.math_2d_ymin), float(st.session_state.math_2d_ymax),
                    int(st.session_state.math_2d_n),
                )
                st.session_state["math_double_result"] = result
                st.session_state["math_double_error"] = ""
            except Exception as exc:
                st.session_state["math_double_result"] = None
                st.session_state["math_double_error"] = str(exc)
        if st.session_state.get("math_double_error"):
            st.error(st.session_state["math_double_error"])
        result = st.session_state.get("math_double_result")
        if result:
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Net çift integral", f"{result['integral_isaretli']:.6g}")
            m2.metric("Pozitif hacim", f"{result['hacim_pozitif']:.6g}")
            m3.metric("Negatif hacim", f"{result['hacim_negatif']:.6g}")
            m4.metric("Yüzey alanı (yaklaşık)", f"{result['yuzey_alani']:.6g}")
            with st.expander("Kısmi türev ve matematiksel ayrıntılar", expanded=True):
                st.latex("f_x(x,y)=" + sp.latex(result["fx"]))
                st.latex("f_y(x,y)=" + sp.latex(result["fy"]))
                st.latex(r"\iint_D f(x,y)\,dA=" + f"{result['integral_isaretli']:.8g}")
                st.latex(r"A=\iint_D\sqrt{1+f_x^2+f_y^2}\,dA")
                st.caption(f"Sayısal yöntem: bileşik Simpson 1/3 · Izgara: {result['n_nokta']}×{result['n_nokta']}")
                st.info("Pozitif ve negatif hacimler ayrı hesaplanır. Yüzey alanı ve çift integral, verilen dikdörtgen bölgede sayısal olarak yaklaşık hesaplanır.")
            t_surface, t_contour, t_export = st.tabs(["3B yüzey", "Eş yükselti haritası", "STL dışa aktar"])
            with t_surface:
                surface = go.Figure(go.Surface(x=result["xv"], y=result["yv"], z=result["Z"], colorscale="Viridis", colorbar=dict(title="z"), contours={"z": {"show": True, "usecolormap": True, "project_z": True}}))
                surface.update_layout(height=560, margin=dict(l=0, r=0, t=10, b=0), scene=dict(aspectmode="auto", xaxis_title="x", yaxis_title="y", zaxis_title="z=f(x,y)"))
                st.plotly_chart(surface, use_container_width=True, config={"displaylogo": False, "responsive": True, "scrollZoom": False})
            with t_contour:
                contour = go.Figure(go.Contour(x=result["xv"], y=result["yv"], z=result["Z"], colorscale="Viridis", contours=dict(showlabels=True)))
                contour.update_layout(height=500, xaxis_title="x", yaxis_title="y", yaxis=dict(scaleanchor="x", scaleratio=1))
                st.plotly_chart(contour, use_container_width=True, config={"displaylogo": False, "responsive": True, "scrollZoom": False})
            with t_export:
                try:
                    triangles = c.yuzey_stl_ucgenleri_2b(result, float(st.session_state.math_2d_scale))
                    stl_data = c.stl_bayt(triangles)
                    st.download_button("İki değişkenli yüzeyi STL olarak indir", stl_data, file_name="mathlab_fxy_yuzey.stl", mime="model/stl", type="primary")
                    xmet, ymet = st.columns(2)
                    xmet.metric("Üçgen sayısı", f"{len(triangles):,}")
                    ymet.metric("STL dosya boyutu", f"{len(stl_data)/1024:.1f} KB")
                    st.warning("STL dosyasını baskıdan önce dilimleyicide açıp ölçüleri ve yüzey bütünlüğünü kontrol edin.")
                except Exception as exc:
                    st.error(f"STL üretilemedi: {exc}")
        else:
            st.info("f(x,y) ifadesini ve x-y aralıklarını girip hesaplama düğmesine basın.")


# -----------------------------------------------------------------------------
# SAYFA 3 — GEMINI API / GÖRSEL VE METİN SORUSU ÇÖZÜMLEME
# -----------------------------------------------------------------------------
def render_gemini_workspace():
    st.title("Problem Çözme")
    st.caption("Google Gemini, matematik sorusundan fonksiyon türünü ve sınırları çıkarır. Son hesaplamayı Math Lab'in SymPy motoru yapar.")
    key = get_gemini_key()
    model = st.session_state["gemini_model"].strip()
    if key:
        st.success("API anahtarı hazır · Model: " + (model or gemini.DEFAULT_MODEL))
    else:
        st.warning("Sağ üstteki Ayarlar bölümünden Gemini bağlantısı oluşturun.")
    st.caption("Anahtar, model ve bağlantı testi sağ üstteki Ayarlar panelinde bulunur.")
    st.divider()
    st.subheader("Gemini ile fotoğraf veya metinden matematik verisi çıkar")
    st.caption("Analiz için soru metni ve varsa fotoğraf Google Gemini API hizmetine gönderilir. Kişisel veya gizli bilgi yüklemeyin.")
    with st.form("gemini_question_form"):
        question = st.text_area("Matematik sorusu", key="gemini_question", height=130, max_chars=12000, placeholder="Örnek: f(x,y)=x^2+y^2 fonksiyonunu x ve y -3 ile 3 arasında inceleyin.")
        image_file = st.file_uploader("Gemini'ye gönderilecek soru fotoğrafı (isteğe bağlı)", type=["png", "jpg", "jpeg", "webp"], key="gemini_image_upload")
        submitted = st.form_submit_button("Gemini ile soruyu analiz et", type="primary", use_container_width=True)
    if submitted:
        st.session_state["gemini_parsed"] = None
        st.session_state["gemini_import_note"] = ""
        if not key:
            st.error("Önce sağ üstteki Ayarlar panelinden API anahtarını kaydedin veya sunucu anahtarını etkinleştirin.")
        else:
            image_bytes = image_file.getvalue() if image_file is not None else None
            image_mime = getattr(image_file, "type", None) if image_file is not None else None
            try:
                with st.spinner("Gemini soru metnini ve varsa fotoğrafı inceliyor..."):
                    parsed = gemini.analyze_question(key, question, image_bytes, image_mime, model)
                st.session_state["gemini_parsed"] = parsed
                st.success("Soru alanları çıkarıldı. Matematiksel sonuçlar aktarım sonrası Math Lab motorunda hesaplanır.")
            except Exception as exc:
                st.error("Gemini soruyu analiz edemedi: " + safe_api_error(exc))
    parsed = st.session_state.get("gemini_parsed")
    if parsed:
        st.subheader("Gemini'nin çıkardığı alanlar")
        c1, c2 = st.columns([1, 1])
        with c1:
            st.json(parsed)
        with c2:
            mode_label = {"single": "Tek fonksiyon f(x)", "double": "Çift değişkenli f(x,y)", "rotational": "Dönel cisim ve STL", "unknown": "Belirsiz"}.get(parsed.get("mode"), "Belirsiz")
            st.caption("Algılanan soru türü")
            st.subheader(mode_label)
            st.write("**Fonksiyon:**", parsed.get("function") or "Bulunamadı")
            st.write("**İşlem:**", parsed.get("task") or "Belirlenemedi")
            st.write("**Not:**", parsed.get("notes") or "Yok")
        if parsed.get("mode") in {"single", "double", "rotational"}:
            st.button("Çıkarılan verileri ilgili hesaplama bölümüne aktar", type="primary", on_click=import_gemini_result)
            if st.session_state.get("gemini_import_note"):
                st.info(st.session_state["gemini_import_note"])
        else:
            st.warning("Fonksiyon türü belirsiz. Soruyu daha açık yazın veya daha net bir görsel yükleyin.")
    with st.expander("API anahtarı nasıl tanımlanır?", expanded=not bool(key)):
        st.markdown(
            """Streamlit Cloud'da uygulamanın **Settings → Secrets** alanına şu satırı ekleyin:

```toml
GEMINI_API_KEY = \"Google AI Studio anahtarınız\"
```

Kaydedince uygulamayı yeniden başlatın. Anahtarı GitHub dosyalarına, README'ye veya herkese açık koda yazmayın. Sağ üstteki Ayarlar panelindeki parola kutusu yalnızca geçerli oturum için geçici giriş sağlar."""
        )


# -----------------------------------------------------------------------------
# Ana sayfa yönlendirme
# -----------------------------------------------------------------------------
if section == "Dönel Cisim ve STL":
    render_rotational_workspace()
elif section == "Matematik Hesaplama":
    render_math_workspace()
else:
    render_gemini_workspace()
