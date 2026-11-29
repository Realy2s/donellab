MATH LAB - IKI DEGISKENLI FONKSIYON GUNCELLEMESI
================================================

Bu paket, mevcut Streamlit uygulamasina f(x,y) fonksiyon modu ekler.
Eski f(x) / donel cisim / disk / Braille / STL akisi korunmustur.

KURULUM
-------
1. Yedek olarak mevcut app.py ve cozum.py dosyalarinizi saklayin.
2. Bu paketteki app.py ve cozum.py dosyalarini proje klasorundeki dosyalarla degistirin.
   Streamlit Cloud ana dosyaniz donellab.py ise paketteki donellab.py dosyasini
   onun yerine koyun (cozum.py ayni klasorde kalmali).
3. requirements.txt dosyasindaki kutuphaneleri kurun:
       pip install -r requirements.txt
4. Uygulamayi baslatin:
       python -m streamlit run app.py
5. Streamlit Cloud kullaniyorsaniz ayni dosyalari GitHub deposuna yukleyip
   uygulamanin yeniden dagitilmasini bekleyin.

IKI DEGISKENLI MOD NASIL KULLANILIR?
-----------------------------------
Sol menuden "Iki degiskenli f(x,y)" secin.
Fonksiyon, x araligi, y araligi ve grafik cozunurlugunu girin.
Ornek:
    x^2+y^2
x min: -3, x max: 3
y min: -3, y max: 3

Desteklenen yazim ornekleri:
    x^2+y^2
    sin(x)+cos(y)
    2*x+3*y
    sqrt(x^2+y^2+1)
    exp(-x^2-y^2)

Carpma isaretini acik yazin: 2*x. "2x" veya "xy" kisaltmasi bu modda
kabul edilmez. Us icin ^ veya ** kullanabilirsiniz. Fonksiyon basina
"f(x,y)=" yazmak da kabul edilir.

IKI DEGISKENLI MODDA NELER VAR?
-------------------------------
- Etkilesimli 3B z=f(x,y) yuzey grafigi
- Sembolik kismi turevler: df/dx ve df/dy
- Grid uzerinden sayisal yaklasik yuzey alani
- Dikdortgen tanim bolgesi uzerinde sayisal cift integral
- Yuzey, alt taban ve cevre duvarlariyla kapali STL modeli

Notlar:
- Sayisal integral ve yuzey alani yaklasik hesaptir; grid cozunurlugu sonucu etkiler.
- Fonksiyon secilen dikdortgen araligin tamaminda reel ve sonlu deger vermelidir.
- Fonksiyon z=0'in altina iniyorsa cift integral isaretli/net integraldir;
  fiziksel hacim olarak yorumlanmamalidir.
- STL, yuzeyin minimum z degerinin biraz altindaki bir tabana kadar kapatilir.
- Mevcut metin ayrıştırma ve isteğe bağlı OCR akışı tek değişkenli f(x)
  soruları içindir; iki değişkenli modda fonksiyonu şimdilik elle girin.
- Görsel OCR için pytesseract/Pillow paketlerine ek olarak işletim sisteminde
  Tesseract OCR programının kurulu olması gerekir.
- Yeni iki degiskenli ifade okuyucu yalnizca sayisal sabitleri, x ve y'yi,
  + - * / ^ islemlerini ve izin verilen matematik fonksiyonlarini kabul eder.

ORNEK KONTROL
-------------
f(x,y)=x^2+y^2, x,y araligi [-3,3] girildiginde:
- df/dx = 2*x
- df/dy = 2*y
- Cift integral yaklasik 216 birim^3 cikmalidir.

Tek degiskenli donel cisim modu icin eski f(x), a ve b alanlarini kullanmaya
ayni sekilde devam edebilirsiniz.
