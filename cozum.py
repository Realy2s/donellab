# -*- coding: utf-8 -*-
"""
cozum.py  -  "Beyin" dosyası (ekranla ilgisi yok, sadece hesap ve model üretimi)

İçindekiler:
  1. f(x), a, b yazısını sayıya/ifadeye çevirmek
  2. Sembolik + sayısal hacim ve alan
  3. Dönel cismi üçgenlerden oluşturmak (mesh)
  4. İnce diskler
  5. Braille + dokunsal eksen plakası, dokunsal 2B grafik plakası
  6. STL dosyası yazmak
"""
import ast
import math
import re
import struct
import numpy as np
import sympy as sp
from sympy.parsing.sympy_parser import (
    parse_expr, standard_transformations,
    implicit_multiplication_application, convert_xor)

x = sp.Symbol("x")

# Kullanıcının "2x", "x^2", "sin x" gibi yazmasına izin veren kurallar
DONUSUM = standard_transformations + (implicit_multiplication_application, convert_xor)
IZINLI = {"pi": sp.pi, "e": sp.E, "x": x, "sqrt": sp.sqrt, "sin": sp.sin, "cos": sp.cos,
          "tan": sp.tan, "exp": sp.exp, "ln": sp.log, "log": sp.log, "abs": sp.Abs}


def ifade_oku(metin):
    """'x^2+1' gibi yazıyı sympy ifadesine çevirir."""
    metin = metin.replace("π", "pi").replace("²", "^2").replace("³", "^3")
    return parse_expr(metin, local_dict=IZINLI, transformations=DONUSUM)


def sayi_oku(metin):
    """'3', 'pi', '2*pi' gibi sınır yazısını sympy sayısına çevirir."""
    return sp.sympify(ifade_oku(str(metin)))


# --------------------------------------------------------------------------
# 2B. İKİ DEĞİŞKENLİ FONKSİYONLAR: z = f(x, y)
# --------------------------------------------------------------------------
x2, y2 = sp.symbols("x y")

_2B_FONKSIYONLAR = {
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh,
    "sqrt": sp.sqrt, "exp": sp.exp, "ln": sp.log,
    "log": sp.log, "abs": sp.Abs,
}
_2B_SABITLER = {"pi": sp.pi, "e": sp.E}


def _ast_2b_cevir(node):
    """Yalnızca izin verilen matematik AST düğümlerini SymPy'ye çevirir.

    parse_expr/eval kullanmadan, kullanıcı girdisinden güvenli bir ifade ağacı
    kurar. Python kodu, attribute erişimi, indeksleme ve bilinmeyen isimler reddedilir.
    """
    if isinstance(node, ast.Expression):
        return _ast_2b_cevir(node.body)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ValueError("Yalnızca sayısal sabitler kullanılabilir.")
        return sp.sympify(node.value)
    if isinstance(node, ast.Name):
        if node.id == "x":
            return x2
        if node.id == "y":
            return y2
        if node.id in _2B_SABITLER:
            return _2B_SABITLER[node.id]
        if node.id in _2B_FONKSIYONLAR:
            return _2B_FONKSIYONLAR[node.id]
        raise ValueError(f"İzin verilmeyen isim: {node.id}")
    if isinstance(node, ast.BinOp):
        sol = _ast_2b_cevir(node.left)
        sag = _ast_2b_cevir(node.right)
        islemler = {
            ast.Add: lambda a, b: a + b,
            ast.Sub: lambda a, b: a - b,
            ast.Mult: lambda a, b: a * b,
            ast.Div: lambda a, b: a / b,
            ast.Pow: lambda a, b: a ** b,
        }
        for tur, islem in islemler.items():
            if isinstance(node.op, tur):
                return islem(sol, sag)
        raise ValueError("Bu işlem desteklenmiyor. +, -, *, / ve ^ kullanın.")
    if isinstance(node, ast.UnaryOp):
        deger = _ast_2b_cevir(node.operand)
        if isinstance(node.op, ast.UAdd):
            return deger
        if isinstance(node.op, ast.USub):
            return -deger
        raise ValueError("Bu tekli işlem desteklenmiyor.")
    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in _2B_FONKSIYONLAR:
            raise ValueError("Yalnızca izin verilen matematik fonksiyonları çağrılabilir.")
        if node.keywords:
            raise ValueError("Fonksiyonlarda isimli parametre kullanılamaz.")
        if not 1 <= len(node.args) <= 2:
            raise ValueError("Fonksiyonun parametre sayısı geçersiz.")
        fonk = _2B_FONKSIYONLAR[node.func.id]
        return fonk(*[_ast_2b_cevir(arg) for arg in node.args])
    raise ValueError("İfade desteklenmeyen bir sözdizimi içeriyor.")


