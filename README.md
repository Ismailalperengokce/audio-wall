# Audio Wall

Linux X11 masaüstünde seçtiğiniz monitörlerin kenarlarında müziğin ritmine göre dalgalanan ve Spotify / MPRIS albüm kapağı renklerini canlı olarak alan açık kaynak **GLSL kenar ışığı** uygulaması.

## Özellikler

- **Spotify API gerektirmez:** Doğrudan PipeWire / PulseAudio `.monitor` hattından düşük gecikmeli FFT analizi yapar.
- **Albüm kapağı renk uyumu:** `playerctl` (MPRIS) ile çalan şarkının kapağından canlı 3 ton çıkarır; siyah-beyaz kapaklarda varsayılan neon palete döner.
- **Görsel ayarlar penceresi (`Audio Wall Ayarları`):** Monitör seçimi, mod geçişi, kenar kalınlığı, renk paleti, ses hassasiyeti ve otomatik başlatma ayarları.
- **Çoklu monitör desteği:** Tüm bağlı monitörlerde veya yalnızca seçilen monitörlerde senkron çalışır.
- **Üç mod:** `desktop` (şeffaf duvar kağıdı), `overlay` (tıklama geçiren Ambilight), `window` (test penceresi).
- **Akıllı uyku modu:** Sessizlikte belirlenen süreden sonra kare hızını düşürür.

## Gereksinimler (Linux Mint / Ubuntu / Debian - X11)

- X11 oturumu ve açık pencere kompozisyonu
- Python 3.11+
- Sistem paketleri: `pulseaudio-utils`, `playerctl`, `python3-venv`, `python3-tk`, `libgl1`, `libglfw3`, `x11-utils`

## Kurulum

### Tek komutla kurulum (Önerilen)

```bash
chmod +x install.sh
./install.sh --autostart
```

### `.deb` paketi ile kurulum

Releases sayfasındaki `audio-wall_0.2.0_all.deb` dosyasını indirip çift tıklayabilir veya terminalde kurabilirsiniz (ilk kurulumda Python bağımlılıkları için internet bağlantısı gerekir):

```bash
sudo apt install ./audio-wall_0.2.0_all.deb
```

Kendi `.deb` paketinizi üretmek için:

```bash
./scripts/build_deb.sh
```

## Kullanım

Kurulumdan sonra **Uygulama Menüsü → Audio Wall** veya **Audio Wall Ayarları** üzerinden çalıştırabilirsiniz.

```bash
audio-wall                 # config.toml modunda başlatır
audio-wall --settings      # Görsel ayarlar penceresini açar
audio-wall --list-monitors # Algılanan monitörleri listeler
audio-wall --mode desktop  # Şeffaf duvar kağıdı modu
audio-wall --mode overlay  # Pencereler üstü Ambilight modu
audio-wall --mode window   # Test penceresi
audio-wall --status        # Çalışma durumunu gösterir
audio-wall --config        # config.toml dosyasını açar
audio-wall --stop          # Çalışan örneği durdurur
audio-wall --version       # Sürüm bilgisini gösterir
```

## Kaldırma

```bash
./uninstall.sh         # Ayar dosyasını koruyarak kaldırır
./uninstall.sh --purge # Ayar dosyalarıyla birlikte kaldırır
```

(`.deb` ile kurduysanız: `sudo apt remove audio-wall`)

## Lisans

[MIT](LICENSE) © 2026 Nuri Baran İbiş
