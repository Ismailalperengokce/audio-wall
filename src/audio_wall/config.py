import json
import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

VALID_MODES = ("desktop", "overlay", "window")

DEFAULT_CONFIG_TOML = """[general]
mode = "desktop"          # "desktop" | "overlay" | "window"
opaque = false            # true yapılırsa şeffaflık yerine koyu arka plan kullanılır
monitors = "all"          # "all" veya monitör indeks listesi, örn: [0, 1]

[audio]
rate = 44100
chunk = 1024
sink_source = ""          # Boş bırakılırsa varsayılan ses çıkışının .monitor kaynağı seçilir
bass_gain = 2.2
mid_gain = 4.6
high_gain = 8.0
attack_tau = 0.035        # Vuruşta yükselme süresi (saniye)
release_tau = 0.22        # Sessizlikte sönümleme süresi (saniye)
silence_threshold = 0.02  # Akıllı uyku eşiği
idle_after_seconds = 3.0  # Sessizlikten kaç saniye sonra düşük FPS'e geçilsin
idle_fps = 8              # Uyku modunda saniyedeki kare sayısı

[colors]
use_album_colors = true
preferred_player = "spotify"
poll_seconds = 2.0
lerp_tau = 0.9            # Şarkı değişiminde renk geçiş süresi (saniye)
default_palette = ["#00e6ff", "#ff2985", "#7d4dff"]

[visual]
edge_base_width = 0.045
edge_bass_width = 0.16
glow_intensity = 1.0
"""


@dataclass
class AppConfig:
    mode: str = "desktop"
    opaque: bool = False
    monitors: str | list[int] = "all"

    rate: int = 44100
    chunk: int = 1024
    sink_source: str = ""
    bass_gain: float = 2.2
    mid_gain: float = 4.6
    high_gain: float = 8.0
    attack_tau: float = 0.035
    release_tau: float = 0.22
    silence_threshold: float = 0.02
    idle_after_seconds: float = 3.0
    idle_fps: int = 8

    use_album_colors: bool = True
    preferred_player: str = "spotify"
    color_poll_seconds: float = 2.0
    color_lerp_tau: float = 0.9
    default_palette: list[str] = field(default_factory=lambda: ["#00e6ff", "#ff2985", "#7d4dff"])

    edge_base_width: float = 0.045
    edge_bass_width: float = 0.16
    glow_intensity: float = 1.0