def ifade_oku_2b(metin):
    """f(x,y) ifadesini güvenli, izin listeli AST üzerinden SymPy'ye çevirir.

    Kabul edilen örnekler: x^2+y^2, sin(x)+cos(y), 2*x+3*y.
    Girişte f(x,y)= öneki varsa otomatik kaldırılır.
    """
    if not isinstance(metin, str) or not metin.strip():
        raise ValueError("Lütfen f(x,y) fonksiyonunu girin.")
    ifade = metin.strip().replace("π", "pi").replace("²", "^2").replace("³", "^3")
    ifade = ifade.replace("^", "**").replace("−", "-").replace("×", "*").replace("·", "*")
    ifade = ifade.replace("÷", "/")
    ifade = re.sub(r"^\s*f\s*\(\s*x\s*,\s*y\s*\)\s*=", "", ifade, flags=re.I)
    if len(ifade) > 400:
        raise ValueError("Fonksiyon ifadesi çok uzun. Daha kısa bir ifade girin.")
    # Temel örtük çarpma desteği: 2x, 3xy, xy, x(...), 2(...), (...)(...)
    ifade = re.sub(r"(?<=[0-9])(?=[xy])", "*", ifade)
    ifade = re.sub(r"(?<=[xy])(?=[xy])", "*", ifade)
    ifade = re.sub(r"(?<=[xy0-9])(?=\()", "*", ifade)
    ifade = re.sub(r"(?<=\))(?=[0-9xy(])", "*", ifade)
    try:
        agac = ast.parse(ifade, mode="eval")
        sonuc = _ast_2b_cevir(agac)
    except (SyntaxError, TypeError, ValueError) as hata:
        if isinstance(hata, ValueError):
            raise
        raise ValueError("Fonksiyon okunamadı. Örnek: x^2+y^2 veya sin(x)+cos(y).") from hata
    if not isinstance(sonuc, sp.Expr):
        raise ValueError("Girilen ifade bir matematik fonksiyonu olmalı.")
    if sonuc.free_symbols - {x2, y2}:
        raise ValueError("Fonksiyonda yalnızca x ve y değişkenleri kullanılabilir.")
    return sonuc


def hesapla_2b(f_metin, x_min, x_max, y_min, y_max, n_nokta=61):
    """İki değişkenli yüzeyin gridini, türevlerini ve sayısal analizini üretir."""
    if not (x_max > x_min and y_max > y_min):
        raise ValueError("x ve y için bitiş değeri başlangıç değerinden büyük olmalı.")
    n_nokta = int(max(25, min(150, n_nokta)))
    # Bileşik Simpson 1/3 kuralı için alt aralık sayısı çift olmalı.
    if (n_nokta - 1) % 2:
        n_nokta = n_nokta + 1 if n_nokta < 150 else n_nokta - 1
    f = ifade_oku_2b(f_metin)
    fx = sp.diff(f, x2)
    fy = sp.diff(f, y2)

    fn = sp.lambdify((x2, y2), f, modules=["numpy"])
    fxn = sp.lambdify((x2, y2), fx, modules=["numpy"])
    fyn = sp.lambdify((x2, y2), fy, modules=["numpy"])

    xv = np.linspace(float(x_min), float(x_max), n_nokta)
    yv = np.linspace(float(y_min), float(y_max), n_nokta)
    X, Y = np.meshgrid(xv, yv)

    def degerlendir(fonksiyon, ad):
        try:
            deger = np.asarray(fonksiyon(X, Y), dtype=float)
            deger = np.broadcast_to(deger, X.shape).copy()
        except Exception as hata:
            raise ValueError(f"{ad} bu aralıkta sayısal olarak hesaplanamadı: {hata}") from hata
        if not np.all(np.isfinite(deger)):
            raise ValueError(
                f"{ad} seçilen x-y aralığının tamamında tanımlı değil. "
                "Aralığı daraltın veya fonksiyonu kontrol edin."
            )
        return deger

    Z = degerlendir(fn, "f(x,y)")
    FX = degerlendir(fxn, "Kısmi türev f_x")
    FY = degerlendir(fyn, "Kısmi türev f_y")
    alan_ogesi = np.sqrt(1.0 + FX**2 + FY**2)

    # Eşit aralıklı grid üzerinde bileşik Simpson 1/3 kuralı.
    def simpson_1d(deger, koordinat, axis):
        adet = deger.shape[axis]
        if adet < 3 or adet % 2 == 0:
            raise ValueError("Simpson hesabı için tek sayıda grid noktası gerekir.")
        h = float(koordinat[1] - koordinat[0])
        agirlik = np.ones(adet, dtype=float)
        agirlik[1:-1:2] = 4.0
        agirlik[2:-1:2] = 2.0
        sekil = [1] * deger.ndim
        sekil[axis] = adet
        return (h / 3.0) * np.sum(deger * agirlik.reshape(sekil), axis=axis)

    integral_y = simpson_1d(Z, yv, axis=0)
    integral_isaretli = float(simpson_1d(integral_y, xv, axis=0))
    alan_y = simpson_1d(alan_ogesi, yv, axis=0)
    yuzey_alani = float(simpson_1d(alan_y, xv, axis=0))
    # İşaretli integral ile geometrik pozitif/negatif hacimleri birbirinden ayır.
    pozitif_y = simpson_1d(np.maximum(Z, 0.0), yv, axis=0)
    negatif_y = simpson_1d(np.maximum(-Z, 0.0), yv, axis=0)
    hacim_pozitif = float(simpson_1d(pozitif_y, xv, axis=0))
    hacim_negatif = float(simpson_1d(negatif_y, xv, axis=0))

    return {
        "f": f, "f_metin": f_metin, "fx": fx, "fy": fy,
        "xv": xv, "yv": yv, "X": X, "Y": Y, "Z": Z,
        "min_z": float(np.min(Z)), "max_z": float(np.max(Z)),
        "integral_isaretli": integral_isaretli,
        "hacim_pozitif": hacim_pozitif, "hacim_negatif": hacim_negatif,
        "yuzey_alani": yuzey_alani,
        "n_nokta": n_nokta,
    }


