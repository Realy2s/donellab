MATH LAB — GÜNCEL SÜRÜM

BU PAKETTEKİ DOSYALAR
- app.py: Streamlit ana arayüzü (Streamlit Cloud Main file path = app.py)
- donellab.py: Aynı arayüzün alternatif ana dosya adı
- cozum.py: Tek değişkenli / iki değişkenli matematik motoru, dönel cisim ve STL
- gemini_servisi.py: Google Gemini Interactions API bağlantısı ve soru alanlarını JSON olarak çıkarma
- requirements.txt: Python paketleri
- packages.txt: Görsel OCR için Tesseract sistem paketi
- test_mathlab.py: Otomatik hesaplama ve STL testleri

ANA MENÜ
1. Dönel Cisim ve STL
   Önceki ayrıntılı dönel cisim ekranı; f(x), a-b aralıkları, metin/görsel girişi,
   hacim hesabı, disk yaklaşımı, 3B model, 2B profil, sembolik ayrıntı,
   Braille/dokunsal grafik ve STL ZIP çıktısı.

2. Matematik Hesaplama
   İki ayrı mod bulunur:
   - Tek Fonksiyon f(x): türev, belirsiz integral, belirli integral,
     işaretli integral, mutlak alan ve 2B grafik.
   - Çift Değişkenli Fonksiyon f(x,y): kısmi türevler, çift integral,
     pozitif/negatif hacim, yaklaşık yüzey alanı, 3B yüzey, kontur ve kapalı STL.

3. Gemini API
   - API bağlantı testi
   - Metin veya görselden matematik sorusu alanlarını çıkarma
   - Fonksiyon türünü (tek, çift, dönel) tanıma
   - Çıkarılan fonksiyon ve sınırları ilgili hesaplama ekranına aktarma

GITHUB'A YÜKLEME
1. Mevcut GitHub dosyalarının bir yedeğini alın.
2. Bu ZIP içindeki app.py, cozum.py, requirements.txt ve packages.txt dosyalarını
   GitHub'daki aynı isimli dosyalarla değiştirin.
3. gemini_servisi.py dosyasını GitHub kök dizinine yeni dosya olarak ekleyin.
4. test_mathlab.py ve README_MATHLAB_KURULUM.txt isteğe bağlıdır; uygulamanın
   açılması için gerekli değiller.
5. Streamlit Cloud ayarında Main file path = app.py olmalı. Ana dosyanız
   donellab.py ise app.py yerine donellab.py seçin.
6. .streamlit/config.toml, .gitignore, gemini_servisi.py dışındaki proje
   modülleriniz ve diğer dosyalarınızı silmeyin.

GEMINI API ANAHTARI
Streamlit Cloud → uygulama menüsü → Settings → Secrets alanına şunu ekleyin:

GEMINI_API_KEY = "Google AI Studio API anahtarınız"

Anahtarı GitHub'a veya Python koduna yazmayın. Uygulama bu Secret değerini
otomatik bulur. Sol menüdeki parola kutusu yalnızca o anki oturum için
geçici anahtar girişi sağlar. Google AI Studio'dan üretilmiş bir API anahtarı
ve hesabınız için kullanılabilir Gemini API kotası gerekir.

GEMINI MODELİ
Varsayılan model: gemini-3.8-flash. Gemini API ekranında model alanından
başka bir erişilebilir model adı girilebilir.

KURULUM TESTİ
Yerel bilgisayarda proje klasöründe:
  pip install -r requirements.txt
  python -m unittest test_mathlab.py
  streamlit run app.py

OCR NOTU
Gemini görsel okuma API üzerinden çalışır. Dönel Cisim ekranındaki yerel OCR
özelliğinin de çalışması için Tesseract sistem paketinin kurulmuş olması gerekir.

MATEMATİKSEL UYARI
Gemini fonksiyon ve sınırları çıkarır; matematiksel sonucu kendisi kesinleştirmez.
Hesapları Math Lab'in SymPy/NumPy tabanlı motoru yapar. Kullanıcının, özellikle
fotoğraftan çıkarılan fonksiyon ve sınırları hesaplamadan önce kontrol etmesi gerekir.
Yüzey alanı ve bazı çift integral sonuçları sayısal yaklaşıktır.
