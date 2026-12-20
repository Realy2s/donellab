# -*- coding: utf-8 -*-
"""Math Lab — dönel cisim, genel fonksiyon hesaplama ve Gemini destekli soru okuma."""
from __future__ import annotations

import io
import os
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
    initial_sidebar_state="expanded",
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
    .stApp {
        position: relative;
        isolation: isolate;
    }
    .stApp::before {
        content: "";
        position: fixed;
        inset: 0;
        z-index: 0;
        pointer-events: none;
        opacity: 1;
        background-image:
            /* Sol üstte ince eş merkezli halkalar */
            radial-gradient(circle at 11% 17%,
                transparent 0 54px,
                rgba(72, 201, 176, .105) 55px 56px,
                transparent 57px 91px,
                rgba(72, 201, 176, .055) 92px 93px,
                transparent 94px 128px),
            /* Sağ tarafta büyük, düşük kontrastlı bir geometri halkası */
            radial-gradient(circle at 91% 31%,
                transparent 0 82px,
                rgba(104, 160, 220, .085) 83px 84px,
                transparent 85px 126px,
                rgba(104, 160, 220, .045) 127px 128px,
                transparent 129px 171px),
            /* Alt bölümde yarım daire hissi veren halkalar */
            radial-gradient(circle at 42% 112%,
                transparent 0 105px,
                rgba(72, 201, 176, .055) 106px 107px,
                transparent 108px 157px,
                rgba(72, 201, 176, .035) 158px 159px,
                transparent 160px),
            /* Çok hafif noktalı koordinat dokusu */
            radial-gradient(circle, rgba(118, 167, 194, .10) 1px, transparent 1.6px);
        background-size: auto, auto, auto, 42px 42px;
        background-position: center, center, center, 0 0;
        background-repeat: no-repeat, no-repeat, no-repeat, repeat;
    }
    /* Dekor katmanı içeriğin ve menülerin arkasında kalır. */
    .stApp [data-testid="stAppViewContainer"],
    .stApp [data-testid="stSidebar"] {
        position: relative;
        z-index: 1;
    }
    /* İnce, düşük belirginlikte köşe çizgileri; arka plan rengini kapatmaz. */
    .stApp [data-testid="stAppViewContainer"]::after {
        content: "";
        position: fixed;
        inset: 0;
        pointer-events: none;
        z-index: 0;
        opacity: .34;
        background-image:
            linear-gradient(135deg, transparent 0 49.92%, rgba(85, 171, 184, .055) 50%, transparent 50.08%),
            linear-gradient(45deg, transparent 0 49.94%, rgba(113, 151, 205, .04) 50%, transparent 50.06%);
        background-size: 390px 390px, 520px 520px;
        background-position: 8% 14%, 96% 88%;
        background-repeat: no-repeat;
    }
    @media (max-width: 700px) {
        .stApp::before {
            opacity: .78;
            background-size: auto, auto, auto, 50px 50px;
        }
    }
    @media (prefers-reduced-motion: reduce) {
        .stApp::before, .stApp [data-testid="stAppViewContainer"]::after {
            transition: none !important;
            animation: none !important;
        }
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
    "math_mode": "Tek Fonksiyon f(x)",
    "math_1d_expr": "x^2+3*x+1", "math_1d_a": "-2", "math_1d_b": "2",
    "math_2d_expr": "x^2+y^2", "math_2d_xmin": -3.0, "math_2d_xmax": 3.0,
    "math_2d_ymin": -3.0, "math_2d_ymax": 3.0,
    "math_2d_n": 61, "math_2d_scale": 5.0,
    "gemini_key_input": "", "gemini_model": gemini.DEFAULT_MODEL,
    "appearance_mode": "Sistem",
    "gemini_question": "", "gemini_parsed": None,
}
for key, value in DEFAULTS.items():
    st.session_state.setdefault(key, value)
# Eski sürümdeki menü etiketini yeni ada taşı.
if st.session_state.get("main_section") == "Gemini API":
    st.session_state["main_section"] = "Gemini Soru Analizi"

# Görünüm tercihi:
# Sistem ve Koyu Streamlit koyu tema renklerini kullanır.
# Açık tema yalnızca arayüz yüzeylerini ve metin kontrastını değiştirir;
# .stApp::before ve ::after dekor katmanları yukarıdaki sabit CSS olarak kalır.
appearance_mode = st.session_state.get("appearance_mode", "Sistem")