def yuzey_stl_ucgenleri_2b(s, birim_mm=5.0):
    """z=f(x,y) yüzeyini, alt düzlemi kapalı basılabilir STL üçgenlerine çevirir.

    Katı; üstte fonksiyon yüzeyi, altta tüm yüzeyin minimumundan biraz aşağıda
    bir taban ve dört çevre duvarından oluşur.
    """
    X, Y, Z = s["X"], s["Y"], s["Z"]
    olcek = float(birim_mm)
    if not math.isfinite(olcek) or olcek <= 0:
        raise ValueError("STL ölçeği sıfırdan büyük olmalı.")
    taban = float(np.min(Z) - max(0.5, 0.05 * (np.max(Z) - np.min(Z))))
    ny, nx = Z.shape
    liste = []

    def ust(i, j):
        return np.array([X[i, j] * olcek, Y[i, j] * olcek, Z[i, j] * olcek], dtype=float)

    def alt(i, j):
        return np.array([X[i, j] * olcek, Y[i, j] * olcek, taban * olcek], dtype=float)

    # Üst ve alt ızgara yüzeyleri.
    for i in range(ny - 1):
        for j in range(nx - 1):
            p00, p01 = ust(i, j), ust(i, j + 1)
            p10, p11 = ust(i + 1, j), ust(i + 1, j + 1)
            _ekle(liste, p00, p01, p11)
            _ekle(liste, p00, p11, p10)

            b00, b01 = alt(i, j), alt(i, j + 1)
            b10, b11 = alt(i + 1, j), alt(i + 1, j + 1)
            _ekle(liste, b00, b11, b01)
            _ekle(liste, b00, b10, b11)

    # Dört kenarın yan duvarları.
    for j in range(nx - 1):
        _ekle(liste, alt(0, j), ust(0, j + 1), ust(0, j))
        _ekle(liste, alt(0, j), alt(0, j + 1), ust(0, j + 1))
        _ekle(liste, alt(ny - 1, j), ust(ny - 1, j), ust(ny - 1, j + 1))
        _ekle(liste, alt(ny - 1, j), ust(ny - 1, j + 1), alt(ny - 1, j + 1))
    for i in range(ny - 1):
        _ekle(liste, alt(i, 0), ust(i, 0), ust(i + 1, 0))
        _ekle(liste, alt(i, 0), ust(i + 1, 0), alt(i + 1, 0))
        _ekle(liste, alt(i, nx - 1), ust(i + 1, nx - 1), ust(i, nx - 1))
        _ekle(liste, alt(i, nx - 1), alt(i + 1, nx - 1), ust(i + 1, nx - 1))
    return liste


