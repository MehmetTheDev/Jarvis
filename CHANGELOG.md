# Değişiklikler · Changelog

## 2.0.0

**Atölye · Workshop**

- Yeni atölye görünümü: ark reaktörün iki yanında dört cam panel (Sistemler, Görevler, Gündem, Hologram). "Jarvis, uyan" deyince paneller yerine oturur. Eski görünüm "Sade" adıyla duruyor.
- Her panel büyütülebilir ya da ikinci monitör için ayrı pencerede açılabilir
- Hologram: robot kol (fareyi takip eder, servo açılarını gösterir), drone, türbin ve kendi STL/OBJ dosyaların (ölçü, hacim, tahmini filament)

**Motor · Engine**

- Arka plan görevleri: uzun işler arkada yürür, sen konuşmaya devam edersin; adımlar ve yazılan kod canlı görünür
- Protokoller: tek cümleyle çalışan adım dizileri ("gece protokolü"), kendi protokolünü sesle oluşturma
- Eklentiler: `~/.jarvis/plugins` klasörüne bırakılan `.py` dosyaları kendiliğinden araç olur
- Nöbetçi: pil, disk, bellek ve işlemci için kendiliğinden uyarı
- Piyasalar: döviz, gram altın, BIST, hisse, kripto
- 77 araç

New workshop view with glass panels, holograms (including your own STL/OBJ files) and detachable panels; background missions, protocols, drop-in plugins, sentinel alerts and markets.

## 1.0.0

İlk sürüm · First release

- 8 yapay zekâ sağlayıcısı (Gemini, Groq, ChatGPT, Claude, Grok, RouteLLM, Ollama, LM Studio), akışlı cevaplar ve otomatik yedek model
- Sesli konuşma: Edge, ElevenLabs, Fish Audio, Gemini sesleri; tarayıcı ve Whisper konuşma tanıma; uyandırma kelimesi
- Ark reaktör ve parçacık küre arayüzü, HUD panelleri, Python penceresi veya web arayüzü
- QR kodla telefon bağlantısı
- Gemini Live ile canlı ses modu: anında cevap, söz kesme, araçların hepsi çalışır
- 67 araç: internet, haberler, hava, mail, Google Takvim, bilgisayar kontrolü, ekrana bakma, okul ve çalışma planı, belgeler, hatırlatıcılar, kod ve reverse engineering
- Türkçe ve İngilizce
