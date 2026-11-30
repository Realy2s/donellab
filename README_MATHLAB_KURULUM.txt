MATH LAB — AYARLAR VE HATA DÜZELTMELERİ

KURULUM
1. GitHub deponuzun yedeğini alın.
2. ZIP'i açın. İçindeki dosyaları deponun kök dizinindeki aynı dosyalarla değiştirin.
3. .streamlit/config.toml dosyası .streamlit klasöründe olmalıdır. GitHub kökündeki
   config.toml yerine bu yolu kullanın. Mevcut .streamlit/secrets.toml dosyanıza dokunmayın.
4. Streamlit Cloud'da Main file path = app.py. donellab.py de alternatif giriş noktasıdır.
5. requirements.txt değiştiğinden bağımlılıkların yeniden kurulmasını sağlayın.
6. Streamlit Cloud üzerinden uygulamayı yeniden başlatın.

YENİ AYARLAR
- Sağ üstteki dişli simgeli Ayarlar paneli tüm bölümlerde bulunur.
- Gemini kişisel API anahtarınızı parola alanına girip Anahtarı oturuma kaydet'e basın.
  Bağlantıyı test et ile anahtar ve model erişimini kontrol edin.
- Oturum bağlantısını kes, bu oturumdaki anahtarı siler ve sunucu anahtarına otomatik
  geri dönülmesini engeller. Sunucu anahtarını kullan düğmesiyle geri dönebilirsiniz.
- API anahtarları ZIP'te bulunmaz. Cloud Secrets veya GEMINI_API_KEY ortam değişkeni
  mevcutsa başlangıçta kullanılabilir. Herkese açık uygulamalarda ortak sunucu anahtarı
  kullanıcıların API kotanızı harcamasına izin verebilir. Gerekirse sunucu anahtarını
  kaldırın veya erişim kontrolü ve kota sınırlaması ekleyin.
- Tema: sağ üstteki yerleşik Streamlit ⋮ menüsünden System, Light, Dark seçilir.
  Açık/koyu Math Lab paletleri .streamlit/config.toml içinde tanımlıdır. Ayarlar paneli
  bu seçime yönlendirir. Streamlit Python API'si kullanıcı temasını programatik değiştirmek
  için belgelenmiş bir setter sunmadığından kırılgan DOM/JavaScript hilesi kullanılmadı.
- Gemini model varsayılanı mevcut gemini-3.8-flash olarak korunmuştur.

KORUNAN ÖZELLİKLER
Dönel cisim, disk yaklaşımı, 3B model ve profil, STL ZIP/Braille çıktıları; tek ve çift
fonksiyon hesapları, 3B yüzey ve kontur, Gemini yazılı/görsel soru analizi ve veri aktarımı.
Dönel cisim sayfası yalnızca metin kabul eder; fotoğraf analizi Gemini sayfasındadır.
Eski OCR bağımlılıkları ihtiyat amacıyla değiştirilmeden bırakılmıştır.

DÜZELTMELER
- Bozuk başlık HTML'i, dekor katmanları, dar ekran sütunları ve metrik taşması için CSS.
- Bölüm geçişlerinde girdileri koruma; başarısız hesap/analiz sonrası eski sonucu temizleme.
- Gemini aktarımında eksik sınırlar eski sonuçlarla karıştırılmaz.
- Tek/çift/dönel matematik girişlerinde izin listeli AST ayrıştırma, sonlu sınır kontrolü,
  tespit edilebilen tekillikler ve sayısal üs sınırlaması.
- pi gibi tam sınırlar sembolik tek değişkenli integralde korunur; 151 nokta grid uyumu.
- Gemini yapılandırılmış yanıt alanı ve görsel boyutu doğrulaması, güvenli hata mesajları.
- Dönel cisim önbelleği yalnızca mevcut oturumda; alternatif giriş dosyası tek kaynağı kullanır.

YEREL TEST
  python -m pip install -r requirements.txt
  python -m unittest -v test_mathlab.py
  streamlit run app.py

DOĞRULAMA DURUMU
18/18 matematik ve servis doğrulama testi başarılı. Python derleme ve TOML okuma başarılı.
Bu ortamda Streamlit ve google-genai kurulu değildi, paket indirme DNS nedeniyle başarısız.
Canlı tarayıcı görünümü, gerçek Gemini isteği, mobil CSS ve Cloud dağıtımı doğrulanmadı.
GitHub deponuz veya canlı Streamlit siteniz doğrudan değiştirilmedi.

DAĞITIM SONRASI KONTROL
- Telefon (360/390 px), tablet ve masaüstü: Ayarlar paneli, menü, grafik ve indirmeler.
- Yerleşik menüden üç tema; sayfa ve grafiklerin kontrastı.
- Secrets olmadan açılış, geçerli kişisel anahtar, hatalı anahtar, bağlantı kesme ve geri dönme.
- Tek/çift/dönel hesap, hatalı fonksiyon sonrası eski sonucun görünmemesi, sekme geçişleri.
- Görsel ve metin Gemini analizi, aktarım, eksik sınırların elle tamamlanması.
- STL dosyalarını dilimleyicide ölçü ve mesh bütünlüğü açısından doğrulayın.

SINIRLAMALAR
SymPy sembolik işlemleri karmaşık girdilerde yavaşlayabilir. AST izin listesi kod
çalıştırma riskini azaltır ancak tam kaynak tüketimi izolasyonu değildir. Sayısal
örnekleme tüm tekillikleri yakalamayabilir. Her sonucun matematiksel ve fiziksel
uygunluğu kontrol edilmelidir. Gemini bağlantı testi API kotası kullanabilir.