# --------------------------------------------------------------------------
# 2. HESAP
# --------------------------------------------------------------------------
def hesapla(f_metin, a_metin, b_metin, n_disk=6):
    """Bütün sayısal ve sembolik sonuçları bir sözlükte toplar."""
    f = ifade_oku(f_metin)
    a = sayi_oku(a_metin)
    b = sayi_oku(b_metin)
    af, bf = float(a), float(b)
    if not bf > af:
        raise ValueError("b, a'dan büyük olmalı.")

    fn = sp.lambdify(x, f, "numpy")           # sympy ifadesini hızlı sayısal fonksiyona çevir

    def F(xs):                                  # dizi de, tek sayı da kabul eden güvenli sürüm
        v = np.asarray(fn(np.asarray(xs, dtype=float)), dtype=float)
        return np.broadcast_to(v, np.shape(xs)).copy()

    # Profil: eğriyi 101 noktada örnekle. Yarıçap = |f(x)| (yarıçap negatif olamaz)
    xs = np.linspace(af, bf, 101)
    ys = F(xs)
    if not np.all(np.isfinite(ys)):
        raise ValueError("f(x) bu aralıkta tanımsız (sonsuz ya da karmaşık değer).")
    r = np.abs(ys)
    if r.max() <= 0:
        raise ValueError("f(x) her yerde 0.")

    # Sembolik hacim:  V = pi * integral(f^2)
    hacim_sem = alan_sem = None
    try:
        hacim_sem = sp.simplify(sp.integrate(sp.pi * f**2, (x, a, b)))
        if hacim_sem.has(sp.Integral) or hacim_sem.has(sp.zoo) or hacim_sem.has(sp.nan):
            hacim_sem = None
    except Exception:
        hacim_sem = None
    try:
        alan_sem = sp.simplify(sp.integrate(f, (x, a, b)))
        if alan_sem.has(sp.Integral) or alan_sem.has(sp.zoo) or alan_sem.has(sp.nan):
            alan_sem = None
    except Exception:
        alan_sem = None
    try:
        ters_turev = sp.integrate(sp.pi * f**2, x)
    except Exception:
        ters_turev = None

    # Sayısal hacim: Simpson kuralı (sembolik bulunamazsa yedek + doğrulama)
    K = 2000
    xk = np.linspace(af, bf, K + 1)
    w = np.ones(K + 1); w[1:-1:2] = 4; w[2:-1:2] = 2
    h = (bf - af) / K
    hacim_say = float(np.sum(w * np.pi * F(xk) ** 2) * h / 3)
    alan_say = float(np.sum(w * F(xk)) * h / 3)

    # İnce diskler (orta nokta kuralı): disk k'nın yarıçapı = |f(orta nokta)|
    dh = (bf - af) / n_disk
    orta = af + (np.arange(n_disk) + 0.5) * dh
    disk_r = np.abs(F(orta))
    disk_toplam = float(np.sum(np.pi * disk_r**2 * dh))

    return dict(f=f, f_metin=f_metin, a=af, b=bf, a_sem=a, b_sem=b, xs=xs, r=r,
                rmax=float(r.max()), hacim_sem=hacim_sem, hacim_say=hacim_say,
                alan_sem=alan_sem, alan_say=alan_say, ters_turev=ters_turev,
                n=n_disk, dh=dh, disk_r=disk_r, disk_toplam=disk_toplam)


def olcek_bul(s, birim_mm, sigdir_mm, max_mm=250.0):
    """1 birim kaç mm olacak? birim_mm>0 ise onu kullan, değilse sigdir_mm'ye sığdır.
    250 mm'yi aşarsa otomatik küçült. (olcek, kucultuldu_mu) döner."""
    uzun = max(s["b"] - s["a"], 2 * s["rmax"])
    o = birim_mm if birim_mm and birim_mm > 0 else sigdir_mm / uzun
    kucult = uzun * o > max_mm
    if kucult:
        o = max_mm / uzun
    return o, kucult


# --------------------------------------------------------------------------
# 3. MESH (üçgen) ÜRETİMİ
# --------------------------------------------------------------------------
def _ekle(liste, p, q, r):
    """Üçgeni listeye ekler; alanı sıfır olan (çökmüş) üçgenleri atar."""
    p, q, r = np.array(p), np.array(q), np.array(r)
    if np.linalg.norm(np.cross(q - p, r - p)) > 1e-7:
        liste.append((p, q, r))


def dondur(profil, parca=64, liste=None):
    """profil = [(x0,r0),(x1,r1),...]. Bu eğriyi x ekseni etrafında döndürüp
    kapalı (uçları kapaklı) bir katı cisim yapar."""
    if liste is None:
        liste = []
    P = np.asarray(profil, dtype=float)
    t = 2 * np.pi * np.arange(parca + 1) / parca

    def V(i, j):
        return (P[i, 0], P[i, 1] * np.cos(t[j]), P[i, 1] * np.sin(t[j]))

    son = len(P) - 1
    for i in range(son):
        for j in range(parca):
            a_, b_, c_, d_ = V(i, j), V(i + 1, j), V(i + 1, j + 1), V(i, j + 1)
            _ekle(liste, a_, c_, b_)      # sıra, yüzeyin DIŞA bakmasını sağlar
            _ekle(liste, a_, d_, c_)
    c0, c1 = (P[0, 0], 0, 0), (P[son, 0], 0, 0)
    for j in range(parca):                # iki ucu kapat
        _ekle(liste, c0, V(0, j + 1), V(0, j))
        _ekle(liste, c1, V(son, j), V(son, j + 1))
    return liste


def govde_ucgenleri(s, olcek):
    profil = [(xx * olcek, rr * olcek) for xx, rr in zip(s["xs"], s["r"])]
    return dondur(profil, 64)