if appearance_mode in ("Sistem", "Koyu"):
    st.markdown(
        """
        <style>
        /* Ana arka planı sabit bir renge zorlamıyoruz: Streamlit'in seçili
           tema rengini kullanıyoruz (varsayılan koyu tema dahil). */
        .stApp, [data-testid="stAppViewContainer"] {
            background-color: var(--background-color) !important;
            color: var(--text-color) !important;
            color-scheme: dark;
        }
        [data-testid="stSidebar"] {
            background-color: var(--secondary-background-color) !important;
            color: var(--text-color) !important;
        }
        [data-testid="stHeader"] { background: var(--background-color) !important; }
        .stApp .block-container { background: transparent !important; }
        .stApp p, .stApp label, .stApp h1, .stApp h2, .stApp h3,
        .stApp h4, .stApp h5, .stApp li,
        .stApp [data-testid="stMarkdownContainer"],
        .stApp [data-testid="stWidgetLabel"] {
            color: var(--text-color);
        }
        .stApp [data-testid="stCaptionContainer"],
        .stApp small { color: var(--text-color) !important; opacity: .76; }
        .stApp input, .stApp textarea,
        .stApp [data-baseweb="input"] > div,
        .stApp [data-baseweb="textarea"] > div,
        .stApp [data-baseweb="select"] > div,
        .stApp [data-testid="stNumberInput"] input {
            background-color: var(--secondary-background-color) !important;
            color: var(--text-color) !important;
            border-color: rgba(180,190,202,.30) !important;
        }
        .stApp input::placeholder, .stApp textarea::placeholder { color: var(--text-color) !important; opacity: .62; }
        .stApp [data-testid="stMetric"] {
            background: var(--secondary-background-color) !important;
            border: 1px solid rgba(180,190,202,.18) !important;
            border-radius: 12px;
            padding: .65rem .8rem;
        }
        .stApp [data-testid="stMetricLabel"], .stApp [data-testid="stMetricValue"],
        .stApp [data-testid="stMetricDelta"] { color: #e7edf5 !important; }
        .stApp [data-testid="stTabs"] [role="tab"] { color: #e2e7ed !important; }
        .stApp [data-testid="stTabs"] [role="tab"][aria-selected="true"] {
            color: #70d9c7 !important;
            border-bottom-color: #35b9a5 !important;
        }
        .stApp [data-testid="stExpander"] details,
        .stApp [data-testid="stExpander"] summary {
            background: var(--secondary-background-color) !important;
            color: var(--text-color) !important;
            border-color: rgba(180,190,202,.18) !important;
        }
        .stApp [data-testid="stExpander"] [data-testid="stMarkdownContainer"] * { color: #e7edf5; }
        .stApp [data-testid="stDataFrame"], .stApp table {
            color: #e7edf5 !important;
        }
        .stApp [data-testid="stFileUploader"] section {
            background: var(--secondary-background-color) !important;
            border-color: rgba(180,190,202,.30) !important;
        }
        .stApp [data-testid="stFileUploader"] section, 
        .stApp [data-testid="stFileUploader"] section * { color: #e7edf5 !important; }
        .stApp [data-testid="stAlert"] { border-radius: 12px; }
        .stApp .mathlab-hero {
            color: #f0f2f5 !important;
            background: linear-gradient(115deg, rgba(25,29,35,.76), rgba(12,14,18,.82));
            border: 1px solid rgba(170,180,190,.20);
        }
        .stApp .mathlab-hero .mathlab-kicker { color: #48c9b0 !important; }
        .stApp .stButton > button[kind="primary"],
        .stApp .stFormSubmitButton > button[kind="primary"],
        .stApp .stDownloadButton > button,
        .stApp button[data-testid="stBaseButton-primary"] {
            background: #147d72 !important;
            color: #ffffff !important;
            border: 1px solid #26988a !important;
        }
        .stApp .stButton > button[kind="primary"]:hover,
        .stApp .stFormSubmitButton > button[kind="primary"]:hover,
        .stApp .stDownloadButton > button:hover,
        .stApp button[data-testid="stBaseButton-primary"]:hover {
            background: #1b9587 !important;
            border-color: #43b6a6 !important;
        }
        .stApp [data-baseweb="popover"], .stApp [role="listbox"] {
            background: var(--secondary-background-color) !important;
            color: var(--text-color) !important;
        }
        .stApp [role="option"] { color: var(--text-color) !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )
else:  # Açık tema
    st.markdown(
        """
        <style>
        /* Ana yüzeyler: açık gri-beyaz, sabit geometrik dekor arkada kalır. */
        .stApp, [data-testid="stAppViewContainer"] {
            background-color: #f4f7fb !important;
            color: #172033 !important;
            color-scheme: light;
        }
        [data-testid="stSidebar"] {
            background-color: #eaf0f7 !important;
            color: #172033 !important;
            border-right: 1px solid #d3deea !important;
        }
        [data-testid="stHeader"] { background: rgba(244,247,251,.94) !important; }
        .stApp .block-container { background: transparent !important; }

        /* Metinler: hiçbir başlık veya widget etiketi beyaz kalmasın. */
        .stApp, .stApp p, .stApp label, .stApp h1, .stApp h2,
        .stApp h3, .stApp h4, .stApp h5, .stApp li,
        .stApp [data-testid="stMarkdownContainer"],
        .stApp [data-testid="stMarkdownContainer"] p,
        .stApp [data-testid="stMarkdownContainer"] span,
        .stApp [data-testid="stMarkdownContainer"] li,
        .stApp [data-testid="stMarkdownContainer"] strong,
        .stApp [data-testid="stWidgetLabel"],
        .stApp [data-testid="stWidgetLabel"] p,
        .stApp [data-testid="stRadio"] label,
        .stApp [data-testid="stCheckbox"] label {
            color: #172033 !important;
        }
        .stApp [data-testid="stCaptionContainer"],
        .stApp [data-testid="stCaptionContainer"] *,
        .stApp small { color: #526174 !important; }
        .stApp a { color: #075e9b !important; }
        .stApp code, .stApp pre {
            color: #263449 !important;
            background-color: #e9eff6 !important;
            border-color: #d5dfeb !important;
        }

        /* Text alanları, sayısal girişler ve seçim kutuları. */
        .stApp input, .stApp textarea,
        .stApp [data-baseweb="input"] > div,
        .stApp [data-baseweb="textarea"] > div,
        .stApp [data-baseweb="select"] > div,
        .stApp [data-testid="stNumberInput"] input {
            background-color: #ffffff !important;
            color: #172033 !important;
            -webkit-text-fill-color: #172033 !important;
            border-color: #b9c8d8 !important;
            box-shadow: none !important;
        }
        .stApp input::placeholder, .stApp textarea::placeholder {
            color: #68788c !important;
            -webkit-text-fill-color: #68788c !important;
            opacity: 1 !important;
        }
        .stApp [data-baseweb="select"] *,
        .stApp [data-baseweb="input"] *,
        .stApp [data-baseweb="textarea"] * { color: #172033 !important; }
        .stApp [data-baseweb="select"] svg { fill: #526174 !important; }
        .stApp [data-testid="stNumberInput"] button {
            background: #e8eef5 !important;
            color: #172033 !important;
            border-color: #b9c8d8 !important;
        }

        /* Düğmeler: ana işlemler dolu koyu yeşil/teal ve beyaz yazılı. */
        .stApp .stButton > button[kind="primary"],
        .stApp .stFormSubmitButton > button[kind="primary"],
        .stApp .stDownloadButton > button,
        .stApp button[data-testid="stBaseButton-primary"] {
            background: #126b5d !important;
            color: #ffffff !important;
            -webkit-text-fill-color: #ffffff !important;
            border: 1px solid #126b5d !important;
            border-radius: 10px !important;
            font-weight: 650 !important;
            box-shadow: 0 2px 6px rgba(15, 75, 67, .16) !important;
        }
        .stApp .stButton > button[kind="primary"] *,
        .stApp .stFormSubmitButton > button[kind="primary"] *,
        .stApp .stDownloadButton > button *,
        .stApp button[data-testid="stBaseButton-primary"] * { color: #ffffff !important; }
        .stApp .stButton > button[kind="primary"]:hover,
        .stApp .stFormSubmitButton > button[kind="primary"]:hover,
        .stApp .stDownloadButton > button:hover,
        .stApp button[data-testid="stBaseButton-primary"]:hover {
            background: #0e594e !important;
            border-color: #0e594e !important;
        }
        .stApp .stButton > button[kind="secondary"],
        .stApp button[data-testid="stBaseButton-secondary"] {
            background: #ffffff !important;
            color: #173047 !important;
            -webkit-text-fill-color: #173047 !important;
            border: 1px solid #a9bacb !important;
            border-radius: 10px !important;
        }
        .stApp .stButton > button[kind="secondary"] *,
        .stApp button[data-testid="stBaseButton-secondary"] * { color: #173047 !important; }
        .stApp .stButton > button[kind="secondary"]:hover,
        .stApp button[data-testid="stBaseButton-secondary"]:hover { background: #e7eff6 !important; }

        /* Kartlar, ölçüm kutuları, açılır paneller ve sekmeler. */
        .stApp [data-testid="stMetric"] {
            background: #ffffff !important;
            border: 1px solid #d5dfe9 !important;
            border-radius: 12px !important;
            padding: .65rem .8rem !important;
            box-shadow: 0 2px 8px rgba(29, 52, 75, .045) !important;
        }
        .stApp [data-testid="stMetricLabel"],
        .stApp [data-testid="stMetricLabel"] *,
        .stApp [data-testid="stMetricValue"],
        .stApp [data-testid="stMetricDelta"] { color: #172033 !important; }
        .stApp [data-testid="stTabs"] [role="tab"] {
            color: #34465a !important;
            border-bottom-color: #cbd6e2 !important;
        }
        .stApp [data-testid="stTabs"] [role="tab"][aria-selected="true"] {
            color: #0d665b !important;
            border-bottom: 3px solid #147d6e !important;
        }
        .stApp [data-testid="stExpander"] details,
        .stApp [data-testid="stExpander"] summary,
        .stApp [data-testid="stExpander"] summary * {
            background: #ffffff !important;
            color: #172033 !important;
            border-color: #d2dce7 !important;
        }
        .stApp [data-testid="stExpander"] [data-testid="stMarkdownContainer"] * { color: #172033 !important; }
        .stApp [data-testid="stForm"] {
            background: rgba(255,255,255,.82) !important;
            border-color: #d4dee9 !important;
        }
        .stApp [data-testid="stDataFrame"], .stApp table {
            color: #172033 !important;
            background: #ffffff !important;
        }
        .stApp th, .stApp td { color: #172033 !important; }

        /* Fotoğraf yükleyici ve açılır seçim listeleri. */
        .stApp [data-testid="stFileUploader"] section {
            background: #ffffff !important;
            border: 1px dashed #9aafc3 !important;
        }
        .stApp [data-testid="stFileUploader"] section,
        .stApp [data-testid="stFileUploader"] section * {
            color: #243449 !important;
        }
        .stApp [data-testid="stFileUploader"] button {
            background: #e8eff6 !important;
            color: #173047 !important;
            border: 1px solid #a9bacb !important;
        }
        .stApp [data-baseweb="popover"],
        .stApp [data-baseweb="popover"] *,
        .stApp [role="listbox"], .stApp [role="option"] {
            background-color: #ffffff !important;
            color: #172033 !important;
        }
        .stApp [role="option"][aria-selected="true"] { background: #e4f1ee !important; }
        .stApp [data-testid="stAlert"] { border-radius: 12px !important; }
        .stApp [data-testid="stAlert"] p,
        .stApp [data-testid="stAlert"] span { color: #172033 !important; }

        /* Üst başlık açık temada da açık yüzey/koyu metin kullanır. */
        .stApp .mathlab-hero {
            color: #172033 !important;
            background: linear-gradient(115deg, rgba(235,245,248,.96), rgba(245,249,253,.96)) !important;
            border: 1px solid #cbdbe5 !important;
            box-shadow: 0 3px 12px rgba(28,55,78,.05);
        }
        .stApp .mathlab-hero .mathlab-kicker { color: #126b5d !important; }
        .stApp .mathlab-hero * { color: #172033; }
        .stApp .mathlab-hero .mathlab-kicker { color: #126b5d !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def get_gemini_key() -> str:
    """Önce arayüzde girilen oturum anahtarını, sonra Cloud Secrets/env'i kullan."""
    entered = str(st.session_state.get("gemini_key_input", "") or "").strip()
    if entered:
        return entered
    try:
        secret = st.secrets.get("GEMINI_API_KEY", "")
        if secret:
            return str(secret).strip()
    except Exception:
        pass
    return str(os.getenv("GEMINI_API_KEY", "") or "").strip()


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
        if expression:
            st.session_state["f_in"] = expression
        if data.get("a"):
            st.session_state["a_in"] = data["a"]
        if data.get("b"):
            st.session_state["b_in"] = data["b"]
        st.session_state["tur"] = "donel_hacim"
    elif mode == "single":
        st.session_state["main_section"] = "Matematik Hesaplama"
        st.session_state["math_mode"] = "Tek Fonksiyon f(x)"
        if expression:
            st.session_state["math_1d_expr"] = expression
        if data.get("a"):
            st.session_state["math_1d_a"] = data["a"]
        if data.get("b"):
            st.session_state["math_1d_b"] = data["b"]
    elif mode == "double":
        st.session_state["main_section"] = "Matematik Hesaplama"
        st.session_state["math_mode"] = "Çift Değişkenli Fonksiyon f(x,y)"
        if expression:
            st.session_state["math_2d_expr"] = expression
        for source, target in (("x_min", "math_2d_xmin"), ("x_max", "math_2d_xmax"),
                               ("y_min", "math_2d_ymin"), ("y_max", "math_2d_ymax")):
            value = data.get(source)
            if value not in (None, ""):
                try:
                    st.session_state[target] = float(value)
                except (TypeError, ValueError):
                    pass
    else:
        st.session_state["gemini_import_note"] = "Gemini fonksiyon türünü kesin belirleyemedi. Alanları elle kontrol edin."
        return
    st.session_state["gemini_import_note"] = "Gemini'nin çıkardığı veriler ilgili hesaplama ekranına aktarıldı. Hesaplamadan önce sınırları kontrol edin."


# -----------------------------------------------------------------------------
# Üst bilgi ve ana menü
# -----------------------------------------------------------------------------
st.markdown(
    """<div class="mathlab-hero" style="padding:1.2rem 1.45rem;border-radius:18px;margin-bottom:1rem">
    <div class="mathlab-kicker" style="font-size:.75rem;letter-spacing:.16em;font-weight:700">MATEMATİK • ANALİZ • 3B MODELLEME</div>
    <div style="font-size:2rem;font-weight:800;letter-spacing:-.04em;margin:.3rem 0">MATH LAB</div>
    <div style="opacity:.88">Fonksiyonları hesaplayın, görselleştirin, yapay zekâ ile soruları okuyun ve 3B çıktılar üretin.</div></div>""",
    unsafe_allow_html=True,
)

with st.sidebar:
    st.title("MATH LAB")
    st.caption("Ana menü")
    section = st.radio(
        "Bölüm seçin",
        ["Dönel Cisim ve STL", "Matematik Hesaplama", "Gemini Soru Analizi", "Ayarlar"],
        key="main_section",
        label_visibility="collapsed",
    )
    st.divider()
    st.caption("Görünüm ve API bağlantısı Ayarlar bölümünde yönetilir.")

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
        n_disk = st.number_input("Disk sayısı", min_value=1, max_value=100, value=8, step=1, key="rot_n_disk")
        c1, c2 = st.columns(2)
        birim_mm = c1.number_input("Birim (mm)", min_value=0.0, max_value=1000.0, value=10.0, help="0 ise otomatik sığdırılır.", key="rot_birim_mm")
        sigdir_mm = c2.number_input("Model boyutu (mm)", min_value=20, max_value=250, value=80, key="rot_sigdir_mm")
        st.divider()
        st.subheader("Dönel cisim sorusunu yazın")
        st.caption(
            "Bu alan, x ekseni etrafında döndürülecek fonksiyonun hacmini ve STL modelini "
            "hesaplamak içindir. Soruyu metin olarak girin; görsel yükleme bu bölümde yoktur."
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
        s = c.hesapla(st.session_state["f_in"], st.session_state["a_in"], st.session_state["b_in"], int(n_disk))
        scale, shrunk = c.olcek_bul(s, float(birim_mm), float(sigdir_mm))
    except Exception as exc:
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
            model_kind = st.radio("3B görünüm", ["Düz cisim", "Birleşik disk modeli"], horizontal=True, key="rot_model_kind")
            triangles = c.govde_ucgenleri(s, 1.0) if model_kind == "Düz cisim" else c.disk_ucgenleri(s, 1.0)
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
        show_disks = st.checkbox("Disk katmanlarını profilde göster", value=True, key="rot_show_disks")
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(x=s["xs"], y=s["r"], name="f(x)", line=dict(color="#2563eb", width=3)))
        fig2.add_trace(go.Scatter(x=s["xs"], y=-s["r"], name="-f(x)", line=dict(color="#2563eb", dash="dash"), fill="tonexty", fillcolor="rgba(59,130,246,0.12)"))
        if show_disks:
            for i, radius in enumerate(s["disk_r"]):
                x0 = s["a"] + i * s["dh"]
                fig2.add_shape(type="rect", x0=x0, x1=x0+s["dh"], y0=-radius, y1=radius, line=dict(color="#6366f1"), fillcolor="rgba(99,102,241,0.12)")
        fig2.update_layout(height=470, margin=dict(l=5, r=5, t=15, b=5), xaxis_title="x", yaxis_title="f(x)")
        st.plotly_chart(fig2, use_container_width=True)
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
        st.caption("ZIP içinde dönel cisim, tek parça ve birleşik disk modeli, Braille eksen etiketi ve dokunsal 2B grafik STL dosyaları bulunur.")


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
                st.plotly_chart(surface, use_container_width=True, config={"displaylogo": False, "responsive": True, "scrollZoom": True})
            with t_contour:
                contour = go.Figure(go.Contour(x=result["xv"], y=result["yv"], z=result["Z"], colorscale="Viridis", contours=dict(showlabels=True)))
                contour.update_layout(height=500, xaxis_title="x", yaxis_title="y", yaxis=dict(scaleanchor="x", scaleratio=1))
                st.plotly_chart(contour, use_container_width=True)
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
# SAYFA 3 — AYARLAR: GÖRÜNÜM VE GEMINI API
# -----------------------------------------------------------------------------
def render_settings_workspace():
    st.title("Ayarlar")
    st.caption("Uygulama görünümünü ve Gemini bağlantısını buradan yönetin.")

    st.subheader("Görünüm")
    st.radio(
        "Tema",
        ["Sistem", "Koyu", "Açık"],
        horizontal=True,
        key="appearance_mode",
        help="Sistem ve Koyu Streamlit koyu tema renklerini kullanır. Açık tema arayüz renklerini değiştirir; geometrik desen sabit kalır.",
    )
    current_theme = st.session_state.get("appearance_mode", "Sistem")
    if current_theme == "Koyu":
        st.info("Koyu tema seçili. Streamlit koyu tema renkleri ve geometrik arka plan kullanılır.")
    elif current_theme == "Açık":
        st.info("Açık tema seçili. Değişiklik bu oturumda uygulanır.")
    else:
        st.info("Sistem görünümü seçili. Streamlit koyu tema renkleri ve geometrik arka plan kullanılır.")

    st.divider()
    st.subheader("Gemini API bağlantısı")
    st.write("Gemini, yazılı soruları ve yüklediğiniz soru görsellerini matematiksel alanlara ayırır. Hesaplamaları Math Lab'in matematik motoru yapar.")
    st.text_input(
        "Gemini API anahtarı",
        type="password",
        key="gemini_key_input",
        help="Buraya girilen anahtar yalnızca mevcut oturumda tutulur. Kalıcı kullanım için Streamlit Cloud Secrets bölümünü kullanın.",
    )
    st.text_input(
        "Gemini model adı",
        key="gemini_model",
        help="Varsayılan model: " + gemini.DEFAULT_MODEL,
    )
    key = get_gemini_key()
    left, right = st.columns([1, 2])
    with left:
        if key:
            st.success("API anahtarı bulundu")
        else:
            st.warning("API anahtarı henüz tanımlanmadı")
    with right:
        st.caption("Anahtar kaynağı: oturum girişi, Streamlit Secrets veya GEMINI_API_KEY ortam değişkeni.")

    if st.button("Gemini bağlantısını test et", type="primary", disabled=not bool(key)):
        try:
            with st.spinner("Gemini bağlantısı kontrol ediliyor..."):
                response_text = gemini.test_connection(key, st.session_state.get("gemini_model", gemini.DEFAULT_MODEL))
            st.success("Gemini bağlantısı başarılı. Yanıt: " + response_text[:200])
        except Exception as exc:
            st.error(f"Gemini bağlantı testi başarısız: {exc}")

    with st.expander("Gemini API anahtarını kalıcı tanımlama", expanded=not bool(key)):
        st.markdown(
            """Streamlit Cloud'da **App settings → Secrets** alanına şu satırı ekleyin:

```toml
GEMINI_API_KEY = "Google AI Studio anahtarınız"
```

Kaydedince uygulama yeniden başlatılır ve anahtar otomatik alınır. Anahtarı GitHub'a, Python dosyalarına veya herkese açık kodlara yazmayın."""
        )


# -----------------------------------------------------------------------------
# SAYFA 4 — GEMINI SORU ANALİZİ / GÖRSEL VE METİN
# -----------------------------------------------------------------------------
def render_gemini_workspace():
    st.title("Gemini ile Soru Analizi")
    st.caption("Soruyu metin veya görselle Gemini'ye gönderin; çıkarılan fonksiyon ve sınırları ilgili hesaplama bölümüne aktarın.")
    key = get_gemini_key()
    model = st.session_state.get("gemini_model", gemini.DEFAULT_MODEL)
    if key:
        st.success("Gemini API bağlantı anahtarı tanımlı. Model ve bağlantı ayarları Ayarlar bölümünde.")
    else:
        st.warning("Gemini API anahtarı eksik. Önce Ayarlar bölümünden anahtar girin.")

    st.divider()
    st.subheader("Gemini ile fotoğraf veya metinden matematik verisi çıkar")
    with st.form("gemini_question_form"):
        question = st.text_area("Matematik sorusu", key="gemini_question", height=130, placeholder="Örnek: f(x,y)=x^2+y^2 fonksiyonunu x ve y -3 ile 3 arasında inceleyin.")
        image_file = st.file_uploader("Gemini'ye gönderilecek soru fotoğrafı (isteğe bağlı)", type=["png", "jpg", "jpeg", "webp"], key="gemini_image_upload")
        submitted = st.form_submit_button("Gemini ile soruyu analiz et", type="primary", use_container_width=True)
    if submitted:
        if not key:
            st.error("Önce Ayarlar bölümünden Gemini API anahtarını girin veya Streamlit Secrets alanına GEMINI_API_KEY ekleyin.")
        else:
            image_bytes = image_file.getvalue() if image_file is not None else None
            image_mime = getattr(image_file, "type", None) if image_file is not None else None
            try:
                with st.spinner("Gemini soru metnini ve varsa fotoğrafı inceliyor..."):
                    parsed = gemini.analyze_question(key, question, image_bytes, image_mime, model)
                st.session_state["gemini_parsed"] = parsed
                st.success("Soru alanları çıkarıldı. Matematiksel sonuçlar aktarım sonrası Math Lab motorunda hesaplanır.")
            except Exception as exc:
                st.error(f"Gemini soruyu analiz edemedi: {exc}")
    parsed = st.session_state.get("gemini_parsed")
    if parsed:
        st.subheader("Gemini'nin çıkardığı alanlar")
        c1, c2 = st.columns([1, 1])
        with c1:
            st.json(parsed)
        with c2:
            mode_label = {"single": "Tek fonksiyon f(x)", "double": "Çift değişkenli f(x,y)", "rotational": "Dönel cisim ve STL", "unknown": "Belirsiz"}.get(parsed.get("mode"), "Belirsiz")
            st.metric("Algılanan soru türü", mode_label)
            st.write("**Fonksiyon:**", parsed.get("function") or "Bulunamadı")
            st.write("**İşlem:**", parsed.get("task") or "Belirlenemedi")
            st.write("**Not:**", parsed.get("notes") or "Yok")
        if parsed.get("mode") in {"single", "double", "rotational"}:
            st.button("Çıkarılan verileri ilgili hesaplama bölümüne aktar", type="primary", on_click=import_gemini_result)
            if st.session_state.get("gemini_import_note"):
                st.info(st.session_state["gemini_import_note"])
        else:
            st.warning("Fonksiyon türü belirsiz. Soruyu daha açık yazın veya daha net bir görsel yükleyin.")


# -----------------------------------------------------------------------------
# Ana sayfa yönlendirme
# -----------------------------------------------------------------------------
if section == "Dönel Cisim ve STL":
    render_rotational_workspace()
elif section == "Matematik Hesaplama":
    render_math_workspace()
elif section == "Gemini Soru Analizi":
    render_gemini_workspace()
else:
    render_settings_workspace()
