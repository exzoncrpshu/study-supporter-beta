# 📘 StudySupporter v4.1 (Mega Plan v3.1)

StudySupporter, öğrenme sürecini kolaylaştırmak için tasarlanmış estetik, hızlı ve asenkron çalışan yerel öncelikli (local-first) bir çeviri ve kelime defteri aracıdır. Bu dosya, projenin mevcut durumunu, sistem tasarımını ve yol haritasını tutmak üzere canlı olarak güncellenecektir.

---

## 🚀 Mevcut Sürüm ve Durum
- **Versiyon:** `4.1.0`
- **Tasarım Dili:** Premium 'Liquid Glass' Token Sistemi (iOS-Inspired)
- **Tema Motoru:** Qt Tabanlı Live-Refresh (6 Adet Değiştirilebilir Tema)
- **Bağımlılıklar:** `PySide6`, `pyperclip`, `pynput`, `deep-translator`
- **Telemetri & Gözlem:** Discord Webhook entegrasyonlu uçtan uca analiz.

---

## 🌟 Temel Özellikler (V4 Sürümü)
1. **Selection Engine v4.1:** Geliştirilmiş 'Intent Scoring' algoritmasıyla metin seçimi tespit edilir; yanlış pozitifler minimize edilir.
2. **Translation Engine:** Sıfır takılmalı (Thread-Safe) SQLite + Memory LRU Cache önbellekli, DictionaryAPI destekli güçlü arka uç.
3. **Akıllı Çeviri Balonu (FloatBtn):** Temaya duyarlı, animasyonlu sıvı hissiyatlı minimalist başlatıcı.
4. **ResultWin Popup:** Kopyala, Kaydet, Seslendir fonksiyonlarıyla donatılmış adaptif, animasyonlu "Daha Fazla Göster" özellikli çeviri paneli.
5. **Dashboard & Notebook:** Ses çalma destekli word kartları, ısı haritası ve streak arayüzü.

---

## 🛠 Planlanan Güncellemeler (Mega Plan v3.1 Roadmap)
> *Aşağıdaki tüm özellikler başarıyla entegre edilmiştir.*

- [x] **UI Polish:** QScrollArea arkaplan hatasının düzeltilmesi, butonlara glow-gradient eklenmesi.
- [x] **Gelişmiş Popup (ResultWin):** Arama sonuçlarının Google Çeviri tarzı numaralandırılması; "Daha Fazla Göster" animasyon kutusu.
- [x] **Altyapı:** Tema anlık önizleme, Discord webhook log sistemi, Github Gist sürüm checker (kaldırıldı, GitHub releases'a geçilecek).
- [x] **Senkronizasyon:** Hardcoded yazılmış İngilizce statik metinlerin `UILANG` üzerine geçirilmesi (Dinamik i18n Hot-Swap).
- [x] **Veri Kaybı / Hata Önleme:** Pano ashkron sıfırlanma engellemesi, IP/UUID vb patterlerin seçilmesini engelleyecek Parsing Regex filtresi, atomik dosya yazdırma servisi.

---

## 📝 Değişiklik Günlüğü (Changelog)
**2026-05-17 | v4.1.0 (Mega Plan v3.1 Tamamlandı)**
- `discord_logger.py` ile asenkron uçtan uca telemetri yapısı entegre edildi.
- Pano koruması eklendi; asenkron çeviri esnasında kopyalanan dış metinler korunuyor.
- `ResultWin` ve `NotebookWin` kart tasarımları modernize edildi; sesli telaffuz ve smooth expand animasyonları getirildi.
- Test kapsamı güçlendirildi; Seçim motoru jitter ve regex (UUID, Hex, vb.) testleri eklendi (17/17 PASS).
- LRU Memory Cache eklendi ve Lazy Loading optimizasyonlarıyla UI boot hızı iyileştirildi.

*Bu dosya sadece bilgilendirme amaçlıdır.*