def disk_ucgenleri(s, olcek, bosluk_mm=0.0):
    """Disk yaklaşımını TEK PARÇA, kapalı ve birleşik bir STL gövdesi yapar.

    Eski sürüm her diski ayrı bir kapalı silindir olarak üretiyor ve aralarında
    0.3 mm boşluk bırakıyordu. Bu nedenle dilimleyicide diskler ayrı katmanlar /
    parçalar gibi görünüyordu. Yeni sürüm silindir yan yüzeylerini tek mesh'te
    birleştirir; komşu disklerin yarıçapı değişiyorsa aradaki açıkta kalan
    halkasal omuz yüzeyini üretir. Böylece ara kapaklar ve fiziksel boşluklar
    oluşmaz; yalnızca modelin ilk ve son yüzleri kapatılır.

    bosluk_mm parametresi eski çağrılarla uyumluluk için tutulmuştur; artık
    bilerek kullanılmaz. Diskler arasında boşluk bırakılmaz.
    """
    del bosluk_mm  # Eski çağrılardan gelen parametreyi uyumluluk için yok say.

    n = int(s.get("n", len(s.get("disk_r", []))))
    if n < 1:
        raise ValueError("Birleşik disk modeli için en az bir disk gerekli.")

    olcek = float(olcek)
    if not math.isfinite(olcek) or olcek <= 0:
        raise ValueError("STL ölçeği sıfırdan büyük ve sonlu olmalı.")

    yaricaplar = np.asarray(s["disk_r"], dtype=float).reshape(-1)
    if len(yaricaplar) != n or not np.all(np.isfinite(yaricaplar)):
        raise ValueError("Disk yarıçap verileri geçersiz.")
    yaricaplar = np.maximum(np.abs(yaricaplar) * olcek, 0.0)

    x0 = float(s["a"]) * olcek
    dh = float(s["dh"]) * olcek
    if not math.isfinite(x0) or not math.isfinite(dh) or dh <= 0:
        raise ValueError("Disk ekseni aralığı geçersiz.")

    parca = 48
    acilar = 2.0 * math.pi * np.arange(parca + 1) / parca
    cos_t, sin_t = np.cos(acilar), np.sin(acilar)
    x_sinir = x0 + np.arange(n + 1, dtype=float) * dh
    liste = []

    def halka_noktasi(x_degeri, r, j):
        return (x_degeri, r * cos_t[j], r * sin_t[j])

    # 1) Her dilimin dış yan yüzeyi. Komşu dilimler aynı x düzleminde buluşur.
    for k, r in enumerate(yaricaplar):
        if r <= 1e-10:
            continue
        xa, xb = x_sinir[k], x_sinir[k + 1]
        for j in range(parca):
            a = halka_noktasi(xa, r, j)
            b = halka_noktasi(xb, r, j)
            c = halka_noktasi(xb, r, j + 1)
            d = halka_noktasi(xa, r, j + 1)
            _ekle(liste, a, c, b)
            _ekle(liste, a, d, c)

    # 2) Yalnızca modelin dış uçları kapatılır; ara disk kapakları üretilmez.
    ilk_r, son_r = yaricaplar[0], yaricaplar[-1]
    if ilk_r > 1e-10:
        merkez = (x_sinir[0], 0.0, 0.0)
        for j in range(parca):
            _ekle(
                liste,
                merkez,
                halka_noktasi(x_sinir[0], ilk_r, j + 1),
                halka_noktasi(x_sinir[0], ilk_r, j),
            )
    if son_r > 1e-10:
        merkez = (x_sinir[-1], 0.0, 0.0)
        for j in range(parca):
            _ekle(
                liste,
                merkez,
                halka_noktasi(x_sinir[-1], son_r, j),
                halka_noktasi(x_sinir[-1], son_r, j + 1),
            )

    # 3) Yarıçap değişen ara yüzlere halka biçimli omuzlar eklenir.
    #    Böylece büyük ve küçük komşu diskler tek, kapalı katı oluşturur.
    for k in range(1, n):
        sol_r = yaricaplar[k - 1]
        sag_r = yaricaplar[k]
        if abs(sol_r - sag_r) <= 1e-9:
            continue

        ic_r = min(sol_r, sag_r)
        dis_r = max(sol_r, sag_r)
        x_duzlemi = x_sinir[k]
        # Sağdaki dilim daha genişse omuz -x yönüne, soldaki genişse +x yönüne bakar.
        saga_dogru = sag_r < sol_r

        for j in range(parca):
            ic_a = halka_noktasi(x_duzlemi, ic_r, j)
            ic_b = halka_noktasi(x_duzlemi, ic_r, j + 1)
            dis_a = halka_noktasi(x_duzlemi, dis_r, j)
            dis_b = halka_noktasi(x_duzlemi, dis_r, j + 1)

            if saga_dogru:
                # Normal +x
                _ekle(liste, ic_a, dis_a, dis_b)
                _ekle(liste, ic_a, dis_b, ic_b)
            else:
                # Normal -x
                _ekle(liste, ic_a, dis_b, dis_a)
                _ekle(liste, ic_a, ic_b, dis_b)

    if not liste:
        raise ValueError("Disk yarıçapları sıfır olduğu için STL yüzeyi üretilemedi.")
    return liste


