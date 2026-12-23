# JARVIS Kullanım Kılavuzu

**Türkçe** · [English](USER_GUIDE.md) · [Ana sayfaya dön](../README.md)

Bu kılavuz Jarvis'i ilk kez kuran birinin bilmesi gereken her şeyi, adım adım anlatır. Acelen varsa [2. Kurulum](#2-kurulum) ve [3. İlk açılış](#3-ilk-açılış-yapay-zekâ-seçimi) bölümleri yeterli; gerisine ihtiyaç duydukça bakabilirsin.

## İçindekiler

1. [Sistem gereksinimleri](#1-sistem-gereksinimleri)
2. [Kurulum](#2-kurulum)
3. [İlk açılış: yapay zekâ seçimi](#3-ilk-açılış-yapay-zekâ-seçimi)
4. [Arayüz turu](#4-arayüz-turu)
5. [Sesli kullanım](#5-sesli-kullanım)
6. [Telefondan kullanım](#6-telefondan-kullanım)
7. [Neler yapabilir: örnek komutlar](#7-neler-yapabilir-örnek-komutlar)
8. [Mail kurulumu](#8-mail-kurulumu)
9. [Google Takvim kurulumu](#9-google-takvim-kurulumu)
10. [Ayarlar](#10-ayarlar)
11. [Onaylar, gizlilik ve verilerin](#11-onaylar-gizlilik-ve-verilerin)
12. [Komut satırı](#12-komut-satırı)
13. [Sorun giderme](#13-sorun-giderme)
14. [Geliştiriciler için](#14-geliştiriciler-için)

---

## 1. Sistem gereksinimleri

| | En az | Önerilen |
|---|---|---|
| İşletim sistemi | Windows 10, macOS 12, güncel bir Linux | Windows 11 |
| Python | 3.10 | 3.12 veya 3.13 |
| Bellek | 4 GB | 8 GB |
| İnternet | Gemini/Groq/ücretli modeller ve ses servisleri için gerekli | |
| Tarayıcı | Chrome, Edge veya Safari (mikrofon için) | Chrome / Edge |

> **Yerel model kullanacaksan:** Ollama veya LM Studio ile model çalıştırmak bilgisayarın gücüne bağlıdır. Ekran kartı olmayan bilgisayarlarda büyük modeller çok yavaş çalışır. Böyle bir bilgisayarda ücretsiz **Gemini** çok daha iyi bir deneyim sunar.

---

## 2. Kurulum

### 2.1. Python'u kur

1. [python.org/downloads](https://www.python.org/downloads/) adresinden en güncel Python'u indir.
2. **Windows:** Kurulumun ilk ekranında en alttaki **"Add python.exe to PATH"** kutusunu mutlaka işaretle, sonra **Install Now**'a bas.
3. Kontrol etmek için bir terminal aç ve `python --version` yaz (macOS/Linux'ta `python3 --version`). `Python 3.10` veya üstü görmelisin.

### 2.2. Jarvis'i indir

- **Kolay yol:** GitHub sayfasında yeşil **Code** düğmesine, sonra **Download ZIP**'e bas. ZIP'i masaüstü gibi kolay bulacağın bir yere çıkar.
- **Git ile:** `git clone https://github.com/MehmetTheDev/Jarvis.git`

### 2.3. Kur ve başlat

**Windows**

1. Çıkardığın klasörde **`install.bat`** dosyasına çift tıkla.
2. Açılan siyah pencere gerekli paketleri kurar (internet hızına göre 1–3 dakika). Bitince masaüstüne **Jarvis** kısayolu ekler.
3. Masaüstündeki **Jarvis** kısayoluna çift tıkla. Bundan sonra Jarvis'i hep böyle açacaksın.

> Windows "Windows kişisel bilgisayarınızı korudu" uyarısı gösterirse **Ek bilgi → Yine de çalıştır**'a bas. Bu uyarı internetten indirilen her `.bat` dosyasında çıkar.

**macOS / Linux**

```bash
cd Jarvis
bash install.sh     # bir kere
bash start.sh       # her açılışta
```

**Elle kurulum (her sistem)**

```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt -r requirements-extra.txt
python -m jarvis
```

`requirements-extra.txt` isteğe bağlıdır. Klavye/fare kontrolü, hızlı ekran görüntüsü ve exe/dll analizi bu paketlerle gelir.

### 2.4. Güncelleme

Yeni sürümü indirip eski klasörün üzerine kopyala ve `install.bat` / `bash install.sh` dosyasını bir kez daha çalıştır. Git kullanıyorsan `git pull` yeterli. Ayarların, anahtarların ve geçmişin ayrı bir klasörde (`~/.jarvis`) durduğu için güncellemede kaybolmaz.

---

## 3. İlk açılış: yapay zekâ seçimi

Jarvis ilk açıldığında ark reaktör yüklenir ve karşına **"Bir yapay zekâ seç"** ekranı gelir. Sağlayıcılar üç gruba ayrılır:

![Yapay zekâ seçimi](screenshots/ilk-acilis.jpg)

### Ücretsiz

| Sağlayıcı | Nasıl anahtar alınır |
|---|---|
| **Google Gemini** *(önerilen)* | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) adresine Google hesabınla gir → **Create API key** → anahtarı kopyala. Hızlı, akıllı ve görselleri anlıyor; "ekranıma bak" özelliği için en iyi seçenek. |
| **Groq** | [console.groq.com/keys](https://console.groq.com/keys) → **Create API Key**. Çok hızlıdır ama ücretsiz katmanın dakikalık sınırı düşüktür. |

### Ücretli

| Sağlayıcı | Nereden |
|---|---|
| **OpenAI (ChatGPT)** | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) |
| **Anthropic Claude** | [console.anthropic.com](https://console.anthropic.com/settings/keys) |
| **xAI Grok** | [console.x.ai](https://console.x.ai) |
| **RouteLLM (Abacus.AI)** | [abacus.ai](https://abacus.ai/app/route-llm-apis) |

> ChatGPT Plus veya Claude Pro aboneliği API anahtarı **değildir**. API kullanımı ayrıca, kullandıkça ücretlendirilir.

### Yerel (internetsiz)

| Uygulama | Hazırlık |
|---|---|
| **Ollama** | [ollama.com](https://ollama.com/download)'dan kur, terminalde bir model indir (`ollama pull qwen3:4b` gibi). Ollama arka planda açık kalsın. |
| **LM Studio** | [lmstudio.ai](https://lmstudio.ai)'dan kur, bir model indir, **Developer** sekmesinden **Start Server**'a bas. |

Yerel sağlayıcıyı seçtiğinde sunucu adresi otomatik dolar (`http://localhost:11434/v1` ve `http://localhost:1234/v1`); genelde dokunman gerekmez.

### Bağlanma

![API anahtarı](screenshots/api-anahtari.jpg)

1. Bir sağlayıcıya tıkla.
2. **Anahtarı buradan al ↗** bağlantısıyla anahtarını al ve kutuya yapıştır.
3. **Bağlan**'a bas. Jarvis anahtarı dener, çalışan modelleri listeler ve en uygununu seçer.

Hata alırsan mesaj ne olduğunu söyler: "Anahtar geçersiz", "Sunucuya ulaşılamadı" gibi. **Şimdilik atla** dersen daha sonra sol üstteki model düğmesinden bağlanabilirsin.

---

## 4. Arayüz turu

### Atölye görünümü

En az 1080×600 piksellik bir pencerede Jarvis atölye görünümüyle açılır. Sağ üstteki küp simgesi atölye ile sade görünüm arasında geçirir; aynı seçim **Ayarlar → Genel → Görünüm**'de de var.

- **Uyandırma:** "Jarvis, uyan" yaz ya da söyle. Paneller yerine oturur, sistem durumu ve sıradaki iş okunur.
- **Büyütme:** panel başlığına çift tıkla ya da ⤢ düğmesine bas. Esc ile kapanır.
- **İkinci monitör:** ⧉ paneli ayrı pencerede açar. Doğrudan adresler: `/?panel=systems`, `missions`, `intel`, `holo`.
- **Görevler:** alttaki kutuya bir iş yaz ya da "arka planda … yap" de. Aynı anda en fazla iki görev çalışır, diğerleri sıraya girer. Mail gönderme, dosya silme ve komut çalıştırma arka plan görevlerinde de onay ister; üç dakikada cevap verilmezse o adım atlanır.
- **Protokoller:** hazır gelenler atölye, odak ve gece. "Sinema protokolü oluştur: …" ile yenisini ekle, "sinema protokolünü sil" ile kaldır.
- **Hologram:** modeli sürükleyerek çevir, tekerlekle yaklaştır. `.stl` ya da `.obj` dosyasını pencereye bırak (en fazla 60 MB). Filament tahmini PLA ve yaklaşık %20 doluluk içindir; kesin değeri dilimleyici programın verir.
- **Robot kol:** fareyi gezdir, uç nokta takip etsin. J1 taban, J2 omuz, J3 dirsek, J4 bilek, GRP kıskaç. Açılar 0–180 derecedir; kendi kolunda servo yönü ve sıfır noktası farklı olabilir, gerçek kola yüklemeden önce yüksüz ve yavaş dene.
- **Piyasalar:** veriler Yahoo Finance'ten gelir ve gecikmeli olabilir. Yatırım tavsiyesi değildir.
- **Nöbetçi:** pil %20'nin altına inince, disk %94'ü ya da bellek bir süre %93'ü geçince Jarvis haber verir. **Ayarlar → Genel**'den kapatılır.

### Sade görünüm

![Ana ekran](screenshots/ana-ekran.jpg)

### Üst çubuk

| Öğe | Ne işe yarar |
|---|---|
| **Model düğmesi** (sol üst) | Hangi yapay zekânın ve modelin kullanıldığını gösterir. Tıklayınca tüm sağlayıcılar açılır: başka birine geçebilir, modeli değiştirebilir, anahtarı yenileyebilirsin. Renkli nokta katmanı gösterir: yeşil ücretsiz, sarı ücretli, mavi yerel. |
| **Yeşil nokta** | Arayüzün Jarvis'e bağlı olduğunu gösterir. Kırmızıya dönerse bağlantı kopmuştur, kendiliğinden yeniden bağlanır. |
| 📱 **Telefon** | Telefonu bağlamak için QR kodu açar. Bağlı telefon varsa üstünde sayı görünür. |
| 🖥️ **Kısayol** | Masaüstüne Jarvis kısayolu oluşturur. |
| ▯ **Panel** | Sağdan sohbet geçmişi ve "Bugün" panelini açar. |
| ⚙️ **Ayarlar** | Tüm ayarlar. Bkz. [10. Ayarlar](#10-ayarlar). |

![Model menüsü](screenshots/model-menusu.jpg)

### Ark reaktör

| Görünüm | Anlamı |
|---|---|
| Mavi, yavaş dönüyor | Hazır, seni bekliyor |
| Yeşil, parçalar sesinle titriyor | Seni dinliyor |
| Sarı, içine çökmüş, hızlı dönüyor | Düşünüyor ya da bir iş yapıyor |
| Sese göre nabız gibi atıyor | Konuşuyor |
| Kısa süre kırmızı | Bir hata oldu; açıklaması altta yazar |

Kürenin altında durum yazısı, onun altında Jarvis'in cevabı (yazılırken canlı akar) ve Jarvis'in o an kullandığı araçlar ("İnternette arıyor", "Hatırlatıcı"…) görünür.

### HUD panelleri

Ekran yeterince genişse kürenin iki yanında iki panel görünür:

- **Sol:** saat ve tarih, sıradaki hatırlatıcı, bugünkü dersler (ders programı kayıtlıysa) ve bugünün yapılacakları. Bir görevin yanındaki kutuya tıklarsan tamamlandı olarak işaretlenir.
- **Sağ:** sistem durumu (kullanılan yapay zekâ, ses motoru, bağlantı, bağlı cihaz sayısı), ses dalgası ve son konuşmalar. Son konuşmalara tıklayınca tüm sohbet geçmişi açılır.

### Alt çubuk

| Düğme | İşlev |
|---|---|
| 🔊 | Sesli yanıtları aç/kapat (kütüphanede misin, kapat) |
| 🖼️ | Görsel ekle: ödev fotoğrafı, ekran görüntüsü, bir grafik… En fazla 4 tane. |
| Yazı kutusu | Yaz ve Enter'a bas |
| 👁️ | **Ekranıma bak.** Kutuya bir soru yazıp basarsan o soruyla birlikte ekrana bakar. |
| ➤ | Gönder |
| 🎙️ | Konuş. Konuşma bitince otomatik gönderilir. |
| ■ | Jarvis düşünürken ya da konuşurken çıkar; işi durdurur. |

### Yan panel

![Bugün paneli](screenshots/bugun.jpg)

- **Sohbet:** tüm konuşma geçmişi. En altta **Sohbeti temizle** var. Bu, Jarvis'in hafızasındaki kişisel bilgileri silmez, sadece konuşma geçmişini temizler.
- **Bugün:** bugünkü dersler, tüm hatırlatıcılar (çöp kutusuyla iptal edebilirsin) ve yapılacaklar listesi (buradan elle görev de ekleyebilirsin).

### Klavye kısayolları

| Kısayol | İşlev |
|---|---|
| **Ctrl + Boşluk** (macOS'ta da Ctrl) | Konuşmaya başla / bitir |
| **Esc** | Jarvis'i durdur, menüyü ya da paneli kapat |
| **Enter** | Yazdığını gönder |

---

## 5. Sesli kullanım

### 5.1. Konuşma

1. 🎙️ düğmesine bas ya da **Ctrl + Boşluk**.
2. İlk seferde tarayıcı mikrofon izni ister, **İzin ver** de.
3. Konuş. Kısa bir sessizlikten sonra cümle otomatik gönderilir.

### 5.2. Sürekli dinleme ("Hey Jarvis")

**Ayarlar → Ses → Sürekli dinle**'yi açarsan mikrofon açık kalır ve sadece **"Jarvis"** kelimesiyle başlayan cümleler gönderilir:

> "Jarvis, saat kaç?" → gönderilir
> "Annem yemek hazır dedi" → yok sayılır

Sadece "Jarvis" dersen "Buyurun efendim?" diye cevap verir. Uyandırma kelimesini aynı yerden değiştirebilirsin.

### 5.3. Jarvis'in sesi

**Ayarlar → Ses → Ses motoru:**

| Motor | Ücret | Kurulum |
|---|---|---|
| **Microsoft Edge** | Ücretsiz | Hiçbir şey gerekmez. Türkçe için `tr-TR-AhmetNeural` (erkek) ve `tr-TR-EmelNeural` (kadın) var. |
| **Gemini TTS** | Gemini ücretsiz katmanı | Gemini anahtarın varsa hazır. 30 farklı ses arasından seçebilirsin (Charon, Kore, Puck…). |
| **ElevenLabs** | Ücretsiz deneme + ücretli | [elevenlabs.io](https://elevenlabs.io) → profil → **API Keys** bölümünden anahtar al ve Ses sekmesindeki kutuya yapıştır. Anahtarı girince seslerin listesi gelir. Model olarak `eleven_multilingual_v2` Türkçe için iyidir. |
| **Fish Audio** | Ücretli | [fish.audio](https://fish.audio)'da API anahtarı oluştur. Beğendiğin bir sesin sayfasındaki model kimliğini (adres çubuğundaki uzun kod) **Ses kimliği** kutusuna yaz. |
| **Tarayıcı sesi** | Ücretsiz, çevrimdışı | İşletim sisteminin kendi sesi. Kalite cihaza göre değişir. |

**Sesi dene** düğmesiyle anında dinleyebilirsin. Seçtiğin servis bir sebeple çalışmazsa Jarvis susmaz, tarayıcının sesiyle konuşmaya devam eder.

### 5.4. Konuşma tanıma

**Ayarlar → Ses → Konuşma tanıma:**

- **Tarayıcı** *(varsayılan, ücretsiz)*: Chrome, Edge ve Safari'de çalışır.
- **Groq Whisper**: Brave, Opera, Firefox gibi tarayıcılarda ya da daha doğru tanıma için. Groq anahtarı yeter (ücretsiz).
- **Gemini** / **OpenAI Whisper**: ilgili anahtarla.

### Canlı ses modu (Gemini Live)

Normal modda Jarvis önce sesini yazıya çevirir, cevabı düşünür, sonra okur. Canlı modda bunların hepsi Gemini Live ile tek bir bağlantıda olur; telefon görüşmesi gibi.

1. **Ayarlar → API anahtarları** bölümüne Gemini anahtarını gir (aistudio.google.com adresinden ücretsiz alınır).
2. **Ayarlar → Ses → Canlı ses modunu kullan** seçeneğini aç.
3. Mikrofon düğmesine bas. Düğme mavi yanınca konuşabilirsin; tekrar basınca görüşme biter.

- Jarvis konuşurken araya girebilirsin; hemen susup seni dinler.
- Mail, takvim, ekrana bakma gibi bütün araçlar canlı modda da çalışır. Onay isteyen işlemler yine ekranda sorulur.
- **Canlı model** "Otomatik" kalabilir: en yeni Gemini Live modelini dener, hesabın desteklemiyorsa bir öncekine geçer.
- **Canlı ses** listesinden Jarvis'in sesini seçebilirsin (Charon tok ve ciddi bir erkek sesi).
- Yazılı sohbet ve model seçicideki model canlı moddan etkilenmez.
- Canlı modda ses doğrudan tarayıcıdan Google'a gider. Telefondan kullanırken anahtarın telefondaki tarayıcıya da gönderilir; Jarvis'i sadece güvendiğin cihazlara bağla.

---

## 6. Telefondan kullanım

![Telefon bağlama](screenshots/telefon-qr.jpg)

1. Telefon ve bilgisayar **aynı Wi-Fi ağında** olsun.
2. Bilgisayardaki Jarvis'te üstteki 📱 düğmesine bas.
3. Telefonun kamerasıyla QR kodu okut.
4. "Bu bağlantı gizli değil" / "Not private" uyarısı çıkarsa:
   - **iPhone (Safari):** *Ayrıntıları Göster → bu web sitesini ziyaret et → Ziyaret Et*
   - **Android (Chrome):** *Gelişmiş → … sitesine devam et*

   Bu uyarının sebebi şu: bağlantı şifreli, ama sertifikayı bir şirket değil Jarvis'in kendisi üretiyor. Güvenle devam edebilirsin.
5. İstersen **Paylaş → Ana Ekrana Ekle** ile Jarvis'i uygulama gibi kullan.

Telefondaki Jarvis bilgisayardakiyle aynıdır: aynı geçmiş, aynı hatırlatıcılar, aynı ayarlar. Telefondan sorduğun sorunun cevabı telefonda okunur. Telefonun kamerasıyla ödev fotoğrafı çekip 🖼️ ile gönderebilirsin.

**Erişimi kesmek için:** QR penceresindeki **Eski bağlantıları iptal et** düğmesine bas. Bağlı tüm telefonların bağlantısı kesilir, yeni bir QR oluşur.

> Telefon, Jarvis bilgisayarda açıkken çalışır. Bilgisayar kapalıyken telefondan erişemezsin.

---

## 7. Neler yapabilir: örnek komutlar

Jarvis'le normal konuşur gibi konuşabilirsin; belli bir kalıp ezberlemen gerekmez. Aşağıdakiler sadece fikir vermek için.

### 7.1. Günlük hayat

```
Günaydın Jarvis
Yarın sabah 7'de beni uyandır
Her hafta içi 22:30'da "telefonu bırak" diye hatırlat
20 dakika sonra fırını kontrol etmemi hatırlat
Makarna için 9 dakikalık zamanlayıcı kur
Hatırlatıcılarımı göster  ·  Matematik hatırlatıcısını iptal et
Yapılacaklara ekle: kitap iade et
Bugün ne yapmam lazım?
Not al: proje fikri, akıllı saksı
Kantinde 85 lira harcadım  ·  Bu ay ne kadar harcadım?
Unutma, kardeşimin doğum günü 3 Mart  ·  Benim hakkımda neler biliyorsun?
```

"Günaydın" deyince Jarvis günün özetini çıkarır: hava durumu (Ayarlar'da şehrin kayıtlıysa), bugünkü dersler, takvim, hatırlatıcılar, yapılacaklar ve önemli haberler.

Hatırlatıcı zamanı geldiğinde Jarvis sesli söyler ve ekranda bildirim gösterir. Jarvis penceresi kapalı ama program çalışıyorsa bildirim işletim sisteminin kendi bildirimiyle gelir.

### 7.2. Okul

```
Pazartesi 8:30-9:10 Matematik, 9:20-10:00 Fizik, 10:10-10:50 Türkçe… bunu ders programıma kaydet
Yarın hangi derslerim var?
Cuma kimya sınavım var, konular: mol, gazlar, çözeltiler. Bana çalışma planı çıkar ve hatırlatıcı kur
Fotosentezi 8. sınıf seviyesinde örnekle anlat
Bu konuyu özetleyip Word belgesi yap
İndirilenler'deki ödev.pdf dosyasını oku ve soruları çöz
25 dakikalık 4 turluk pomodoro başlat
```

- **Çalışma planı** her konu için oturumlar ayarlar, aralara tekrar günleri koyar ve bir **.ics takvim dosyası** üretir. Bu dosyayı Google Takvim, Outlook ya da iPhone takvimine aktarabilirsin.
- **Belgeler** `Jarvis/Belgeler` klasörüne kaydedilir ve otomatik açılır. Desteklenen biçimler: Word (.docx), HTML, Markdown ve metin.
- **Fotoğrafla soru:** 🖼️ ile sorunun fotoğrafını ekle, "bunu adım adım çöz" de.

### 7.3. Ekranına bakma

```
Ekranıma bak, tek hamlede mat var mı?
Ekrandaki soruyu çözmeme yardım et
Bu hata mesajı ne demek?
Ekranda ne görüyorsun?
```

Ya da 👁️ düğmesine bas. Jarvis ekranın görüntüsünü alıp yapay zekâya gösterir; cevabı sesli söyler.

> Bu özellik için seçili modelin görüntü anlaması gerekir. Gemini en iyisidir. Seçili model görüntü anlamıyorsa Jarvis aynı sağlayıcıda görüntü anlayan bir modele kendiliğinden geçmeyi dener. Satranç tahtası gibi detaylı görüntülerde yapay zekâ bazen taşları yanlış okuyabilir; önemli kararları kendin de kontrol et.

### 7.4. İnternet ve bilgi

```
Bugünün önemli haberleri neler?  ·  Teknoloji haberlerini oku
Yarın İstanbul'da hava nasıl olacak?
100 dolar kaç TL?
Kara delikler hakkında Vikipedi'de ne yazıyor?
2024 Nobel Fizik ödülünü kim aldı? (internette arar)
Bu sayfayı özetle: https://…
(12,5 × 8) / 3 + √144 kaç eder?
```

Değişebilen bilgileri (haber, fiyat, maç sonucu, hava) Jarvis uydurmaz, her seferinde internetten kontrol eder.

### 7.5. Bilgisayar kontrolü

```
Spotify'ı aç  ·  Chrome'u kapat
YouTube'da lo-fi müzik aç  ·  Trendyol'da kablosuz kulaklık ara
Sesi yüzde 30 yap  ·  Sesi kapat
Sonraki şarkı  ·  Müziği durdur
Ekran görüntüsü al
Bilgisayarı kilitle  ·  Bilgisayarı 30 dakika sonra kapat
Bilgisayarımın durumu nasıl? (işlemci, bellek, pil)
Bunu panoya kopyala
```

Klavyeyle yazma, tuşa basma ve tıklama özellikleri `requirements-extra.txt` paketleriyle gelir ve onay ister.

### 7.6. Mail ve takvim

```
Okunmamış maillerim var mı?
Öğretmenimden gelen son maili oku
ornek@gmail.com adresine yarın gelemeyeceğimi kibarca anlatan bir mail yaz
Bu maile "teşekkürler, aldım" diye yanıt ver
Bu haftaki etkinliklerim neler?
Cumartesi 14:00'te Ali'yle sinema, takvime ekle
```

Mail ve takvim için önce [8](#8-mail-kurulumu) ve [9](#9-google-takvim-kurulumu)'daki kurulumları yapmalısın.

### 7.7. Kod

```
Python'da basit bir hesap makinesi yaz
Bana HTML ve CSS ile kişisel bir web sitesi yap
Pygame ile yılan oyunu yaz ve masaüstüne kısayol koy
Bu kodu çalıştır ve sonucu söyle
pip ile requests paketini kur
```

- Projeler `Jarvis/Projeler` klasörüne yazılır.
- **Python çalıştırma** onay ister (Güven modu açıksa sormaz). **Terminal komutları** her zaman onay ister.

### 7.8. Reverse engineer anything

```
https://ornek.com sitesini incele, hangi teknolojilerle yapılmış?
İndirilenler'deki uygulama.apk ne yapıyor?
Masaüstündeki program.exe'yi incele
Bu proje klasörünün yapısını çıkar
Bu sitenin tasarımını incele ve benzerini benim için yaz
```

Jarvis hiçbir şeyi çalıştırmadan, dosyayı ya da sayfayı dışarıdan inceler:

| Hedef | Çıkardığı bilgiler |
|---|---|
| Web sitesi | Kullanılan çatılar (React, Vue, WordPress…), API uç noktaları, formlar, sayfa düzeni, başlıklar, renk paleti, fontlar |
| .exe / .dll | Mimari, bölümler, kullandığı kütüphaneler, .NET olup olmadığı, sıkıştırılmış olabileceği uyarısı |
| .apk | Android uygulaması mı, hangi motorla yapılmış (Unity, Flutter, React Native, Kotlin), yerel kütüphaneler |
| .jar, .pyc, .db | Paket içeriği, Python fonksiyon adları ve metinleri, veritabanı tabloları |
| Kaynak kod / klasör | Diller, kullanılan teknolojiler, sınıflar, fonksiyonlar, dosya ağacı, README |
| Her ikili dosya | Hash değerleri, içindeki adresler, e-postalar ve okunabilir metinler |

Jarvis çalışma klasörü dışındaki bir dosyayı incelemeden önce izin ister. Bu özelliği sadece hakkın olan dosya ve sitelerde, öğrenmek amacıyla kullan.

---

## 8. Mail kurulumu

Jarvis mail için **uygulama şifresi** kullanır, normal şifren değil. Böylece asıl şifren hiçbir yere yazılmaz.

### Gmail

1. [myaccount.google.com/security](https://myaccount.google.com/security) adresinde **2 Adımlı Doğrulama**'yı aç (açık değilse).
2. [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords) adresine git.
3. Uygulama adı olarak `Jarvis` yaz → **Oluştur**.
4. Çıkan 16 harfli şifreyi kopyala.
5. Jarvis'te **Ayarlar → Hesaplar**: **Mail adresi** kutusuna adresini yaz. **Uygulama şifresi** kutusuna 16 harfli şifreyi yapıştır, **Kaydet**'e bas.

![Hesaplar](screenshots/ayarlar-hesaplar.jpg)

### Outlook, Hotmail, Yahoo, iCloud, Yandex

Sunucu ayarları otomatik tanınır. Her birinin hesap güvenlik sayfasında "uygulama şifresi" oluşturup aynı şekilde gir.

### Diğer sağlayıcılar

**Sunucu ayarları** bölümünü açıp IMAP ve SMTP adreslerini gir. Bu bilgiler mail sağlayıcının yardım sayfasında yazar.

> **Önemli:** Jarvis mail gönderirken ya da yanıtlarken her seferinde ekrana alıcıyı, konuyu ve metni gösteren bir onay penceresi açar. Sen **Onayla** demeden hiçbir mail gitmez.

---

## 9. Google Takvim kurulumu

Google Takvim'e bağlamadan da Jarvis etkinlik ekleyebilir: tarayıcıda bilgileri doldurulmuş bir "takvime ekle" sayfası açar, sen **Kaydet**'e basarsın. Tam otomatik ekleme ve etkinlikleri okuma için aşağıdaki kurulumu bir kez yap (10 dakika sürer):

1. [console.cloud.google.com](https://console.cloud.google.com/) adresine gir, üstten **Yeni proje** oluştur (adı `Jarvis` olabilir).
2. **API'ler ve Hizmetler → Kitaplık**'ta **Google Calendar API**'yi bul, **Etkinleştir**'e bas.
3. **API'ler ve Hizmetler → OAuth izin ekranı**:
   - Kullanıcı türü: **Harici (External)**
   - Uygulama adı: `Jarvis`, destek e-postası: kendi adresin
   - **Test kullanıcıları** bölümüne kendi Gmail adresini ekle
4. **Kimlik bilgileri → Kimlik bilgisi oluştur → OAuth istemci kimliği**:
   - Uygulama türü: **Masaüstü uygulaması (Desktop app)**
   - **Oluştur**'a bas; çıkan **Client ID** ve **Client secret**'ı kopyala.
5. Jarvis'te **Ayarlar → Hesaplar → Google Takvim**: Client ID ve Client secret'ı gir, **Google ile bağlan**'a bas.
6. Açılan Google sayfasında hesabını seç. "Google bu uygulamayı doğrulamadı" uyarısı çıkarsa **Devam**'a bas; uygulama senin kendi uygulaman. Sonra izin ver.
7. "Google Takvim bağlandı ✓" yazısını görünce sekmeyi kapat.

> Google, "test" durumundaki uygulamaların oturumunu 7 günde bir sona erdirir. "Google oturumu yenilenemedi" mesajı alırsan **Google ile bağlan**'a tekrar bas. Bunu kalıcı yapmak için OAuth izin ekranında uygulamayı **Yayınla (Publish)** durumuna alabilirsin.

Bağlantı bilgisayardaki Jarvis penceresinden yapılmalıdır, telefondan değil.

---

## 10. Ayarlar

⚙️ düğmesiyle açılır. Değişiklikler anında kaydedilir.

### Genel

![Genel ayarlar](screenshots/ayarlar-genel.jpg)

| Ayar | Açıklama |
|---|---|
| Adın | Jarvis'in seni tanıması için |
| Şehir | Hava durumu ve günlük özet için |
| Dil | Türkçe / English: hem arayüz hem Jarvis'in konuşma dili |
| Arayüz | **Python (masaüstü uygulaması):** Jarvis kendi penceresinde açılır. **Web (tarayıcı):** varsayılan tarayıcında açılır. Bir sonraki açılışta geçerli olur. |
| Küre görünümü | Ark reaktör ya da parçacık küre |
| Haber kaynakları | Türkiye ya da dünya (İngilizce) |
| Güven modu | Açıksa orta riskli işlemlerde onay sormaz: uygulama kapatma, klavye/fare, Python çalıştırma gibi. Mail, silme, terminal komutu ve kapatma **her zaman** onay ister. |

### Ses

![Ses ayarları](screenshots/ayarlar-ses.jpg)

Ses motoru, ses seçimi, ses denemesi, konuşma tanıma, sürekli dinleme ve uyandırma kelimesi. Bkz. [5. Sesli kullanım](#5-sesli-kullanım).

### Hesaplar

Mail ve Google Takvim. Bkz. [8](#8-mail-kurulumu) ve [9](#9-google-takvim-kurulumu).

### API anahtarları

![API anahtarları](screenshots/ayarlar-api.jpg)

Tüm yapay zekâ ve ses servislerinin anahtarları tek yerde. Anahtar kayıtlıysa kutuda "•••••• kayıtlı" yazar. Değiştirmek için yenisini yazıp **Kaydet**'e bas. Silmek için kutuyu boş bırakıp **Kaydet**'e bas.

> Anahtarlar ortam değişkenlerinden de okunur: `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `XAI_API_KEY`, `ROUTELLM_API_KEY`, `ELEVENLABS_API_KEY`, `FISH_AUDIO_API_KEY`.

### Gelişmiş

![Gelişmiş](screenshots/ayarlar-gelismis.jpg)

| Ayar | Açıklama |
|---|---|
| Araç gönderimi | **Otomatik** (önerilen), **Hepsi her zaman** ya da **Sadece gerekenler**. Groq ve yerel modellerin istek boyutu sınırlı olduğu için Jarvis bu modellerde sadece konuyla ilgili araçları gönderir. |
| Ollama / LM Studio | Yerel sunucu adresleri; başka bir bilgisayardaki sunucuyu da kullanabilirsin |
| Telefon bağlantısı | Kapatırsan telefon erişimi tamamen kapanır (yeniden açılışta geçerli) |
| Sohbeti temizle · Masaüstüne kısayol · Jarvis'i kapat | |

---

## 11. Onaylar, gizlilik ve verilerin

### Onay sistemi

![Onay penceresi](screenshots/onay.jpg)

Jarvis'in araçları üç seviyededir:

| Seviye | Örnekler | Davranış |
|---|---|---|
| Güvenli | Arama, hatırlatıcı, not, uygulama açma | Direkt yapılır |
| Orta | Uygulama kapatma, klavye/fare, Python çalıştırma | Onay ister (Güven modu açıksa istemez) |
| Kritik | Mail gönderme/yanıtlama, dosya silme, terminal komutu, bilgisayarı kapatma, takvimden silme | **Her zaman** onay ister, sarı çerçeveli pencereyle |

Bunlara ek olarak Jarvis çalışma klasörü (`~/Jarvis`) dışına bir dosya yazmadan ya da dışındaki bir dosyayı incelemeden önce de her zaman sorar. Onay penceresi 3 dakika içinde cevaplanmazsa işlem iptal edilir.

### Veriler nerede?

| Klasör | İçerik |
|---|---|
| `~/.jarvis/config.json` | Ayarlar ve API anahtarları (yalnızca senin kullanıcın okuyabilir) |
| `~/.jarvis/jarvis.db` | Sohbet geçmişi, hatırlatıcılar, görevler, notlar, hafıza, harcamalar, ders programı |
| `~/.jarvis/certs/` | Telefon bağlantısı için sertifika |
| `~/Jarvis/` | Jarvis'in ürettiği dosyalar: `Belgeler`, `Projeler`, `Takvim`, `Ekran` |

`~` senin kullanıcı klasörün: Windows'ta `C:\Users\AdınSoyadın`.

- **Her şeyi sıfırlamak için:** Jarvis'i kapat ve `~/.jarvis` klasörünü sil.
- **Yedeklemek için:** `~/.jarvis` klasörünü kopyala.
- **Hafızayı yönetmek için:** "Benim hakkımda neler biliyorsun?", "Okulumla ilgili bilgiyi unut".

### Güvenlik

- Bilgisayardaki arayüz sadece `127.0.0.1` adresinden açılır; ağdaki başka biri erişemez.
- Telefon bağlantısı HTTPS ile şifrelenir ve QR koddaki gizli anahtarı ister.
- Gelen her istek adres (Host) ve kaynak (Origin) kontrolünden geçer. Böylece açtığın kötü niyetli bir web sitesi arka planda Jarvis'e komut gönderemez.
- Jarvis bir web sayfasını okurken yerel ağ adreslerine erişmez.

---

## 12. Komut satırı

```bash
python -m jarvis              # Jarvis'i başlat (ayarlardaki arayüzle)
python -m jarvis --no-window  # pencere açmadan sadece sunucuyu başlat
python -m jarvis --no-lan     # telefon bağlantısı olmadan başlat
python -m jarvis --port 9000  # farklı port
python -m jarvis shortcut     # masaüstü kısayolu oluştur
python -m jarvis phone        # telefon QR kodunu terminalde göster
python -m jarvis doctor       # kurulumu kontrol et
python -m jarvis --version
```

Jarvis zaten çalışırken tekrar başlatırsan ikinci bir kopya başlamaz; mevcut Jarvis yeni bir pencerede açılır.

---

## 13. Sorun giderme

İlk adım her zaman: **`python -m jarvis doctor`**. Eksik paketleri ve ayarları listeler.

| Sorun | Çözüm |
|---|---|
| `python` komutu bulunamadı | Python kurulumunda "Add to PATH" işaretlenmemiş. Python'u yeniden kur ve kutuyu işaretle. Windows'ta `py` komutunu da deneyebilirsin. |
| `install.bat` hata verdi | Pencerede yazan hatayı oku. Genelde internet bağlantısı ya da eski bir Python sürümüdür. |
| Pencere açılmıyor | Ayarlar → Genel → Arayüz'den **Web** seç, ya da tarayıcında `http://127.0.0.1:8765` adresini aç. Linux'ta Python penceresi için GTK ya da Qt gerekir (`pip install pywebview[qt]`); yoksa Jarvis otomatik olarak tarayıcıda açılır. |
| Kısayola basınca hiçbir şey olmuyor | Jarvis klasöründe adres çubuğuna `cmd` yazıp Enter'a bas, açılan pencerede `.venv\Scripts\python -m jarvis` çalıştır; hata ekranda yazar. Ayrıntılar `%USERPROFILE%\.jarvis\jarvis.log` dosyasındadır. |
| Mikrofon çalışmıyor | Tarayıcıdaki kilit simgesinden mikrofona izin ver. Windows'ta **Ayarlar → Gizlilik → Mikrofon** izinlerini kontrol et. Python penceresinde olmuyorsa Arayüz'ü **Web** yap. |
| "Konuşma tanıma servisine ulaşılamadı" | Brave/Opera gibi tarayıcılarda yerleşik tanıma çalışmaz. Ayarlar → Ses → Konuşma tanıma: **Groq Whisper**. |
| Jarvis sesli konuşmuyor | 🔊 düğmesi kapalı olabilir. Ayarlar → Ses → **Sesi dene**. Seçtiğin servisin anahtarını kontrol et. |
| "API anahtarı geçersiz" | Anahtarı boşluksuz, eksiksiz kopyaladığından emin ol. Sol üstteki model menüsü → **API anahtarını değiştir**. |
| "İstek sınırına takıldı" | Ücretsiz katmanın dakikalık/günlük sınırı doldu. Biraz bekle ya da başka bir sağlayıcıya geç (Groq ↔ Gemini). |
| "Seçili model artık kullanılamıyor" | Model menüsünden başka bir model seç. Jarvis çoğu zaman bunu kendisi yapar. |
| Ollama / LM Studio bağlanmıyor | Uygulamanın açık olduğundan ve en az bir model yüklendiğinden emin ol. LM Studio'da sunucuyu **Start Server** ile başlat. |
| Telefon bağlanmıyor | Aynı Wi-Fi'da mısınız? Okul ve kafe ağları cihazların birbirini görmesini engelleyebilir; ev ağını ya da telefonun hotspot'unu dene. Windows güvenlik duvarı sorarsa **Özel ağ**'a izin ver. |
| Telefonda "yetkisiz" sayfası | Eski bir bağlantı kullanıyorsun. Bilgisayarda QR'ı yeniden okut. |
| Mail çalışmıyor | Normal şifren değil, **uygulama şifresi** girilmeli (bkz. [8](#8-mail-kurulumu)). |
| "Google oturumu yenilenemedi" | Ayarlar → Hesaplar → **Google ile bağlan**'a tekrar bas (bkz. [9](#9-google-takvim-kurulumu)). |
| Klavye/fare/ekran görüntüsü çalışmıyor | `pip install -r requirements-extra.txt`. macOS'ta **Sistem Ayarları → Gizlilik → Erişilebilirlik / Ekran Kaydı** izinlerini ver. |

Sorun çözülmediyse GitHub'da bir **issue** aç ve `python -m jarvis doctor` çıktısını ekle. API anahtarlarını asla paylaşma.

---

## 14. Geliştiriciler için

### Proje yapısı

```
jarvis/
├── __main__.py     komut satırı
├── server.py       FastAPI sunucusu, SSE olay akışı, masaüstü (HTTP) + telefon (HTTPS)
├── agent.py        konuşma döngüsü, araç seçimi, onaylar, kişilik
├── llm.py          8 sağlayıcı, akışlı cevap, model listesi ve yedek model
├── voice.py        ses (Edge, ElevenLabs, Fish, Gemini) ve konuşma tanıma
├── guard.py        erişim kontrolü
├── scheduler.py    hatırlatıcı zamanlayıcısı
├── missions.py     arka plan görevleri
├── telemetry.py    sistem ölçümleri
├── sentinel.py     kendiliğinden uyarılar
├── hologram.py     STL/OBJ okuma, ölçü ve hacim
├── plugins.py      kullanıcı eklentileri
├── desktop.py      pencere, masaüstü kısayolları
├── config.py · store.py · bus.py · net.py · paths.py
├── tools/          araçlar
└── web/            arayüz (HTML, CSS, JS modülleri)
```

### Eklenti yazmak

`~/.jarvis/plugins` klasörüne (Windows'ta `C:\Users\<adın>\.jarvis\plugins`) bir `.py` dosyası koy ve Jarvis'i yeniden başlat:

```python
import random

from jarvis.tools import integer, tool


@tool("roll_dice", "Zar atar.", sides=integer("Yüz sayısı (varsayılan 6)"))
def roll_dice(ctx, sides=6):
    return {"result": random.randint(1, max(2, int(sides or 6)))}
```

"Eklentilerimi listele" deyince yüklenenleri ve hataları söyler. Hatalı bir eklenti Jarvis'i durdurmaz. Eklentiler bilgisayarında tam yetkiyle çalışır; yalnızca güvendiğin dosyaları koy.

### Projenin içine yeni bir araç eklemek

`jarvis/tools/` içindeki uygun dosyaya bir fonksiyon yaz:

```python
from . import text, tool


@tool(
    "flip_coin",
    "Yazı tura atar.",
    summary=lambda a: a.get("call", ""),
    call=text("Kullanıcının tahmini: yazı ya da tura"),
)
def flip_coin(ctx, call=""):
    import random
    result = random.choice(["yazı", "tura"])
    return {"result": result, "won": call == result}
```

- `level="ask"` ya da `level="critical"` onay ister.
- `group="pc"` gibi bir grup, Groq/yerel modellerde aracın sadece ilgili konuşmalarda gönderilmesini sağlar.
- `ctx.cfg` ayarlara, `ctx.store` veritabanına, `ctx.confirm(...)` ek onaya erişir.

Yeni bir modül dosyası eklersen adını `jarvis/tools/__init__.py` içindeki `MODULES` listesine yaz.

### Testler

```bash
pip install -r requirements-dev.txt
pytest
```

---

<div align="center"><sub>İyi eğlenceler efendim.</sub></div>