def _toml_str(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def _toml_bool(value: bool) -> str:
    return "true" if value else "false"


def get_config_path() -> Path:
    base = Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config"))
    return base / "audio-wall" / "config.toml"


def ensure_default_config() -> Path:
    path = get_config_path()
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(DEFAULT_CONFIG_TOML, encoding="utf-8")
    return path


def load_config() -> AppConfig:
    path = ensure_default_config()
    cfg = AppConfig()
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        print(f"Uyarı: {path} okunamadı ({exc}); varsayılan ayarlar kullanılıyor.")
        return cfg

    general = data.get("general", {})
    if isinstance(general, dict):
        mode = str(general.get("mode", cfg.mode)).lower()
        if mode in VALID_MODES:
            cfg.mode = mode
        cfg.opaque = bool(general.get("opaque", cfg.opaque))
        monitors = general.get("monitors", cfg.monitors)
        if isinstance(monitors, list):
            parsed = [int(i) for i in monitors if isinstance(i, int) and i >= 0]
            cfg.monitors = parsed if parsed else "all"
        else:
            cfg.monitors = "all"

    audio = data.get("audio", {})
    if isinstance(audio, dict):
        cfg.rate = max(int(audio.get("rate", cfg.rate)), 8000)
        cfg.chunk = max(int(audio.get("chunk", cfg.chunk)), 256)
        cfg.sink_source = str(audio.get("sink_source", cfg.sink_source)).strip()
        cfg.bass_gain = max(float(audio.get("bass_gain", cfg.bass_gain)), 0.0)
        cfg.mid_gain = max(float(audio.get("mid_gain", cfg.mid_gain)), 0.0)
        cfg.high_gain = max(float(audio.get("high_gain", cfg.high_gain)), 0.0)
        cfg.attack_tau = max(float(audio.get("attack_tau", cfg.attack_tau)), 0.001)
        cfg.release_tau = max(float(audio.get("release_tau", cfg.release_tau)), 0.001)
        cfg.silence_threshold = max(float(audio.get("silence_threshold", cfg.silence_threshold)), 0.0)
        cfg.idle_after_seconds = max(float(audio.get("idle_after_seconds", cfg.idle_after_seconds)), 0.1)
        cfg.idle_fps = max(int(audio.get("idle_fps", cfg.idle_fps)), 1)

    colors = data.get("colors", {})
    if isinstance(colors, dict):
        cfg.use_album_colors = bool(colors.get("use_album_colors", cfg.use_album_colors))
        cfg.preferred_player = str(colors.get("preferred_player", cfg.preferred_player)).strip() or "spotify"
        cfg.color_poll_seconds = max(float(colors.get("poll_seconds", cfg.color_poll_seconds)), 0.5)
        cfg.color_lerp_tau = max(float(colors.get("lerp_tau", cfg.color_lerp_tau)), 0.05)
        palette = colors.get("default_palette", cfg.default_palette)
        if isinstance(palette, list) and all(isinstance(x, str) for x in palette) and palette:
            cfg.default_palette = palette

    visual = data.get("visual", {})
    if isinstance(visual, dict):
        cfg.edge_base_width = max(float(visual.get("edge_base_width", cfg.edge_base_width)), 0.005)
        cfg.edge_bass_width = max(float(visual.get("edge_bass_width", cfg.edge_bass_width)), 0.0)
        cfg.glow_intensity = max(float(visual.get("glow_intensity", cfg.glow_intensity)), 0.1)

    return cfg


def save_config(cfg: AppConfig) -> Path:
    path = get_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    mode = cfg.mode if cfg.mode in VALID_MODES else "desktop"
    if isinstance(cfg.monitors, list) and cfg.monitors:
        cleaned = sorted({int(i) for i in cfg.monitors if int(i) >= 0})
        monitors_val = "[" + ", ".join(str(i) for i in cleaned) + "]"
    else:
        monitors_val = _toml_str("all")

    palette = [c.strip() for c in cfg.default_palette if c.strip()][:3]
    if not palette:
        palette = ["#00e6ff", "#ff2985", "#7d4dff"]
    while len(palette) < 3:
        palette.append(palette[0])
    palette_val = "[" + ", ".join(_toml_str(c) for c in palette) + "]"

    content = f"""[general]
mode = {_toml_str(mode)}
opaque = {_toml_bool(cfg.opaque)}
monitors = {monitors_val}

[audio]
rate = {max(int(cfg.rate), 8000)}
chunk = {max(int(cfg.chunk), 256)}
sink_source = {_toml_str(cfg.sink_source.strip())}
bass_gain = {round(max(float(cfg.bass_gain), 0.0), 3)}
mid_gain = {round(max(float(cfg.mid_gain), 0.0), 3)}
high_gain = {round(max(float(cfg.high_gain), 0.0), 3)}
attack_tau = {round(max(float(cfg.attack_tau), 0.001), 3)}
release_tau = {round(max(float(cfg.release_tau), 0.001), 3)}
silence_threshold = {round(max(float(cfg.silence_threshold), 0.0), 3)}
idle_after_seconds = {round(max(float(cfg.idle_after_seconds), 0.1), 2)}
idle_fps = {max(int(cfg.idle_fps), 1)}

[colors]
use_album_colors = {_toml_bool(cfg.use_album_colors)}
preferred_player = {_toml_str(cfg.preferred_player.strip() or "spotify")}
poll_seconds = {round(max(float(cfg.color_poll_seconds), 0.5), 2)}
lerp_tau = {round(max(float(cfg.color_lerp_tau), 0.05), 2)}
default_palette = {palette_val}

[visual]
edge_base_width = {round(max(float(cfg.edge_base_width), 0.005), 3)}
edge_bass_width = {round(max(float(cfg.edge_bass_width), 0.0), 3)}
glow_intensity = {round(max(float(cfg.glow_intensity), 0.1), 2)}
"""
    path.write_text(content, encoding="utf-8")
    return path