# --------------------------------------------------------------------------
# 5. BRAILLE + DOKUNSAL PLAKALAR
# --------------------------------------------------------------------------
# Nokta numaraları: 1,2,3 sol sütun (yukarıdan aşağı), 4,5,6 sağ sütun.
# Bit değerleri: nokta1=1, 2=2, 3=4, 4=8, 5=16, 6=32
_AJ = {"a": 1, "b": 3, "c": 9, "d": 25, "e": 17, "f": 11, "g": 27, "h": 19, "i": 10, "j": 26}
BRAILLE = dict(_AJ)
for _i, _h in enumerate("klmnopqrst"):
    BRAILLE[_h] = _AJ["abcdefghij"[_i]] | 4          # a-j'ye 3. nokta eklenir
BRAILLE.update({"u": 37, "v": 39, "x": 45, "y": 61, "z": 53, "w": 58})
SAYI_ISARETI, ONDALIK, EKSI = 60, 50, 36


def braille_hucreleri(metin):
    """'v 28.27' -> hücre listesi (her hücre 0-63 arası bir sayı)."""
    c, sayi_modu = [], False
    for ch in metin.lower():
        if ch.isdigit():
            if not sayi_modu:
                c.append(SAYI_ISARETI); sayi_modu = True
            c.append(BRAILLE["jabcdefghi"[int(ch)]])     # 1..9 -> a..i, 0 -> j
        elif ch == ".":
            c.append(ONDALIK)
        elif ch == "-":
            c.append(EKSI); sayi_modu = False
        elif ch == " ":
            c.append(0); sayi_modu = False
        else:
            c.append(BRAILLE.get(ch, 0)); sayi_modu = False
    return c


def braille_unicode(metin):
    """Ekranda göstermek için ⠁⠃⠉ biçimi."""
    return "".join(chr(0x2800 + m) for m in braille_hucreleri(metin))


def _kutu(l, x0, y0, z0, x1, y1, z1):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    for q in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)]:
        _ekle(l, v[q[0]], v[q[1]], v[q[2]])
        _ekle(l, v[q[0]], v[q[2]], v[q[3]])


def _silindir(l, cx, cy, z0, z1, r, n=10):
    p = lambda k, z: (cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n), z)
    for k in range(n):
        _ekle(l, (cx, cy, z0), p(k + 1, z0), p(k, z0))
        _ekle(l, (cx, cy, z1), p(k, z1), p(k + 1, z1))
        _ekle(l, p(k, z0), p(k + 1, z0), p(k + 1, z1))
        _ekle(l, p(k, z0), p(k + 1, z1), p(k, z1))


def guzel_adim(aralik):
    """Eksende en çok ~10-12 çentik olacak 'güzel' adım (1, 2, 5, 10, 20, 50 ...)."""
    for k in range(-3, 7):
        for m in (1, 2, 5):
            if aralik / (m * 10.0**k) <= 10:
                return m * 10.0**k
    return 1.0


def etiket_satirlari(s, olcek):
    v_mL = s["hacim_say"] * olcek**3 / 1000
    return ["a " + f"{s['a']:g}", "b " + f"{s['b']:g}",
            "v " + f"{s['hacim_say']:.2f}", "ml " + f"{v_mL:.1f}"]


def etiket_eksen_plakasi(s, olcek):
    """Taban plaka + kabartma x ekseni + çentikler + Braille satırları."""
    l, satirlar = [], etiket_satirlari(s, olcek)
    hucre = max(len(braille_hucreleri(t)) for t in satirlar)
    xa, xb = s["a"] * olcek - 6, s["b"] * olcek + 6
    x0, x1 = xa, max(xb, xa + hucre * 6.2 + 8)
    yT, yB = 8, -10 - (len(satirlar) - 1) * 11 - 9
    _kutu(l, x0, yB, 0, x1, yT, 2)                                      # taban
    _kutu(l, s["a"] * olcek, -.75, 2, s["b"] * olcek, .75, 3.5)         # eksen çizgisi
    adim = guzel_adim(s["b"] - s["a"])
    v = math.ceil(s["a"] / adim - 1e-9)
    while v * adim <= s["b"] + 1e-9:
        px = v * adim * olcek
        boy = 5 if v == 0 else 3                                         # sıfır çentiği daha uzun
        _kutu(l, px - .5, -boy, 2, px + .5, boy, 3.5)
        v += 1
    for px in (s["a"] * olcek, s["b"] * olcek):                          # uç çentikleri
        _kutu(l, px - .5, -4, 2, px + .5, 4, 3.5)
    for i, satir in enumerate(satirlar):                                 # Braille noktaları
        for c, m in enumerate(braille_hucreleri(satir)):
            for d in range(6):
                if m & (1 << d):
                    sutun, sira = (0, d) if d < 3 else (1, d - 3)
                    _silindir(l, x0 + 4 + c * 6.2 + sutun * 2.5, -10 - i * 11 - sira * 2.5, 2, 2.7, .8)
    return l


