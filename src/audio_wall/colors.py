import colorsys
import io
import subprocess
import threading
import urllib.error
import urllib.parse
import urllib.request

import numpy as np
from PIL import Image

from .config import AppConfig

FALLBACK_PALETTE = [
    np.array([0.00, 0.90, 1.00], dtype=np.float32),
    np.array([1.00, 0.16, 0.52], dtype=np.float32),
    np.array([0.49, 0.30, 1.00], dtype=np.float32),
]


def hex_to_rgb(value: str) -> np.ndarray | None:
    cleaned = value.strip().lstrip("#")
    if len(cleaned) != 6:
        return None
    try:
        r = int(cleaned[0:2], 16) / 255.0
        g = int(cleaned[2:4], 16) / 255.0
        b = int(cleaned[4:6], 16) / 255.0
        return np.array([r, g, b], dtype=np.float32)
    except ValueError:
        return None


def parse_palette(hex_colors: list[str]) -> list[np.ndarray]:
    parsed = [col for h in hex_colors if (col := hex_to_rgb(h)) is not None]
    if not parsed:
        return [c.copy() for c in FALLBACK_PALETTE]
    while len(parsed) < 3:
        parsed.append(parsed[len(parsed) % len(parsed)].copy())
    return parsed[:3]


class ColorState:
    def __init__(self, initial_colors: list[np.ndarray]) -> None:
        self._lock = threading.Lock()
        self.colors = [c.copy() for c in initial_colors[:3]]

    def update(self, colors: list[np.ndarray]) -> None:
        if not colors:
            return
        with self._lock:
            self.colors = [c.astype(np.float32).copy() for c in colors[:3]]

    def read(self) -> list[np.ndarray]:
        with self._lock:
            return [c.copy() for c in self.colors]


def get_art_url(preferred_player: str = "spotify") -> str:
    players = [
        line.strip()
        for line in subprocess.check_output(["playerctl", "-l"], text=True, stderr=subprocess.DEVNULL).splitlines()
        if line.strip()
    ]
    if not players:
        raise RuntimeError("Aktif MPRIS oynatıcı yok.")
    pref = preferred_player.lower()
    target = next((p for p in players if pref in p.lower()), players[0])
    url = subprocess.check_output(
        ["playerctl", f"--player={target}", "metadata", "mpris:artUrl"],
        text=True,
        stderr=subprocess.DEVNULL,
    ).strip()
    if not url:
        raise RuntimeError("Kapak URL'si boş.")
    return url


def load_image(url: str) -> Image.Image:
    if url.startswith("file://"):
        path = urllib.parse.unquote(urllib.parse.urlparse(url).path)
        return Image.open(path)
    data = urllib.request.urlopen(url, timeout=5).read()
    return Image.open(io.BytesIO(data))


def build_vivid_palette(colors: list[np.ndarray]) -> list[np.ndarray]:
    hsv_list: list[tuple[float, float, float]] = []
    for col in colors:
        h, s, v = colorsys.rgb_to_hsv(float(col[0]), float(col[1]), float(col[2]))
        s = min(max(s * 1.25, 0.58), 1.0)
        v = max(v, 0.88)
        hsv_list.append((h, s, v))

    if len(hsv_list) == 1:
        h0, s0, v0 = hsv_list[0]
        hsv_list.append(((h0 + 0.10) % 1.0, s0, v0))
        hsv_list.append(((h0 - 0.10) % 1.0, s0, v0))
    elif len(hsv_list) == 2:
        h0, s0, v0 = hsv_list[0]
        hsv_list.append(((h0 + 0.14) % 1.0, s0, v0))

    return [np.array(colorsys.hsv_to_rgb(*hsv), dtype=np.float32) for hsv in hsv_list[:3]]


def extract_accent_colors(img: Image.Image, fallback_colors: list[np.ndarray], n_colors: int = 3) -> list[np.ndarray]:
    rgb = np.asarray(img.convert("RGB").resize((64, 64)), dtype=np.float32) / 255.0
    pixels = rgb.reshape(-1, 3)

    cmax = pixels.max(axis=1)
    cmin = pixels.min(axis=1)
    sat = np.where(cmax > 1e-5, (cmax - cmin) / np.maximum(cmax, 1e-5), 0.0)
    vivid = pixels[(cmax > 0.16) & (sat > 0.22)]

    if len(vivid) < 12:
        return [c.copy() for c in fallback_colors]

    quant = np.clip((vivid * 8).astype(np.int32), 0, 7)
    bin_ids = quant[:, 0] * 64 + quant[:, 1] * 8 + quant[:, 2]
    unique_ids, counts = np.unique(bin_ids, return_counts=True)

    candidates = []
    for idx in np.argsort(counts)[::-1][:30]:
        bid = unique_ids[idx]
        color = vivid[bin_ids == bid].mean(axis=0)
        s = (color.max() - color.min()) / max(float(color.max()), 1e-5)
        score = float(counts[idx]) * (0.35 + s)
        candidates.append((score, color))
    candidates.sort(key=lambda item: item[0], reverse=True)

    selected: list[np.ndarray] = []
    for _, color in candidates:
        if all(float(np.linalg.norm(color - prev)) > 0.22 for prev in selected):
            selected.append(color)
        if len(selected) == n_colors:
            break
    if not selected and candidates:
        selected.append(candidates[0][1])

    return build_vivid_palette(selected)


class ColorWorker:
    def __init__(
        self,
        state: ColorState,
        cfg: AppConfig,
        fallback_colors: list[np.ndarray],
        stop_event: threading.Event,
    ) -> None:
        self.state = state
        self.cfg = cfg
        self.fallback_colors = fallback_colors
        self.stop_event = stop_event
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        if self.cfg.use_album_colors:
            self._thread.start()

    def stop(self) -> None:
        if self._thread.is_alive():
            self._thread.join(timeout=1.0)

    def _run(self) -> None:
        last_url = ""
        while not self.stop_event.is_set():
            try:
                url = get_art_url(self.cfg.preferred_player)
                if url != last_url:
                    img = load_image(url)
                    colors = extract_accent_colors(img, self.fallback_colors, n_colors=3)
                    self.state.update(colors)
                    last_url = url
            except (subprocess.SubprocessError, RuntimeError, OSError, urllib.error.URLError, ValueError):
                pass
            self.stop_event.wait(self.cfg.color_poll_seconds)
