# Audio Wall

Linux X11 masaüstünde tüm bağlı monitörlerin kenarlarında müziğin ritmine göre dalgalanan ve Spotify / MPRIS albüm kapağı renklerini canlı olarak alan açık kaynak **GLSL kenar ışığı** uygulaması.

## Özellikler

- **Spotify API gerektirmez:** PipeWire / PulseAudio `.monitor` hattından düşük gecikmeli FFT analizi yapar.
- **Albüm kapağı renk uyumu:** `playerctl` (MPRIS) ile çalan şarkının kapağından canlı 3 renk çıkarır; siyah-beyaz kapaklarda varsayılan neon palete döner.
- **Çoklu monitör desteği:** Bağlı tüm monitörleri algılayıp senkron çalıştırır.
- **Üç mod:** `desktop` (şeffaf duvar kağıdı), `overlay` (tıklama geçiren Ambilight), `window` (test penceresi).
- **Akıllı uyku modu:** Sessizlikte belirlenen süreden sonra kare hızını düşürür.

## Kurulum

### Tek komutla kurulum (Önerilen)

```bash
chmod +x install.sh
./install.sh --autostart
```

### `.deb` paketi ile kurulum

```bash
sudo apt install ./audio-wall_0.1.0_all.deb
```

Kendi `.deb` paketinizi üretmek için:

```bash
./scripts/build_deb.sh
```

## Kullanım

```bash
audio-wall                 # config.toml modunda başlatır
audio-wall --mode desktop  # Şeffaf duvar kağıdı modu
audio-wall --mode overlay  # Pencereler üstü Ambilight modu
audio-wall --mode window   # Test penceresi
audio-wall --status        # Çalışma durumunu gösterir
audio-wall --config        # Ayar dosyasını açar
audio-wall --stop          # Çalışan örneği durdurur
```

## Yapılandırma

İlk çalıştırmada `~/.config/audio-wall/config.toml` dosyası otomatik oluşturulur. Örnek şablon için `config.example.toml` dosyasına bakın.

## Kaldırma

```bash
./uninstall.sh         # Ayar dosyasını koruyarak kaldırır
./uninstall.sh --purge # Ayar dosyalarıyla birlikte kaldırır
```

## Lisans

[MIT](LICENSE) © 2026 Nuri Baran İbiş