def grafik2d_plakasi(s, olcek):
    """Dokunsal 2B grafik: eğrinin altındaki alan kabartma, eksenler daha yüksek."""
    l = []
    x0, x1 = s["a"] * olcek - 8, s["b"] * olcek + 8
    yT = s["rmax"] * olcek + 8
    _kutu(l, x0, -9, 0, x1, yT, 2)
    xs, r = s["xs"] * olcek, s["r"] * olcek
    for i in range(len(xs) - 1):
        h = (r[i] + r[i + 1]) / 2
        if h > .05:
            _kutu(l, xs[i], 0, 2, xs[i + 1], h, 3.2)
    _kutu(l, xs[0] - 1, -.6, 2, xs[-1] + 1, .6, 4)                       # x ekseni
    _kutu(l, xs[0] - .6, 0, 2, xs[0] + .6, s["rmax"] * olcek + 2, 4)     # y ekseni
    adim = guzel_adim(s["b"] - s["a"])
    v = math.ceil(s["a"] / adim - 1e-9)
    while v * adim <= s["b"] + 1e-9:
        _kutu(l, v * adim * olcek - .5, -4, 2, v * adim * olcek + .5, 4, 3.6); v += 1
    ya = guzel_adim(s["rmax"]); k = 1
    while k * ya <= s["rmax"] + 1e-9:
        _kutu(l, xs[0] - 4, k * ya * olcek - .5, 2, xs[0] + 4, k * ya * olcek + .5, 3.6); k += 1
    return l


# --------------------------------------------------------------------------
# 6. STL YAZMA (ikili / binary STL)
# --------------------------------------------------------------------------
def stl_bayt(ucgenler):
    """Üçgen listesi -> binary STL baytları. Birim: mm."""
    out = bytearray(b"Donel cisim STL".ljust(80, b" "))
    out += struct.pack("<I", len(ucgenler))
    for p, q, r in ucgenler:
        n = np.cross(q - p, r - p)
        L = np.linalg.norm(n)
        n = n / L if L else n
        out += struct.pack("<12fH", *n, *p, *q, *r, 0)
    return bytes(out)


def zip_icerigi(s, olcek):
    """ZIP'e girecek dosyalar: {ad: bayt}."""
    tum_diskler = disk_ucgenleri(s, olcek)
    return {
        "donel_cisim.stl": stl_bayt(govde_ucgenleri(s, olcek)),
        "diskler.stl": stl_bayt(tum_diskler),
        "etiket_eksen.stl": stl_bayt(etiket_eksen_plakasi(s, olcek)),
        "grafik_2d.stl": stl_bayt(grafik2d_plakasi(s, olcek)),
    }

# --------------------------------------------------------------------------
# 1B. TEK DEĞİŞKENLİ FONKSİYON HESAPLAMA (güvenli AST ayrıştırma)
# --------------------------------------------------------------------------
x1 = sp.Symbol("x")
_1B_FONKSIYONLAR = {
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh,
    "sqrt": sp.sqrt, "exp": sp.exp, "ln": sp.log,
    "log": sp.log, "abs": sp.Abs,
}


def _ast_1b_cevir(node):
    if isinstance(node, ast.Expression):
        return _ast_1b_cevir(node.body)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ValueError("Yalnızca sayısal sabitler kullanılabilir.")
        return sp.sympify(node.value)
    if isinstance(node, ast.Name):
        if node.id == "x":
            return x1
        if node.id == "pi":
            return sp.pi
        if node.id == "e":
            return sp.E
        if node.id in _1B_FONKSIYONLAR:
            return _1B_FONKSIYONLAR[node.id]
        raise ValueError(f"İzin verilmeyen isim: {node.id}")
    if isinstance(node, ast.BinOp):
        a = _ast_1b_cevir(node.left)
        b = _ast_1b_cevir(node.right)
        ops = {
            ast.Add: lambda: a + b,
            ast.Sub: lambda: a - b,
            ast.Mult: lambda: a * b,
            ast.Div: lambda: a / b,
            ast.Pow: lambda: a ** b,
        }
        for typ, fn in ops.items():
            if isinstance(node.op, typ):
                return fn()
        raise ValueError("Yalnızca +, -, *, / ve üs işlemleri desteklenir.")
    if isinstance(node, ast.UnaryOp):
        val = _ast_1b_cevir(node.operand)
        if isinstance(node.op, ast.UAdd):
            return val
        if isinstance(node.op, ast.USub):
            return -val
        raise ValueError("Bu tekli işlem desteklenmiyor.")
    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in _1B_FONKSIYONLAR:
            raise ValueError("Yalnızca izin verilen matematik fonksiyonları kullanılabilir.")
        if node.keywords or len(node.args) != 1:
            raise ValueError("Fonksiyonlar tek bir matematiksel girdi almalıdır.")
        return _1B_FONKSIYONLAR[node.func.id](_ast_1b_cevir(node.args[0]))
    raise ValueError("İfade desteklenmeyen bir sözdizimi içeriyor.")


