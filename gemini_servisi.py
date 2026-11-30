# -*- coding: utf-8 -*-
"""Gemini Interactions API bağlantısı ve matematik sorusu alan çıkarımı."""
from __future__ import annotations

import base64
import json
from typing import Any

DEFAULT_MODEL = "gemini-3.8-flash"

QUESTION_SCHEMA = {
    "type": "object",
    "properties": {
        "mode": {
            "type": "string",
            "enum": ["single", "double", "rotational", "unknown"],
            "description": "single=f(x), double=f(x,y), rotational=dönel cisim sorusu, unknown=belirsiz",
        },
        "function": {"type": "string", "description": "Yalnızca matematiksel fonksiyon ifadesi; örneğin x^2+1 veya x^2+y^2. Bulunamıyorsa boş."},
        "a": {"type": "string", "description": "Tek değişkenli veya dönel cisim için alt x sınırı. Belirsizse boş."},
        "b": {"type": "string", "description": "Tek değişkenli veya dönel cisim için üst x sınırı. Belirsizse boş."},
        "x_min": {"type": "string", "description": "Çift değişkenli x alt sınırı. Belirsizse boş."},
        "x_max": {"type": "string", "description": "Çift değişkenli x üst sınırı. Belirsizse boş."},
        "y_min": {"type": "string", "description": "Çift değişkenli y alt sınırı. Belirsizse boş."},
        "y_max": {"type": "string", "description": "Çift değişkenli y üst sınırı. Belirsizse boş."},
        "task": {
            "type": "string",
            "enum": ["analysis", "derivative", "integral", "limit", "volume", "unknown"],
        },
        "notes": {"type": "string", "description": "Belirsizlikleri ve kullanıcı tarafından kontrol edilmesi gereken noktaları Türkçe açıkla."},
    },
    "required": ["mode", "function", "a", "b", "x_min", "x_max", "y_min", "y_max", "task", "notes"],
}


def _client(api_key: str):
    try:
        from google import genai
    except ImportError as exc:
        raise RuntimeError("google-genai paketi kurulu değil. requirements.txt dosyasını güncelleyin.") from exc
    return genai.Client(api_key=api_key)


def test_connection(api_key: str, model: str = DEFAULT_MODEL) -> str:
    """API anahtarını ve seçilen modeli küçük bir istekle kontrol eder."""
    if not api_key or not api_key.strip():
        raise ValueError("Gemini API anahtarı girilmemiş.")
    client = _client(api_key.strip())
    try:
        interaction = client.interactions.create(
            model=(model or DEFAULT_MODEL).strip(),
            input="Math Lab bağlantı testi. Yalnızca TAMAM yaz.",
            store=False,
        )
        return (getattr(interaction, "output_text", None) or "Bağlantı yanıtı alındı.").strip()
    finally:
        close = getattr(client, "close", None)
        if callable(close):
            close()


def analyze_question(
    api_key: str,
    question_text: str = "",
    image_bytes: bytes | None = None,
    image_mime_type: str | None = None,
    model: str = DEFAULT_MODEL,
) -> dict[str, Any]:
    """Yazılı veya görsel matematik sorusundan uygulama alanlarını JSON olarak çıkarır.

    Gemini yalnızca yapılandırılmış girdiyi ayıklar. Sayısal/sembolik sonuçları
    doğrulama ve hesaplama Math Lab'in SymPy tabanlı motorunda yapılır.
    """
    if not api_key or not api_key.strip():
        raise ValueError("Gemini API anahtarı girilmemiş.")
    if len(question_text or "") > 12000:
        raise ValueError("Soru metni çok uzun (en fazla 12000 karakter).")
    if image_bytes and (len(image_bytes) > 10 * 1024 * 1024 or image_mime_type not in {"image/png", "image/jpeg", "image/webp"}):
        raise ValueError("Görsel PNG, JPEG veya WEBP biçiminde ve en fazla 10 MB olmalı.")
    if not (question_text or "").strip() and not image_bytes:
        raise ValueError("Bir soru metni yazın veya soru görseli yükleyin.")

    prompt = (
        "Sen Math Lab matematik sorusu veri çıkarım yardımcısısın. Verilen soru metnini ve/veya görseli incele. "
        "Soruyu çözme; yalnızca görünen matematiksel verileri JSON alanlarına ayır. "
        "mode değerini tek değişkenli f(x) için single, iki değişkenli f(x,y) için double, "
        "x ekseni çevresinde döndürme/dönel cisim için rotational seç. Emin değilsen unknown seç. "
        "Fonksiyon ifadesini Python/SymPy uyumlu biçimde yaz; üs için ^, çarpma için * kullan. "
        "Sınırlar görüntüde/metinde yoksa tahmin etme, boş bırak. Ondalık sayıları nokta ile yaz. "
        "Dönel cisim sorusunda function, a, b alanlarını doldur. Çift değişkenli soruda x_min, x_max, y_min, y_max alanlarını doldur. "
        "task alanını istenen işlemden seç. Açıklama ve belirsizlikleri Türkçe notes alanına yaz."
    )
    content: list[dict[str, Any]] = [{"type": "text", "text": prompt + "\n\nSoru metni:\n" + (question_text or "(Yalnızca görsel verildi.)")}]
    if image_bytes:
        content.append({
            "type": "image",
            "mime_type": image_mime_type or "image/jpeg",
            "data": base64.b64encode(image_bytes).decode("ascii"),
        })

    client = _client(api_key.strip())
    try:
        interaction = client.interactions.create(
            model=(model or DEFAULT_MODEL).strip(),
            input=content,
            store=False,
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": QUESTION_SCHEMA,
            },
        )
        raw = getattr(interaction, "output_text", None)
        if not raw:
            raise RuntimeError("Gemini boş yanıt döndürdü. Soruyu farklı biçimde yazıp tekrar deneyin.")
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("Gemini yanıtı beklenen JSON nesnesi biçiminde değil.")
        return validate_question(data)
    finally:
        close = getattr(client, "close", None)
        if callable(close):
            close()


def validate_question(data: dict[str, Any]) -> dict[str, str]:
    """Model cevabını güvenli ve öngörülebilir arayüz girdilerine dönüştürür."""
    if not isinstance(data, dict):
        raise ValueError("Gemini yanıtı nesne olmalı.")
    result = {}
    for field in QUESTION_SCHEMA["required"]:
        value = data.get(field)
        if not isinstance(value, str):
            raise ValueError("Gemini yanıtında zorunlu alan eksik veya geçersiz.")
        limit = 4000 if field == "notes" else 400
        if len(value) > limit:
            raise ValueError("Gemini yanıt alanı çok uzun.")
        choices = QUESTION_SCHEMA["properties"][field].get("enum")
        if choices and value not in choices:
            raise ValueError("Gemini yanıt türü geçersiz.")
        result[field] = value.strip()
    return result
