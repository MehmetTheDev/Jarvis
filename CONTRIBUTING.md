# Katkıda bulunmak · Contributing

**Türkçe**

Jarvis'e katkı vermek istediğin için teşekkürler!

1. Projeyi fork'la ve yeni bir dal aç: `git checkout -b yeni-ozellik`
2. Geliştirme ortamını kur: `pip install -r requirements-dev.txt`
3. Değişikliğini yap. Yeni bir yetenek eklemek için [Kullanım Kılavuzu → Geliştiriciler için](docs/KULLANIM_KILAVUZU.md#14-geliştiriciler-için) bölümüne bak.
4. Testleri çalıştır: `pytest` ve `python -m pyflakes jarvis tests`
5. Pull request aç; ne değiştiğini ve nasıl denediğini kısaca yaz.

Gönderdiğin katkılar projenin lisansı olan MIT altında yayınlanır.

Kod stili: açıklayıcı isimler, kısa fonksiyonlar, kod içinde yorum satırı yerine okunabilir kod. Arayüz metinleri `jarvis/web/js/i18n.js` dosyasında hem Türkçe hem İngilizce olmalı.

**English**

Thanks for helping out!

1. Fork the repo and create a branch: `git checkout -b my-feature`
2. Set up: `pip install -r requirements-dev.txt`
3. Make your change. To add a skill, see [User Guide → For developers](docs/USER_GUIDE.md#14-for-developers).
4. Run `pytest` and `python -m pyflakes jarvis tests`
5. Open a pull request describing what changed and how you tested it.

Contributions are released under the project's MIT license.

Style: descriptive names, small functions, readable code instead of inline comments. UI strings live in `jarvis/web/js/i18n.js` and need both Turkish and English.