def ifade_oku_1b(metin):
    """Tek değişkenli matematik ifadesini eval kullanmadan SymPy'ye dönüştürür."""
    if not isinstance(metin, str) or not metin.strip():
        raise ValueError("Lütfen f(x) fonksiyonunu girin.")
    ifade = metin.strip().replace("π", "pi").replace("²", "^2").replace("³", "^3")
    ifade = ifade.replace("−", "-").replace("×", "*").replace("·", "*").replace("÷", "/")
    ifade = re.sub(r"^\s*f\s*\(\s*x\s*\)\s*=", "", ifade, flags=re.I)
    ifade = ifade.replace("^", "**")
    ifade = re.sub(r"(?<=[0-9])(?=x)", "*", ifade)
    ifade = re.sub(r"(?<=x)(?=x)", "*", ifade)
    ifade = re.sub(r"(?<=[x0-9])(?=\()", "*", ifade)
    ifade = re.sub(r"(?<=\))(?=[0-9x(])", "*", ifade)
    if len(ifade) > 400:
        raise ValueError("Fonksiyon ifadesi çok uzun.")
    try:
        sonuc = _ast_1b_cevir(ast.parse(ifade, mode="eval"))
    except (SyntaxError, TypeError) as hata:
        raise ValueError("Fonksiyon okunamadı. Örnek: x^2+3*x+1 veya sin(x).") from hata
    if not isinstance(sonuc, sp.Expr) or sonuc.free_symbols - {x1}:
        raise ValueError("Fonksiyonda yalnızca x değişkeni kullanılabilir.")
    return sonuc


def hesapla_1b(f_metin, a_metin, b_metin, n_nokta=1001):
    """f(x) için türev, ters türev, belirli integral, alan ve grafik verisi."""
    f = ifade_oku_1b(f_metin)
    try:
        a = float(sayi_oku(a_metin))
        b = float(sayi_oku(b_metin))
    except Exception as hata:
        raise ValueError("Alt ve üst sınırlar sayı veya pi içeren ifade olmalı.") from hata
    if not np.isfinite(a) or not np.isfinite(b) or not b > a:
        raise ValueError("Üst sınır, alt sınırdan büyük ve sonlu olmalı.")
    n_nokta = int(max(101, min(5001, n_nokta)))
    if n_nokta % 2 == 0:
        n_nokta += 1
    turev = sp.simplify(sp.diff(f, x1))
    ters_turev = sp.integrate(f, x1)
    belirli_sem = sp.simplify(sp.integrate(f, (x1, a, b)))
    fn = sp.lambdify(x1, f, modules=["numpy"])
    xs = np.linspace(a, b, n_nokta)
    try:
        ys = np.asarray(fn(xs), dtype=float)
        ys = np.broadcast_to(ys, xs.shape).copy()
    except Exception as hata:
        raise ValueError(f"Fonksiyon bu aralıkta sayısal hesaplanamadı: {hata}") from hata
    if not np.all(np.isfinite(ys)):
        raise ValueError("Fonksiyon seçilen aralığın tamamında tanımlı ve sonlu olmalı.")
    h = (b - a) / (n_nokta - 1)
    agirlik = np.ones(n_nokta, dtype=float)
    agirlik[1:-1:2] = 4.0
    agirlik[2:-1:2] = 2.0
    integral_say = float(h * np.sum(agirlik * ys) / 3.0)
    alan_say = float(h * np.sum(agirlik * np.abs(ys)) / 3.0)
    try:
        belirli_float = float(sp.N(belirli_sem))
        if not np.isfinite(belirli_float):
            belirli_float = integral_say
    except Exception:
        belirli_float = integral_say
    if belirli_sem.has(sp.Integral) or belirli_sem.has(sp.nan) or belirli_sem.has(sp.zoo):
        belirli_sem = None
    if ters_turev.has(sp.Integral) or ters_turev.has(sp.nan) or ters_turev.has(sp.zoo):
        ters_turev = None
    return {
        "f": f, "f_metin": f_metin, "turev": turev,
        "ters_turev": ters_turev, "belirli_sem": belirli_sem,
        "belirli_say": belirli_float, "alan_say": alan_say,
        "xs": xs, "ys": ys, "a": a, "b": b,
        "min_y": float(np.min(ys)), "max_y": float(np.max(ys)),
        "n_nokta": n_nokta,
    }
