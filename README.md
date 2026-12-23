<div align="center">

<img src="docs/banner-tr.jpg" alt="JARVIS: açık kaynak kişisel yapay zekâ asistanı" width="100%">

**Türkçe** · [English](README.en.md)

[![Lisans: MIT](https://img.shields.io/badge/lisans-MIT-5ee7ff.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-5ee7ff.svg)
![Windows · macOS · Linux](https://img.shields.io/badge/platform-Windows%20%C2%B7%20macOS%20%C2%B7%20Linux-5ee7ff.svg)
![Ücretsiz modellerle çalışır](https://img.shields.io/badge/%C3%BCcretsiz-Gemini%20%C2%B7%20Groq-46f0a0.svg)

[Kurulum](#-iki-dakikada-kurulum) · [Kullanım Kılavuzu](docs/KULLANIM_KILAVUZU.md) · [Özellikler](#-neler-yapabiliyor) · [SSS](#-sık-sorulanlar)

</div>

---

## Hatırlıyor musun?

Küçükken Iron Man'i ilk izlediğin anı hatırlıyor musun?

Zırh, uçan botlar, patlamalar… hepsi güzeldi. Ama bir şey vardı ki asıl aklında kalan oydu: Tony Stark atölyesine girdiğinde onu karşılayan o sakin ses. Daha o bir şey demeden ışıkları açan, hava durumunu bilen, mailleri okuyan, en zor hesabı bir saniyede yapan ve araya bir de iğneleyici bir şaka sıkıştıran o ses.

**JARVIS.**

O sahneyi izlerken içinden geçen şeyi biliyoruz, çünkü hepimizin içinden geçti:

> *"Keşke benim de böyle bir şeyim olsa."*

Yıllarca bu bir film sahnesi olarak kaldı. Bugün değil.

Bu proje, o sahneyi kendi bilgisayarına taşıman için var. Mikrofona "Jarvis" diyorsun; ekrandaki ark reaktör yeşile dönüp seni dinliyor. Sorduğun anda düşünmeye başlıyor; küre sararıp içine çöküyor. Sonra cevap veriyor, sesli, kibar ve gerektiğinde biraz da esprili:

> **Sen:** Jarvis, yarın sabah sekizde matematik sınavım var, bir de bu akşam annemi aramam lazım.
>
> **Jarvis:** Hatırlatıcılar kuruldu efendim. Saat yedi buçukta annenizi, sabah yedide de sınavınızı hatırlatacağım. Bu arada saat gece yarısını geçti; uyku da bir tür sistem bakımıdır, hatırlatmak isterim.

Ödevini anlatıyor. Ekranındaki satranç pozisyonuna bakıp mat hamlesini arıyor. Mailini yazıyor ama sen onaylamadan göndermiyor. Takvimine etkinlik ekliyor, haberleri özetliyor, istediğin uygulamayı açıyor, kod yazıyor, hatta bir programın ya da sitenin nasıl yapıldığını söküp inceliyor.

Kapalı bir şirketin uygulaması değil, aylık abonelik de istemiyor. **Açık kaynak**, **ücretsiz modellerle çalışıyor** ve bütün verin **kendi bilgisayarında** kalıyor. Bilgisayarındaki Jarvis'e telefonundan da QR kodla bağlanabiliyorsun.

Çocukken izlediğin o sahne artık kendi masanda.

<div align="center">
<img src="docs/screenshots/atolye.jpg" alt="Jarvis atölye görünümü" width="100%">
</div>

---

## ✦ Neler yapabiliyor

| | |
|---|---|
| 🎙️ **Sesle konuş** | Mikrofona bas ya da sürekli dinleme modunda "Jarvis…" diye seslen. Cevaplar Microsoft Edge (ücretsiz), ElevenLabs, Fish Audio veya Gemini sesiyle okunur. |
| ⚡ **Canlı ses modu** | Gemini Live ile telefon görüşmesi gibi konuş: cevap anında gelir, Jarvis konuşurken sözünü kesebilirsin. Araçların hepsi bu modda da çalışır. |
| 👁️ **Ekranına bakar** | "Ekranıma bak, tek hamlede mat var mı?", "Şu soruyu çözmeme yardım et", "Bu hata ne demek?" |
| 📚 **Okul arkadaşın** | Ders programını hatırlar, sınava göre çalışma planı ve takvim dosyası çıkarır, konuyu öğretmen gibi anlatır, ödevi Word belgesi olarak hazırlar, PDF okur. Telefonla çektiğin ödev fotoğrafını gönderebilirsin. |
| ⏰ **Günlük hayat** | Tekrarlayan hatırlatıcılar, zamanlayıcı, pomodoro, yapılacaklar listesi, notlar, harcama takibi ve "günaydın" deyince günün özeti. Seni tanır, söylediklerini unutmaz. |
| 🌐 **İnternet** | Arama yapar, sayfa okur, Vikipedi'ye bakar, döviz çevirir, hava durumunu ve güncel haberleri getirir. |
| 📧 **Mail** | Gelen kutunu okur, arar, maile yanıt yazar. Hiçbir mail **sen onaylamadan** gitmez. |
| 📅 **Google Takvim** | Etkinlik ekler, listeler, siler. |
| 🖥️ **Bilgisayar kontrolü** | Uygulama ve site açar/kapatır, sesi ayarlar, müziği durdurur, ekran görüntüsü alır, bilgisayarı kilitler ya da kapatır. |
| 💻 **Kod yazar** | Tek dosya ya da çok dosyalı proje yazar, Python çalıştırır, (onayınla) terminal komutu çalıştırır, yazdığı programa masaüstü kısayolu koyar. |
| 🔍 **Reverse engineer anything** | Bir exe, dll, apk, jar, pyc, veritabanı dosyasını, bir proje klasörünü ya da bir web sitesini söküp inceler: hangi teknolojiyle yapılmış, hangi API'leri kullanıyor, hangi renkler ve fontlar var… İstersen benzerini sıfırdan yazar. |
| 🛠️ **Arka planda çalışır** | "Bana grafikli bir bütçe uygulaması yap" de, işine dön. Jarvis arkada araştırır, yazar, dener; adımları ve yazdığı kodu canlı izlersin, bitince haber verir. |
| 🎬 **Protokoller** | "Gece protokolü" deyince sırayla hepsini yapar. Kendi protokolünü sesle kurabilirsin: "Sinema protokolü oluştur: sesi 60 yap, Netflix'i aç." |
| 📈 **Piyasalar** | Dolar, euro, gram altın, BIST 100, hisseler ve kripto. |
| 🧩 **Eklentiler** | Bir `.py` dosyasını `~/.jarvis/plugins` klasörüne bırak, Jarvis yeni bir yetenek kazansın. |
| 📱 **Telefonunda da** | Telefon simgesine bas, QR kodu okut. Aynı Jarvis, mikrofonuyla birlikte telefonunda çalışır. |

### Beynini sen seç

| Ücretsiz | Ücretli | Yerel (internetsiz) |
|---|---|---|
| **Google Gemini** (önerilen) · **Groq** | **ChatGPT** · **Claude** · **Grok** · **RouteLLM** | **Ollama** · **LM Studio** |

Sol üst köşeden istediğin an değiştirebilirsin. Jarvis sağlayıcının o an sunduğu modelleri kendisi listeler. Seçtiğin model kaldırılırsa çalışan başka bir modele kendiliğinden geçer.

---

## ✦ Atölye

Jarvis geniş ekranda atölye görünümüyle açılır: ortada ark reaktör, iki yanında dört cam panel. **"Jarvis, uyan"** de; paneller yerine otursun, sistem durumunu söylesin.

| Panel | Ne gösterir |
|---|---|
| **01 Sistemler** | İşlemci, bellek, disk, pil, ağ grafiği, en çok bellek kullanan programlar |
| **02 Görevler** | Arka planda yürüyen işler, adımları ve o an yazılan kod; protokol düğmeleri |
| **03 Gündem** | Saat, sıradaki hatırlatıcı, dersler, yapılacaklar, piyasalar |
| **04 Hologram** | Robot kol, drone, türbin ya da **kendi STL/OBJ dosyan** |

<div align="center">
<img src="docs/screenshots/hologram-stl.jpg" alt="STL dosyasının hologramı" width="100%">
</div>

- **3B yazıcın mı var?** STL dosyanı pencereye sürükle: hologramını çevir, ölçüsünü, hacmini ve tahmini filament ağırlığını gör.
- **Robot kol mu yapıyorsun?** Hologramdaki kol fareni takip eder ve her eklemin servo açısını gösterir. Açılara tıkla, Arduino satırı olarak kopyalansın.
- **İkinci monitörün mü var?** Panelin üstündeki ⧉ ile onu ayrı pencerede aç, diğer ekrana taşı.
- Sadelik istersen sağ üstteki küp simgesi yalnızca küreli görünüme geçirir. Telefonda zaten sade görünüm açılır.

---

## ✦ Ark reaktör

Ortadaki küre Jarvis'in o an ne yaptığını gösterir:

<table>
<tr>
<td align="center"><img src="docs/screenshots/ana-ekran.jpg" width="100%"><br><b>Mavi</b>: hazır</td>
<td align="center"><img src="docs/screenshots/dinlerken.jpg" width="100%"><br><b>Yeşil</b>: seni dinliyor, sesine göre parça parça yeşillenir</td>
</tr>
<tr>
<td align="center"><img src="docs/screenshots/dusunurken.jpg" width="100%"><br><b>Sarı</b>: düşünüyor, içine doğru çöker</td>
<td align="center"><img src="docs/screenshots/parcacik-kure.jpg" width="100%"><br>İstersen <b>parçacık küre</b> görünümü</td>
</tr>
</table>

Konuşurken küre, sesin frekanslarına göre nabız gibi atar. Ekranın iki yanındaki HUD panellerinde saat, sıradaki hatırlatıcı, bugünün yapılacakları, sistem durumu ve son konuşmalar görünür.

<div align="center">
<img src="docs/screenshots/telefon.jpg" width="230" alt="Telefon görünümü">
&nbsp;&nbsp;
<img src="docs/screenshots/telefon-qr.jpg" width="560" alt="Telefonu QR ile bağlama">
</div>

---

## ✦ İki dakikada kurulum

Gereken tek şey **Python 3.10 veya üstü** ([python.org](https://www.python.org/downloads/)). Windows'ta kurarken **"Add Python to PATH"** kutusunu işaretlemeyi unutma.

### Windows

1. Bu sayfada yeşil **Code** düğmesine bas, **Download ZIP** ile indir ve bir klasöre çıkar.
2. **`install.bat`** dosyasına çift tıkla. Gerekenleri kurar ve masaüstüne **Jarvis** kısayolu koyar.
3. Masaüstündeki **Jarvis**'e çift tıkla.

### macOS / Linux

```bash
git clone https://github.com/MehmetTheDev/Jarvis.git
cd Jarvis
bash install.sh
bash start.sh
```

### İlk açılış

1. Bir yapay zekâ seç. En kolayı **Google Gemini**: [aistudio.google.com/apikey](https://aistudio.google.com/apikey) adresinden ücretsiz bir anahtar al ve yapıştır.
2. Mikrofon simgesine bas (ya da **Ctrl + Boşluk**) ve konuş.

Hepsi bu. Her şeyin ayrıntısı **[Kullanım Kılavuzu](docs/KULLANIM_KILAVUZU.md)**'nda.

---

## ✦ Ona şunları söyleyebilirsin

```
"Günaydın Jarvis"                                  → günün özeti: hava, ders, hatırlatıcı, haber
"Yarın 15:00'te dişçi randevumu takvime ekle"
"Her hafta içi 07:30'da beni uyandır"
"Pazartesi 8:30-9:10 matematik, 9:20-10:00 fizik… bunu ders programıma kaydet"
"Cuma günü fizik sınavım var, bana 4 günlük çalışma planı çıkar"
"Türev konusunu bir örnekle anlat, sonra Word belgesi olarak kaydet"
"Ekranıma bak, tek hamlede mat var mı?"
"Ekrandaki soruyu çözmeme yardım et"
"Son gelen maillerimi oku"  ·  "Ahmet'e yarın gelemeyeceğimi yazan bir mail hazırla"
"Spotify'ı aç"  ·  "Sesi yüzde 30 yap"  ·  "YouTube'da lo-fi müzik aç"
"Bana basit bir yılan oyunu yaz ve masaüstüne kısayol koy"
"Şu siteyi incele, nasıl yapılmış?"  ·  "İndirilenler'deki bu apk ne yapıyor?"
"Unutma, en sevdiğim renk lacivert"
"25 dakikalık 4 turluk pomodoro başlat"
"Jarvis, uyan"  ·  "Gece protokolü"  ·  "Gram altın ne kadar?"
"Arka planda bana bir hesap makinesi uygulaması yap"  ·  "İndirilenler'deki kol.stl'nin hologramını göster"
```

---

## ✦ Gizlilik

- Ayarların, anahtarların, sohbet geçmişin ve Jarvis'in senin hakkında hatırladıkları **yalnızca senin bilgisayarında** (`~/.jarvis`) durur. Mesajların sadece seçtiğin yapay zekâ sağlayıcısına gider.
- Mail gönderme, dosya silme, komut çalıştırma ve bilgisayarı kapatma **her zaman onay ister**.
- Telefon bağlantısı yalnızca yerel ağında, şifreli (HTTPS) çalışır ve QR koddaki gizli anahtar olmadan kimse bağlanamaz. Tek tuşla tüm eski bağlantıları iptal edebilirsin.

---

## ✦ Sık sorulanlar

<details><summary><b>Gerçekten ücretsiz mi?</b></summary>

Evet. Jarvis'in kendisi ücretsiz ve açık kaynak. Gemini ve Groq'un ücretsiz katmanları günlük kullanım için yeterli, Edge sesi de ücretsiz. Para ödemen gereken tek durum ChatGPT, Claude gibi ücretli bir model ya da ElevenLabs gibi ücretli bir ses seçmen.
</details>

<details><summary><b>Bilgisayarım güçlü değil, çalışır mı?</b></summary>

Evet. Gemini/Groq kullanıyorsan asıl iş internette yapılır, Jarvis çok az kaynak harcar. Sadece Ollama/LM Studio ile yerel model çalıştırmak için güçlü bir bilgisayar (tercihen ekran kartı) gerekir.
</details>

<details><summary><b>Mikrofon çalışmıyor.</b></summary>

Adres çubuğundaki kilit simgesinden mikrofon izni ver. Python penceresinde sorun yaşarsan Ayarlar → Genel → Arayüz'den **Web (tarayıcı)** seçeneğine geç. Brave/Opera gibi tarayıcılarda Ayarlar → Ses'ten **Groq Whisper** konuşma tanımayı seç.
</details>

<details><summary><b>Telefon bağlanmıyor.</b></summary>

Telefon ve bilgisayar aynı Wi-Fi'da olmalı. Windows güvenlik duvarı izin sorarsa **Özel ağlar**'a izin ver. Telefonda "Bağlantı gizli değil" uyarısı çıkarsa **Gelişmiş → Devam et**'e bas; sertifika Jarvis'in kendisine ait.
</details>

Daha fazlası **[Kullanım Kılavuzu → Sorun giderme](docs/KULLANIM_KILAVUZU.md#13-sorun-giderme)** bölümünde.

---

## ✦ Katkı

Hata bulduysan ya da bir fikrin varsa [issue aç](../../issues). Yeni bir yetenek eklemek çok kolay: bir fonksiyon yazıp `@tool(...)` ile işaretlemen ve dosyayı `~/.jarvis/plugins` klasörüne koyman yeterli. Ayrıntılar [CONTRIBUTING.md](CONTRIBUTING.md)'de.

Projeyi beğendiysen sağ üstten bir ⭐ bırakman bir sonraki özelliği daha hızlı getirir.

---

<sub>Bu proje bağımsız bir hayran projesidir; Marvel, Disney veya Iron Man filmlerinin hak sahipleriyle hiçbir bağlantısı yoktur. "JARVIS" adı filmdeki karaktere duyulan sevgiden gelir. Lisans: [MIT](LICENSE). Copyright © 2026 MehmetTheDev.</sub>
