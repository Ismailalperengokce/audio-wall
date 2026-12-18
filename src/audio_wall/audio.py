import subprocess
import threading
import numpy as np

from .config import AppConfig


class AudioState:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.bass = 0.0
        self.mid = 0.0
        self.high = 0.0

    def update(self, bass: float, mid: float, high: float) -> None:
        with self._lock:
            self.bass = bass
            self.mid = mid
            self.high = high

    def read(self) -> tuple[float, float, float]:
        with self._lock:
            return self.bass, self.mid, self.high


def resolve_monitor_source(explicit_source: str = "") -> str:
    if explicit_source:
        return explicit_source
    sink = subprocess.check_output(["pactl", "get-default-sink"], text=True).strip()
    return f"{sink}.monitor"


class AudioWorker:
    def __init__(self, state: AudioState, cfg: AppConfig, stop_event: threading.Event) -> None:
        self.state = state
        self.cfg = cfg
        self.stop_event = stop_event
        self._proc_lock = threading.Lock()
        self._proc: subprocess.Popen | None = None
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        with self._proc_lock:
            proc = self._proc
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=1.0)
            except subprocess.TimeoutExpired:
                proc.kill()
        self._thread.join(timeout=1.5)

    def _run(self) -> None:
        rate = self.cfg.rate
        chunk = self.cfg.chunk
        window = np.hanning(chunk).astype(np.float32)
        win_norm = float(np.sum(window) / 2.0)
        freqs = np.fft.rfftfreq(chunk, d=1.0 / rate)

        bass_mask = (freqs >= 30) & (freqs <= 150)
        mid_mask = (freqs > 150) & (freqs <= 2000)
        high_mask = (freqs > 2000) & (freqs <= 12000)

        while not self.stop_event.is_set():
            proc = None
            try:
                source = resolve_monitor_source(self.cfg.sink_source)
                proc = subprocess.Popen(
                    [
                        "parec",
                        f"--device={source}",
                        "--format=s16le",
                        f"--rate={rate}",
                        "--channels=1",
                        "--latency-msec=20",
                    ],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                )
                with self._proc_lock:
                    self._proc = proc
                assert proc.stdout is not None

                byte_count = chunk * 2
                while not self.stop_event.is_set():
                    raw = proc.stdout.read(byte_count)
                    if len(raw) < byte_count:
                        break

                    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
                    spectrum = np.abs(np.fft.rfft(samples * window)) / win_norm

                    bass_raw = float(np.mean(spectrum[bass_mask]))
                    mid_raw = float(np.mean(spectrum[mid_mask]))
                    high_raw = float(np.mean(spectrum[high_mask]))

                    bass = min((bass_raw ** 0.5) * self.cfg.bass_gain, 1.0)
                    mid = min((mid_raw ** 0.5) * self.cfg.mid_gain, 1.0)
                    high = min((high_raw ** 0.5) * self.cfg.high_gain, 1.0)
                    self.state.update(bass, mid, high)
            except (subprocess.SubprocessError, OSError):
                self.state.update(0.0, 0.0, 0.0)
            finally:
                with self._proc_lock:
                    self._proc = None
                if proc is not None and proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=1.0)
                    except subprocess.TimeoutExpired:
                        proc.kill()

            if not self.stop_event.is_set():
                self.stop_event.wait(1.0)
