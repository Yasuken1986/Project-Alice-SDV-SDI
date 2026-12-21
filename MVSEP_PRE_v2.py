#!/usr/bin/env python3
# -*- coding: utf-8 -*-

r"""
MVSEP PREPARATION OPTIMIZER v2.0.3
==================================
Preprocesador forense de audio para preparación de archivos destinados a MVSEP.

Reescritura completa y validada de `mvsep_prep.py` v1.0.0. El archivo original
NUNCA es modificado por este programa, y tampoco se sobrescribe a sí mismo.

Diseño en tres módulos lógicos independientes (conviven en este único archivo
para que la instalación en Termux sea trivial):

  1. FORENSIC_ANALYZER      -> clase `ForensicAnalyzer` (+ primitivas de medición)
                               Análisis de sólo lectura, por bloques, float64.
  2. DECISION_ENGINE        -> clase `DecisionEngine`
                               Plan determinista, intervención cero por defecto.
  3. PROCESSOR_AND_AUDITOR  -> clase `ProcessorAndAuditor`
                               DSP en float64, exportación, auditoría final.

Clases de soporte (no procesan audio por sí mismas):
  - `GenreContextHelper`  : contexto de género / era / carácter sónico (opcional).
  - `ReportBuilder`       : informe JSON (RFC 8259) y TXT ([A]..[J]).
  - `BatchOrchestrator`   : pipeline por archivo + lote.
  - `CLI`                 : interfaz interactiva (idéntica al v1.0.0).

Cambios respecto de v1.0.0 (todos documentados en el informe de validación):
  - Eliminada por completo la "Golden Zone" (nunca se sube el nivel).
  - Eliminado el HPF de 1 Hz `sosfiltfilt`; el DC se analiza por ventanas y,
    sólo si se demuestra constante y significativo, se resta la media en
    float64 sobre los canales afectados.
  - True Peak por bloques con banco polifásico de 16x / 48 taps/rama
    (Kaiser beta=10) en float64, validado contra un medidor de referencia 64x.
  - Análisis por bloques con memoria acotada; nunca se materializa la señal
    completa ni un buffer sobremuestreado de la pista entera.
  - Análisis independiente de L, R, estéreo combinado, Mid y Side.
  - Copia bit-exacta (SHA-256 origen == destino) cuando procede.
  - Profundidad nativa preservada cuando procede; TPDF al cuantizar a PCM entero tras SRC o reducir bits.
  - SRC: soxr VHQ -> sox rate -v -> ffmpeg soxr -> SciPy Kaiser validado.
  - Techo operativo 98.000.000 bytes decimales, medido empíricamente.
  - JSON estricto (RFC 8259): nunca NaN/Infinity, siempre null.
  - Nombres de salida sin colisiones infinitas y sin sobrescrituras.

Cambios de la RONDA 1 de auditoría (P1, P2, P5, P6, P7, P8):
  - P1: SoX recibe 'rate -v 44100' explícito; verificación post-SRC de
    sample rate y canales en los 3 motores; aborto si no coinciden.
  - P2: build_resample_bank() ya no pone un delta en la fase 0; todas
    las fases aplican el filtro antialias completo (elimina aliasing
    en 1/up de las muestras de salida del fallback SciPy).
  - P5: execute() aborta con VALIDATION_FAILED si frame_ok es False.
  - P6: techo operativo actualizado a 100,000,000 bytes (declarado
    por Will para su flujo MVSEP).
  - P7: processor_stream_resample incluye 'frame_ok' en su reporte.
  - P8: _stream_export verifica que el intermedio esté a 44100 Hz
    cuando viene de un SRC y aborta la exportación si no lo está.

Dependencias obligatorias : numpy, soundfile, scipy
Dependencias opcionales   : soxr (preferido para SRC), pyloudnorm (no usado:
                            la sonoridad BS.1770-4 se calcula internamente)
Binarios opcionales       : sox (rate -v), ffmpeg (soxr), metaflac (tags FLAC)

Instalación en Termux:
    pkg install python numpy python-scipy sox flac ffmpeg
    pip install soundfile soxr
"""

import os
import sys
import json
import math
import copy
import hashlib
import shutil
import struct
import subprocess
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# --- Carga obligatoria de módulos ---------------------------------------------
try:
    import numpy as np
except ImportError:  # pragma: no cover
    print("ERROR CRÍTICO: NumPy requerido. Instala con: pip install numpy")
    sys.exit(1)

try:
    import soundfile as sf
except ImportError:  # pragma: no cover
    print("ERROR CRÍTICO: SoundFile requerido. Instala con: pip install soundfile")
    sys.exit(1)

try:
    from scipy import signal
except ImportError:  # pragma: no cover
    print("ERROR CRÍTICO: SciPy requerido. Instala con: pip install scipy")
    sys.exit(1)

# --- Dependencias opcionales ---------------------------------------------------
try:
    import soxr as _soxr
    HAS_SOXR = True
except Exception:  # pragma: no cover
    _soxr = None
    HAS_SOXR = False


def _which(name: str) -> Optional[str]:
    try:
        return shutil.which(name)
    except Exception:
        return None


HAS_SOX_BIN = _which("sox") is not None
HAS_FFMPEG_BIN = _which("ffmpeg") is not None
HAS_METAFLAC = _which("metaflac") is not None


# =============================================================================
# CONSTANTES GLOBALES
# =============================================================================
TOOL_NAME = "mvsep_prep"
TOOL_VERSION = "2.0.1"
VERSION_STR = "2.0.1.MVSEP_PRE_V2_RONDA1"
APP_TITLE = "MVSEP PREPARATION OPTIMIZER"

TARGET_SAMPLE_RATE = 44100
MIN_SAMPLE_RATE = 44100
ACCEPTED_EXTENSIONS = {".wav", ".flac"}

# Techo operativo (bytes decimales). No es una afirmación sobre el backend real
# de MVSEP: es un techo conservador y explícito.
OPERATIONAL_SIZE_LIMIT_BYTES = 100_000_000
SIZE_LIMIT_NOTE = (
    "100,000,000 bytes decimales (100 MB): techo operativo declarado por "
    "el usuario (Will) para su flujo MVSEP; no es una especificación "
    "oficial verificada del backend de MVSEP."
)

# Profundidad y subtipos
BITS_BY_SUBTYPE = {
    "PCM_S8": 8, "PCM_U8": 8, "PCM_16": 16, "PCM_24": 24, "PCM_32": 32,
    "FLOAT": 32, "DOUBLE": 64,
}
FLOAT_SUBTYPES = {"FLOAT", "DOUBLE"}
PCM_SUBTYPES = {"PCM_16", "PCM_24", "PCM_32", "PCM_S8", "PCM_U8"}
LOSSLESS_FORMATS = {"WAV", "WAVEX", "FLAC", "AIFF", "W64", "CAF"}

# True Peak: banco polifásico validado (ver informe de validación, Gate 2).
TP_OVERSAMPLE = 16
TP_TAPS_PER_PHASE = 48
TP_KAISER_BETA = 10.0
TP_METHOD_LABEL = (
    "polyphase_sinc_16x_48taps_kaiser10_float64 "
    "(validado contra referencia 64x; desviación medida <= 0.01 dB)"
)

# Parámetros de segmentación del análisis
SEG_DR_SECONDS = 3.0
SEG_LOUDNESS_SUB_SECONDS = 0.100
SEG_LOUDNESS_WIN_SECONDS = 0.400
SEG_NOISE_SECONDS = 0.100
SEG_TRANSIENT_SECONDS = 0.050
SEG_DC_SECONDS = 1.0

# STFT del análisis espectral
STFT_FFT_SIZE = 4096
STFT_HOP = 2048
STFT_WINDOW = "hann"
MAX_SPECTRAL_FRAMES = 3000

# Umbrales de decisión (documentados, nunca únicos criterios)
DC_INSIGNIFICANT_LINEAR = 1e-5           # ~ -100 dBFS
DC_SIGNIFICANT_LINEAR = 1e-3             # ~ -60 dBFS (provisional, no único)
DC_STABILITY_MAX_SPREAD = 0.10           # dispersión relativa máxima de medias
DC_SUBBASS_ENERGY_MAX = 0.02             # fracción de potencia < 20 Hz
DC_INTERACTION_FLOOR_DB = -60.0

CLIP_FLAT_RUN_MIN = 3                    # muestras idénticas consecutivas
CLIP_MIN_LEVEL = 1e-6                    # ignora silencio digital (todo 0.0)
CLIP_FULLSCALE_EPS = 1.0 / 32768.0       # 1 LSB a 16 bits como "casi full scale"

HUM_CONFIRMED_DB = 20.0
HUM_POSSIBLE_DB = 10.0
HUM_HARMONIC_MIN_DB = 6.0

# Dither TPDF
DITHER_SEED = 20240517

# Rutas de salida (compatibles con el flujo Termux original)
DEFAULT_OUTPUT_DIR = Path("/storage/emulated/0/Download/SGM Music/Proyecto MVSEP")
TERMUX_SHARED_DOWNLOAD = Path.home() / "storage" / "shared" / "Download" / "SGM Music" / "Proyecto MVSEP"
BATCH_SUBDIR_FORMAT = "%Y-%m-%d_%H-%M_Batch"

TMP_SUFFIX = ".mvsep_tmp"
MAX_COLLISION_SLOTS = 9999


# =============================================================================
# HELPERS GENERALES
# =============================================================================
def _fold_text(value) -> str:
    """Plegado de texto: minúsculas sin diacríticos (NFKD)."""
    if value is None:
        return ""
    s = str(value).lower()
    normalized = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


def _round_or_none(value, ndigits=4):
    """Redondea si es numérico finito; None en cualquier otro caso."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, np.integer)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        v = float(value)
        if not math.isfinite(v):
            return None
        return round(v, ndigits)
    return None


def _safe_div(numerator, denominator, default=None):
    """División protegida. Devuelve `default` si el denominador es 0/None."""
    try:
        if denominator is None or float(denominator) == 0.0:
            return default
        return float(numerator) / float(denominator)
    except (TypeError, ValueError, ZeroDivisionError):
        return default


def _db(value, floor: float = 1e-20) -> Optional[float]:
    """20*log10 con protección de dominio; None para valores no positivos."""
    try:
        v = abs(float(value))
    except (TypeError, ValueError):
        return None
    if v <= 0.0:
        return None
    return 20.0 * math.log10(max(v, floor))


def _sanitize_json(obj):
    """
    Convierte recursivamente el objeto a tipos JSON estrictos (RFC 8259):
    NaN/Infinity -> None, numpy scalars -> python, Path -> str, bytes -> str.
    """
    if obj is None or isinstance(obj, (bool, str)):
        return obj
    if isinstance(obj, (int, np.integer)) and not isinstance(obj, bool):
        return int(obj)
    if isinstance(obj, (float, np.floating)):
        v = float(obj)
        return v if math.isfinite(v) else None
    if isinstance(obj, Path):
        return str(obj)
    if isinstance(obj, (bytes, bytearray)):
        return obj.decode("utf-8", errors="replace")
    if isinstance(obj, dict):
        return {str(k): _sanitize_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [_sanitize_json(v) for v in obj]
    if isinstance(obj, np.ndarray):
        return [_sanitize_json(v) for v in obj.tolist()]
    return str(obj)


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    """SHA-256 hexadecimal de un archivo; 'HASH_ERROR' si no es legible."""
    h = hashlib.sha256()
    try:
        with open(path, "rb") as fh:
            for block in iter(lambda: fh.read(chunk), b""):
                h.update(block)
        return h.hexdigest()
    except Exception:
        return "HASH_ERROR"


def human_duration(seconds) -> str:
    try:
        s = float(seconds)
    except (TypeError, ValueError):
        return "N/D"
    if s < 0:
        return "N/D"
    if s < 60:
        return f"{s:.1f}s"
    m, sec = divmod(s, 60)
    if m < 60:
        return f"{int(m)}m {sec:.0f}s"
    h, m = divmod(m, 60)
    return f"{int(h)}h {int(m)}m"


# =============================================================================
# MÓDULO 1 — FORENSIC_ANALYZER : primitivas de medición
# =============================================================================
def build_polyphase_tp_bank(os_factor: int = TP_OVERSAMPLE,
                            taps_per_phase: int = TP_TAPS_PER_PHASE,
                            beta: float = TP_KAISER_BETA) -> np.ndarray:
    """
    Banco polifásico de interpolación sinc con ventana Kaiser para True Peak.

    Cada rama `p` (p = 0..OS-1) implementa un retardo fraccionario tau = p/OS
    mediante una sinc truncada simétrica. La rama 0 es el delta exacto
    (identidad), por lo que las muestras originales nunca se alteran y el
    pico de muestra siempre queda contenido en el pico verdadero.

    Devuelve una matriz (taps_per_phase, os_factor) float64.
    """
    if taps_per_phase % 2 != 0:
        raise ValueError("taps_per_phase debe ser par")
    # Import diferido: scipy.special.i0 es estable pero mantenerlo local acelera
    # el arranque de la CLI.
    from scipy.special import i0

    half = taps_per_phase // 2
    bank = np.zeros((taps_per_phase, os_factor), dtype=np.float64)
    offsets = np.arange(taps_per_phase, dtype=np.float64) - (half - 1)
    for p in range(os_factor):
        if p == 0:
            bank[half - 1, 0] = 1.0
            continue
        tau = p / float(os_factor)
        d = offsets - tau
        u = np.clip(d / float(half), -1.0, 1.0)
        w = i0(beta * np.sqrt(1.0 - u * u)) / i0(beta)
        hp = np.sinc(d) * w
        s = float(np.sum(hp))
        if s != 0.0:
            hp = hp / s
        bank[:, p] = hp
    return bank


class SegmentStream:
    """Divide un flujo de bloques en segmentos de longitud fija exacta."""

    __slots__ = ("seg_len", "_buf")

    def __init__(self, seg_len: int):
        self.seg_len = max(1, int(seg_len))
        self._buf: Optional[np.ndarray] = None

    def push(self, block: np.ndarray) -> List[np.ndarray]:
        out: List[np.ndarray] = []
        blk = block
        if self._buf is not None and len(self._buf) > 0:
            need = self.seg_len - len(self._buf)
            if len(blk) < need:
                self._buf = np.concatenate([self._buf, blk], axis=0)
                return out
            out.append(np.concatenate([self._buf, blk[:need]], axis=0))
            blk = blk[need:]
            self._buf = None
        n_full = len(blk) // self.seg_len
        if n_full:
            usable = n_full * self.seg_len
            arr = blk[:usable]
            for i in range(n_full):
                out.append(arr[i * self.seg_len:(i + 1) * self.seg_len])
            rem = blk[usable:]
        else:
            rem = blk
        if len(rem) > 0:
            self._buf = rem.copy()
        return out

    def flush(self) -> Optional[np.ndarray]:
        buf = self._buf
        self._buf = None
        return buf


class TruePeakMeter:
    """True Peak por bloques con banco polifásico float64 (sin OOM)."""

    __slots__ = ("_bank", "_half", "_prev", "_peaks", "n_ch", "os_factor", "_sp")

    def __init__(self, n_ch: int, bank: Optional[np.ndarray] = None):
        self._bank = bank if bank is not None else build_polyphase_tp_bank()
        self._half = self._bank.shape[0] // 2
        self._prev = np.zeros((self._bank.shape[0] - 1, n_ch), dtype=np.float64)
        self._peaks = np.zeros(n_ch, dtype=np.float64)
        self._sp = np.zeros(n_ch, dtype=np.float64)
        self.n_ch = int(n_ch)
        self.os_factor = self._bank.shape[1]

    def push(self, block: np.ndarray) -> None:
        if block.size == 0:
            return
        # El pico de MUESTRA es una cota inferior exacta del pico verdadero y
        # evita perder extremos en los bordes del filtro.
        self._sp = np.maximum(self._sp, np.max(np.abs(block), axis=0))
        ext = np.concatenate([self._prev, block], axis=0) if len(self._prev) else block
        k = self._bank.shape[0]
        if len(ext) < k:
            self._prev = ext.copy()
            return
        self._process(ext)
        self._prev = ext[-(k - 1):].copy()

    def finish(self) -> np.ndarray:
        # Se procesa el remanente con CUALQUIER longitud (incluso < taps): una
        # única cola más corta que el filtro podía ocultar un pico de muestra.
        if self.n_ch and self._prev is not None and len(self._prev) and np.any(self._prev):
            self.push(np.zeros((self._half, self.n_ch), dtype=np.float64))
        # El TP nunca puede ser menor que el pico de muestra.
        return np.maximum(self._peaks, self._sp)

    def _process(self, ext: np.ndarray) -> None:
        """Convolución polifásica sobre `ext` (>= taps), por sub-bloques."""
        k = self._bank.shape[0]
        if len(ext) < k:
            return
        from numpy.lib.stride_tricks import sliding_window_view
        inner = 65536
        n_rows = len(ext) - k + 1
        for c in range(self.n_ch):
            col = ext[:, c]
            start = 0
            while start < n_rows:
                stop = min(n_rows, start + inner)
                win = sliding_window_view(col[start:stop + k - 1], k)
                ov = win @ self._bank
                m = float(np.max(np.abs(ov)))
                if m > self._peaks[c]:
                    self._peaks[c] = m
                start = stop


class SamplePeakMeter:
    __slots__ = ("peaks", "fullscale_hits", "n_ch")

    def __init__(self, n_ch: int):
        self.n_ch = int(n_ch)
        self.peaks = np.zeros(n_ch, dtype=np.float64)
        self.fullscale_hits = np.zeros(n_ch, dtype=np.int64)

    def push(self, block: np.ndarray) -> None:
        if block.size == 0:
            return
        mx = np.max(np.abs(block), axis=0)
        self.peaks = np.maximum(self.peaks, mx)
        self.fullscale_hits += np.sum(np.abs(block) >= (1.0 - 1e-9), axis=0)


class ClippingDetector:
    """
    Detector multi-criterio de recorte digital (streaming, por canal).

    Separa tres conceptos que el original confundía:
      1. Pico de muestra: es un nivel, NO una prueba de recorte.
      2. Meseta plana (flat-top): >= CLIP_FLAT_RUN_MIN muestras consecutivas
         EXACTAMENTE iguales y no nulas.
      3. Relación entre la meseta y el pico del canal: sólo las mesetas que
         alcanzan el pico (dentro de 0.5 dB) son evidencia de recorte; las
         mesetas de bajo nivel son cuantización o paso por cero, no recorte.

    Un seno limpio cerca de 0 dBFS (B9) no produce mesetas en el pico y NO se
    clasifica como recortado; una onda recortada a -0.30 dBFS (B7) sí produce
    mesetas en su pico y SÍ se detecta.
    """

    __slots__ = ("n_ch", "_prev_val", "_run_len", "_plateaus", "_fs_hits",
                 "_min_level", "_max_levels_per_ch")

    PLATEAU_MIN_LEVEL = 1e-4          # -80 dBFS: ignora microrrizado numérico
    PEAK_TOLERANCE_DB = 0.5           # una meseta es "de pico" si está a <= 0.5 dB

    def __init__(self, n_ch: int):
        self.n_ch = int(n_ch)
        self._prev_val = np.zeros(n_ch, dtype=np.float64)
        self._run_len = np.zeros(n_ch, dtype=np.int64)
        self._plateaus: List[Dict[float, int]] = [{} for _ in range(n_ch)]
        self._fs_hits = np.zeros(n_ch, dtype=np.int64)
        self._min_level = self.PLATEAU_MIN_LEVEL
        self._max_levels_per_ch = 4096

    def _register(self, ch: int, level: float, run_len: int) -> None:
        key = round(float(level), 7)
        cur = self._plateaus[ch].get(key, 0)
        if run_len > cur:
            if len(self._plateaus[ch]) < self._max_levels_per_ch or key in self._plateaus[ch]:
                self._plateaus[ch][key] = int(run_len)

    def push(self, block: np.ndarray) -> None:
        if block.size == 0:
            return
        self._fs_hits += np.sum(np.abs(block) >= (1.0 - 1e-9), axis=0)
        for c in range(self.n_ch):
            x = block[:, c]
            if len(x) < 2:
                continue
            same = (x[1:] == x[:-1])
            if not np.any(same):
                self._run_len[c] = 1
                self._prev_val[c] = float(x[-1])
                continue
            change = np.flatnonzero(~same)
            starts = np.concatenate(([0], change + 1))
            ends = np.concatenate((change + 1, [len(x)]))
            lengths = (ends - starts).astype(np.int64)
            levels = x[starts]
            # Continuación de una meseta iniciada en el bloque anterior
            if x[0] == self._prev_val[c]:
                lengths[0] += self._run_len[c]
            self._run_len[c] = int(lengths[-1])
            self._prev_val[c] = float(x[-1])
            mask = (lengths >= CLIP_FLAT_RUN_MIN) & (np.abs(levels) > self._min_level)
            if np.any(mask):
                for lv, ln in zip(levels[mask], lengths[mask]):
                    self._register(c, float(lv), int(ln))

    def result(self, peaks_per_channel: np.ndarray,
               ac_rms_per_channel: Optional[np.ndarray] = None) -> Dict[str, Any]:
        peaks = np.asarray(peaks_per_channel, dtype=np.float64)
        per_ch = []
        clip_runs_total = 0
        for c in range(self.n_ch):
            peaks_ch = float(peaks[c]) if c < len(peaks) else 0.0
            plateaus = self._plateaus[c]
            threshold = peaks_ch * (10.0 ** (-self.PEAK_TOLERANCE_DB / 20.0))
            clip_levels = {lv: ln for lv, ln in plateaus.items() if abs(lv) >= threshold}
            low_levels = {lv: ln for lv, ln in plateaus.items() if abs(lv) < threshold}
            clip_runs = len(clip_levels)
            clip_runs_total += clip_runs
            ac_rms = float(ac_rms_per_channel[c]) if ac_rms_per_channel is not None and c < len(ac_rms_per_channel) else None
            if ac_rms is not None and ac_rms < 1e-5 and peaks_ch > 0:
                # Onda constante: la meseta es la propia señal, no recorte.
                status = "CONSTANT_DC_WAVEFORM_NO_CLIPPING"
                detail = ("Señal constante (RMS de la componente AC < -100 dBFS): la "
                          "meseta plana es la forma de onda, no recorte")
            elif clip_runs > 0:
                status = "CLIPPING_CONFIRMED"
                detail = (f"{clip_runs} meseta(s) plana(s) en el pico del canal "
                          f"(<= {self.PEAK_TOLERANCE_DB} dB por debajo)")
            elif peaks_ch >= 1.0 - CLIP_FULLSCALE_EPS:
                status = "UNCERTAIN_NEAR_FULLSCALE_NO_FLAT_TOP"
                detail = ("Muestras en fondo de escala sin mesetas en el pico: la forma "
                          "de onda no permite confirmar ni descartar recorte")
            else:
                status = "NO_CLIPPING_EVIDENCE"
                detail = "Sin mesetas planas en el pico del canal"
            if low_levels:
                detail += (f"; {len(low_levels)} meseta(s) de bajo nivel ignorada(s) "
                           f"(cuantización/paso por cero, no recorte)")
            per_ch.append({
                "status": status,
                "detail": detail,
                "peak_level_plateaus": int(clip_runs),
                "low_level_plateaus": int(len(low_levels)),
                "fullscale_hits": int(self._fs_hits[c]),
                "peak": peaks_ch,
                "ac_rms": ac_rms,
            })
        if any(p["status"] == "CLIPPING_CONFIRMED" for p in per_ch):
            overall = "CLIPPING_CONFIRMED"
        elif any(p["status"] == "UNCERTAIN_NEAR_FULLSCALE_NO_FLAT_TOP" for p in per_ch):
            overall = "UNCERTAIN_NEAR_FULLSCALE_NO_FLAT_TOP"
        elif per_ch and all(p["status"] == "CONSTANT_DC_WAVEFORM_NO_CLIPPING" for p in per_ch):
            overall = "CONSTANT_DC_WAVEFORM_NO_CLIPPING"
        else:
            overall = "NO_CLIPPING_EVIDENCE"
        return {
            "status": overall,
            "detail": " | ".join(f"{p['status']}: {p['detail']}" for p in per_ch),
            "flat_top_runs": int(clip_runs_total),
            "flat_top_samples": 0,
            "per_channel": per_ch,
            "certainty": ("CONFIRMED" if overall == "CLIPPING_CONFIRMED" else
                          ("UNKNOWN" if overall == "UNCERTAIN_NEAR_FULLSCALE_NO_FLAT_TOP"
                           else "NO_EVIDENCE")),
            "method": ("mesetas planas >= 3 muestras idénticas comparadas contra el pico "
                       f"del canal (tolerancia {self.PEAK_TOLERANCE_DB} dB)"),
        }


class DCMeter:
    """Medias por ventana de 1 s, por canal (para distinguir DC de subs-bajo)."""

    __slots__ = ("n_ch", "_seg", "_means", "_sums", "_counts")

    def __init__(self, n_ch: int, fs: int):
        self.n_ch = int(n_ch)
        self._seg = SegmentStream(max(1, int(round(SEG_DC_SECONDS * fs))))
        self._means: List[np.ndarray] = []
        self._sums = np.zeros(self.n_ch, dtype=np.float64)
        self._counts = 0

    def push(self, block: np.ndarray) -> None:
        for seg in self._seg.push(block):
            self._means.append(np.mean(seg, axis=0))
            self._sums += np.sum(seg, axis=0)
            self._counts += len(seg)

    def finish(self) -> Dict[str, Any]:
        tail = self._seg.flush()
        if tail is not None and len(tail) > 0:
            self._means.append(np.mean(tail, axis=0))
            self._sums += np.sum(tail, axis=0)
            self._counts += len(tail)
        if not self._means:
            return {"window_means": [], "per_channel": []}
        mat = np.vstack(self._means)  # (n_windows, n_ch)
        global_means = self._sums / self._counts if self._counts > 0 else np.zeros(self.n_ch)
        per_ch = []
        for c in range(self.n_ch):
            v = mat[:, c]
            mu = float(global_means[c])
            spread = float(np.max(v) - np.min(v))
            scale = max(abs(mu), 1e-12)
            per_ch.append({
                "n_windows": int(len(v)),
                "mean_linear": mu,
                "mean_db": _round_or_none(_db(mu), 4),
                "window_mean_min": float(np.min(v)),
                "window_mean_max": float(np.max(v)),
                "window_mean_spread": spread,
                "relative_spread": float(spread / scale),
                "sign_consistent": bool(np.all(v > 0) or np.all(v < 0)),
            })
        return {"window_means": mat, "per_channel": per_ch}


class TTDRMeter:
    """
    TT Dynamic Range (Pleasurize Music Foundation / Tischmeyer), referencia:

      - bloques contiguos de 3.0 s (sin eliminar muestras),
      - RMS calibrada a seno AES17: sqrt(2 * mean(x^2)),
      - RMS de los bloques del 20% superior combinados por RMS,
      - referencia de pico: 2.º pico de bloque más alto (1.º si sólo hay uno),
      - DR = 20*log10(peak_ref / rms_top20).

    Un seno puro a escala completa mide DR = 0.00 dB (validado).
    """

    __slots__ = ("n_ch", "_seg", "_rms", "_pk")

    def __init__(self, n_ch: int, fs: int):
        self.n_ch = int(n_ch)
        self._seg = SegmentStream(max(1, int(round(SEG_DR_SECONDS * fs))))
        self._rms: List[np.ndarray] = []
        self._pk: List[np.ndarray] = []

    def push(self, block: np.ndarray) -> None:
        for seg in self._seg.push(block):
            self._rms.append(np.sqrt(2.0 * np.mean(seg ** 2, axis=0)))
            self._pk.append(np.max(np.abs(seg), axis=0))

    def finish(self) -> Dict[str, Any]:
        tail = self._seg.flush()
        if tail is not None and len(tail) > 0:
            self._rms.append(np.sqrt(2.0 * np.mean(tail ** 2, axis=0)))
            self._pk.append(np.max(np.abs(tail), axis=0))
        out = {
            "method": "TT_DR_contiguous_3s_AES17_calibrated",
            "blocks": len(self._rms),
            "per_channel_dr": [],
            "dr_avg": None,
            "dr_official_int": None,
        }
        if not self._rms:
            out["per_channel_dr"] = [0.0] * self.n_ch
            out["dr_avg"] = 0.0
            out["dr_official_int"] = 0
            return out
        rms = np.vstack(self._rms)
        pk = np.vstack(self._pk)
        drs = []
        for c in range(self.n_ch):
            r = rms[:, c]
            p = pk[:, c]
            if not np.all(np.isfinite(r)) or len(r) < 1:
                drs.append(0.0)
                continue
            n_top = max(1, int(math.floor(0.20 * len(r))))
            top = np.sort(r)[::-1][:n_top]
            rms_top = float(np.sqrt(np.mean(top ** 2)))
            ps = np.sort(p)[::-1]
            peak_ref = float(ps[1]) if len(ps) >= 2 else float(ps[0])
            if rms_top <= 0.0 or peak_ref <= 0.0:
                drs.append(0.0)
                continue
            drs.append(float(20.0 * math.log10(peak_ref / rms_top)))
        out["per_channel_dr"] = [round(v, 4) for v in drs]
        mean = float(np.mean(drs))
        out["dr_avg"] = round(mean, 4)
        out["dr_official_int"] = int(round(mean))
        return out


def _bs1770_k_weighting(fs: int) -> Tuple[Tuple[np.ndarray, np.ndarray],
                                          Tuple[np.ndarray, np.ndarray]]:
    """Coeficientes K-weighting ITU-R BS.1770-4 (analíticos, cualquier fs)."""
    db = 3.999843853973347
    f0 = 1681.974450955533
    q = 0.7071752369554196
    k = math.tan(math.pi * f0 / fs)
    vh = 10.0 ** (db / 20.0)
    vb = vh ** 0.4996667741545416
    a0 = 1.0 + k / q + k * k
    b1 = np.array([(vh + vb * k / q + k * k) / a0,
                   2.0 * (k * k - vh) / a0,
                   (vh - vb * k / q + k * k) / a0], dtype=np.float64)
    a1 = np.array([1.0,
                   2.0 * (k * k - 1.0) / a0,
                   (1.0 - k / q + k * k) / a0], dtype=np.float64)

    f0h = 38.13547087602444
    qh = 0.5003270373238773
    kh = math.tan(math.pi * f0h / fs)
    a0h = 1.0 + kh / qh + kh * kh
    b2 = np.array([1.0, -2.0, 1.0], dtype=np.float64) / a0h
    a2 = np.array([1.0,
                   2.0 * (kh * kh - 1.0) / a0h,
                   (1.0 - kh / qh + kh * kh) / a0h], dtype=np.float64)
    return (b1, a1), (b2, a2)


class LoudnessMeter:
    """
    Sonoridad integrada ITU-R BS.1770-4 en streaming.

    Sub-bloques de 100 ms (energía K-ponderada sin solape) -> bloques de 400 ms
    por suma de 4 sub-bloques -> compuerta absoluta -70 LKFS y compuerta
    relativa -10 dB. Idéntico al medidor de referencia offline.
    """

    __slots__ = ("n_ch", "fs", "_b1", "_a1", "_b2", "_a2", "_zi1", "_zi2",
                 "_seg", "_energies", "_weights")

    def __init__(self, n_ch: int, fs: int):
        self.n_ch = int(n_ch)
        self.fs = int(fs)
        (b1, a1), (b2, a2) = _bs1770_k_weighting(self.fs)
        self._b1, self._a1, self._b2, self._a2 = b1, a1, b2, a2
        self._zi1 = np.zeros((max(len(a1), len(b1)) - 1, self.n_ch), dtype=np.float64)
        self._zi2 = np.zeros((max(len(a2), len(b2)) - 1, self.n_ch), dtype=np.float64)
        self._seg = SegmentStream(max(1, int(round(SEG_LOUDNESS_SUB_SECONDS * self.fs))))
        self._energies: List[np.ndarray] = []
        # Pesos de canal BS.1770: L=R=C=1.0 (estéreo o mono)
        self._weights = np.ones(self.n_ch, dtype=np.float64)

    def push(self, block: np.ndarray) -> None:
        if len(block) == 0:
            return
        y, self._zi1 = signal.lfilter(self._b1, self._a1, block, axis=0, zi=self._zi1)
        y, self._zi2 = signal.lfilter(self._b2, self._a2, y, axis=0, zi=self._zi2)
        for seg in self._seg.push(y):
            self._energies.append(np.mean(seg ** 2, axis=0))

    def finish(self) -> Optional[float]:
        tail = self._seg.flush()
        if tail is not None and len(tail) > 0:
            self._energies.append(np.mean(tail ** 2, axis=0))
        if not self._energies:
            return None
        e = np.vstack(self._energies)
        n_sub = 4  # 400 ms / 100 ms
        if len(e) < n_sub:
            z = float(np.sum(e[0] * self._weights))
            return (round(-0.691 + 10.0 * math.log10(z), 4) if z > 0 else None)
        n_blocks = len(e) - n_sub + 1
        z = np.zeros(n_blocks, dtype=np.float64)
        for i in range(n_blocks):
            z[i] = float(np.sum(np.mean(e[i:i + n_sub], axis=0) * self._weights))
        valid = z > 0
        if not np.any(valid):
            return None
        l_blocks = np.full(n_blocks, -200.0)
        l_blocks[valid] = -0.691 + 10.0 * np.log10(z[valid])
        mask_abs = l_blocks > -70.0
        if not np.any(mask_abs):
            return None
        z_abs = float(np.mean(z[mask_abs]))
        gamma_r = -0.691 + 10.0 * math.log10(z_abs) - 10.0
        mask_rel = mask_abs & (l_blocks > gamma_r)
        if not np.any(mask_rel):
            return None
        z_rel = float(np.mean(z[mask_rel]))
        if z_rel <= 0.0:
            return None
        return round(-0.691 + 10.0 * math.log10(z_rel), 4)


class NoiseFloorMeter:
    """Piso de ruido estimado por RMS de bloques de 100 ms (no percentiles de |x|)."""

    __slots__ = ("n_ch", "_seg", "_rms")

    def __init__(self, n_ch: int, fs: int):
        self.n_ch = int(n_ch)
        self._seg = SegmentStream(max(1, int(round(SEG_NOISE_SECONDS * fs))))
        self._rms: List[np.ndarray] = []

    def push(self, block: np.ndarray) -> None:
        for seg in self._seg.push(block):
            self._rms.append(np.sqrt(np.mean(seg ** 2, axis=0)))

    def finish(self) -> Dict[str, Any]:
        tail = self._seg.flush()
        if tail is not None and len(tail) > 0:
            self._rms.append(np.sqrt(np.mean(tail ** 2, axis=0)))
        out = {
            "method": "block_rms_100ms_percentile",
            "interpretation": (
                "Nivel RMS del 5%/10% de bloques de 100 ms más silenciosos. "
                "Es una cota de ruido SOLO si la pista contiene pasajes más "
                "silenciosos que el resto; en material continuo describe el "
                "pasaje más tenue, no ruido."

            ),
            "per_channel_db": [],
            "per_channel_db_p5": [],
            "db": None,
            "db_p5": None,
        }
        if not self._rms:
            return out
        mat = np.vstack(self._rms)
        p10 = []
        p5 = []
        for c in range(self.n_ch):
            v = mat[:, c]
            v = v[v > 0]
            if len(v) == 0:
                p10.append(None)
                p5.append(None)
            else:
                p10.append(round(float(20.0 * math.log10(max(float(np.percentile(v, 10)), 1e-20))), 4))
                p5.append(round(float(20.0 * math.log10(max(float(np.percentile(v, 5)), 1e-20))), 4))
        out["per_channel_db"] = p10
        out["per_channel_db_p5"] = p5
        vals = [v for v in p10 if v is not None]
        vals5 = [v for v in p5 if v is not None]
        out["db"] = round(float(np.mean(vals)), 4) if vals else None
        out["db_p5"] = round(float(np.mean(vals5)), 4) if vals5 else None
        return out


class TransientMeter:
    """
    Crest factor por ventanas de 50 ms, por canal, ignorando ventanas inactivas.

    La actividad se define respecto del RMS global del canal (>= global - 30 dB),
    de modo que los silencios no hundan el promedio ni simulen limitación.
    """

    __slots__ = ("n_ch", "fs", "_seg", "_crest", "_active", "_rms")

    def __init__(self, n_ch: int, fs: int):
        self.n_ch = int(n_ch)
        self.fs = int(fs)
        self._seg = SegmentStream(max(1, int(round(SEG_TRANSIENT_SECONDS * fs))))
        self._crest: List[np.ndarray] = []
        self._rms: List[np.ndarray] = []

    def push(self, block: np.ndarray) -> None:
        for seg in self._seg.push(block):
            pk = np.max(np.abs(seg), axis=0)
            rms = np.sqrt(np.mean(seg ** 2, axis=0))
            with np.errstate(divide="ignore", invalid="ignore"):
                crest = np.where((rms > 0) & (pk > 0),
                                 20.0 * np.log10(np.maximum(pk, 1e-20) / np.maximum(rms, 1e-20)),
                                 np.nan)
            self._crest.append(np.asarray(crest, dtype=np.float64))
            self._rms.append(np.asarray(rms, dtype=np.float64))

    def finish(self) -> Dict[str, Any]:
        tail = self._seg.flush()
        if tail is not None and len(tail) > 0:
            pk = np.max(np.abs(tail), axis=0)
            rms = np.sqrt(np.mean(tail ** 2, axis=0))
            with np.errstate(divide="ignore", invalid="ignore"):
                crest = np.where((rms > 0) & (pk > 0),
                                 20.0 * np.log10(np.maximum(pk, 1e-20) / np.maximum(rms, 1e-20)),
                                 np.nan)
            self._crest.append(np.asarray(crest, dtype=np.float64))
            self._rms.append(np.asarray(rms, dtype=np.float64))
        out = {"method": "per_channel_50ms_active_windows",
               "per_channel": [], "avg_micro_crest": None,
               "dynamic_stability_std": None, "transient_status": "UNKNOWN"}
        if not self._crest:
            return out
        crest = np.vstack(self._crest)
        rms = np.vstack(self._rms)
        per_ch_vals = []
        for c in range(self.n_ch):
            r = rms[:, c]
            cr = crest[:, c]
            finite = np.isfinite(cr)
            if not np.any(finite):
                per_ch_vals.append(None)
                continue
            ref = float(np.sqrt(np.mean(r ** 2)))
            if ref <= 0:
                per_ch_vals.append(None)
                continue
            active = finite & (r >= ref * 10 ** (-30.0 / 20.0))
            if np.count_nonzero(active) < 2:
                active = finite
            vals = cr[active]
            per_ch_vals.append({
                "n_windows": int(len(cr)),
                "n_active_windows": int(len(vals)),
                "avg_crest_db": round(float(np.mean(vals)), 4),
                "std_crest_db": round(float(np.std(vals)), 4),
                "p95_crest_db": round(float(np.percentile(vals, 95)), 4),
            })
        out["per_channel"] = per_ch_vals
        good = [v for v in per_ch_vals if v]
        if good:
            out["avg_micro_crest"] = round(float(np.mean([v["avg_crest_db"] for v in good])), 4)
            out["dynamic_stability_std"] = round(float(np.mean([v["std_crest_db"] for v in good])), 4)
        return out


class SpectralAccumulator:
    """
    Espectro de potencia promedio (|Zxx|^2, ventana Hann, 50% solape) con
    submuestreo uniforme de tramas para acotar el coste en pistas largas.
    """

    __slots__ = ("n_ch", "fs", "nperseg", "hop", "_win", "_buf",
                 "_psum", "_count", "_step", "_seen", "_total")

    def __init__(self, n_ch: int, fs: int, total_frames: int):
        self.n_ch = int(n_ch)
        self.fs = int(fs)
        if fs <= 48000:
            nperseg = STFT_FFT_SIZE
        elif fs <= 96000:
            nperseg = 8192
        elif fs <= 192000:
            nperseg = 16384
        else:
            nperseg = 32768
        self.nperseg = int(nperseg)
        base_hop = self.nperseg // 2
        total = max(int(total_frames), self.nperseg)
        # Hop adaptativo: nunca menos que MAX_SPECTRAL_FRAMES tramas.
        need = int(math.ceil(total / max(1, MAX_SPECTRAL_FRAMES)))
        self._step = max(base_hop, need)
        self.hop = self._step
        self._win = np.hanning(self.nperseg).astype(np.float64)
        self._buf: Optional[np.ndarray] = None
        self._psum = np.zeros((self.nperseg // 2 + 1, self.n_ch), dtype=np.float64)
        self._count = 0
        self._seen = 0
        self._total = 0

    def push(self, block: np.ndarray) -> None:
        if len(block) == 0:
            return
        self._total += len(block)
        buf = block if self._buf is None else np.concatenate([self._buf, block], axis=0)
        hop = self._step
        nperseg = self.nperseg
        pos = 0
        n = len(buf)
        while pos + nperseg <= n:
            if (self._seen % hop) == 0:
                seg = buf[pos:pos + nperseg]
                spec = np.fft.rfft(seg * self._win[:, None], axis=0)
                self._psum += (np.abs(spec) ** 2)
                self._count += 1
            self._seen += hop
            pos += hop
        self._buf = buf[pos:].copy() if pos < n else None

    def spectrum(self) -> Tuple[np.ndarray, np.ndarray]:
        freqs = np.fft.rfftfreq(self.nperseg, d=1.0 / self.fs)
        if self._count <= 0:
            return freqs, np.zeros_like(self._psum)
        return freqs, self._psum / float(self._count)


def _band_power_percent(freqs: np.ndarray, psum: np.ndarray, low: float,
                        high: float, total: float) -> Optional[float]:
    if total <= 0:
        return None
    mask = (freqs >= low) & (freqs < high)
    if not np.any(mask):
        return None
    return round(float(np.sum(psum[mask]) / total * 100.0), 4)


def _analyze_spectrum(freqs: np.ndarray, psum: np.ndarray, fs: int) -> Dict[str, Any]:
    """Centroide, distribución de energía por bandas y corte de paso bajo."""
    total = float(np.sum(psum))
    if total <= 0.0:
        return {"centroid": None, "estimated_lowpass_cutoff": None,
                "energy_distribution_percent": {}, "total_power": 0.0,
                "stft_params": {"fft": len(freqs) * 2 - 2, "hop": None, "window": STFT_WINDOW}}
    centroid = float(np.sum(freqs * psum) / total)
    bands = [
        ("0-20Hz", 0.0, 20.0),
        ("20-60Hz", 20.0, 60.0),
        ("60-150Hz", 60.0, 150.0),
        ("150-400Hz", 150.0, 400.0),
        ("400Hz-2kHz", 400.0, 2000.0),
        ("2-5kHz", 2000.0, 5000.0),
        ("5-12kHz", 5000.0, 12000.0),
    ]
    dist: Dict[str, Optional[float]] = {}
    for name, lo, hi in bands:
        if hi <= fs / 2.0:
            dist[name] = _band_power_percent(freqs, psum, lo, hi, total)
    nyq = fs / 2.0
    high_limit = min(20000.0, nyq)
    if high_limit > 12000.0:
        name = f"12-{int(round(high_limit / 1000.0))}kHz"
        dist[name] = _band_power_percent(freqs, psum, 12000.0, high_limit, total)
    if nyq > 20000.0:
        dist[f"20-{int(round(min(48000.0, nyq) / 1000.0))}kHz"] = _band_power_percent(
            freqs, psum, 20000.0, min(48000.0, nyq), total)

    # Corte de paso bajo: última frecuencia donde la potencia acumulada llega al
    # 99.5% de la potencia total por encima de 1 kHz (robusto ante ruido de fondo).
    cum = np.cumsum(psum)
    idx = int(np.searchsorted(cum, 0.995 * total))
    cutoff = float(freqs[min(idx, len(freqs) - 1)])
    # Si la energía ya está casi toda por debajo de 12 kHz, refinar con 99.9%
    if cutoff >= 12000.0:
        idx2 = int(np.searchsorted(cum, 0.9995 * total))
        cutoff = float(freqs[min(idx2, len(freqs) - 1)])
    return {
        "centroid": round(centroid, 4),
        "estimated_lowpass_cutoff": int(round(cutoff)),
        "energy_distribution_percent": dist,
        "total_power": total,
        "stft_params": {"fft": (len(freqs) - 1) * 2, "hop": None, "window": STFT_WINDOW},
    }


def _analyze_hum(freqs: np.ndarray, psum: np.ndarray, target: float) -> Dict[str, Any]:
    """
    Relación pico/fondo lateral EXCLUYENDO el bin objetivo y sus vecinos.

    Antes (v1.0.0) el pico formaba parte de su propio denominador, lo que hacía
    matemáticamente inalcanzable el estado "HUM CONFIRMADO".
    """
    df = float(freqs[1] - freqs[0]) if len(freqs) > 1 else 0.0
    if df <= 0:
        return {"status": "NO_DATA", "snr_db": None, "harmonic_snr_db": None}
    half_bins = max(1, int(round(6.0 / df)))  # +-6 Hz alrededor del objetivo
    idx = int(np.argmin(np.abs(freqs - target)))
    lo = max(0, idx - half_bins)
    hi = min(len(psum), idx + half_bins + 1)
    peak = float(np.max(psum[lo:hi]))
    flank_lo = max(0, lo - max(4, half_bins * 2))
    flank_hi = min(len(psum), hi + max(4, half_bins * 2))
    flank = np.concatenate([psum[flank_lo:lo], psum[hi:flank_hi]])
    flank = flank[np.isfinite(flank)]
    if len(flank) == 0 or peak <= 0:
        return {"status": "NO_DATA", "snr_db": None, "harmonic_snr_db": None}
    floor = float(np.median(flank))
    if floor <= 0:
        floor = float(np.mean(flank[flank > 0])) if np.any(flank > 0) else 0.0
    if floor <= 0:
        return {"status": "NO_DATA", "snr_db": None, "harmonic_snr_db": None}
    snr_db = round(10.0 * math.log10(peak / floor), 4)

    harm = _analyze_hum_once(freqs, psum, target * 2.0, half_bins)
    if snr_db >= HUM_CONFIRMED_DB and (harm is not None and harm >= HUM_HARMONIC_MIN_DB):
        status = "HUM_CONFIRMED"
    elif snr_db >= HUM_CONFIRMED_DB:
        status = "HUM_LIKELY_NO_HARMONIC"
    elif snr_db >= HUM_POSSIBLE_DB:
        status = "POSSIBLE_HUM"
    else:
        status = "CLEAN"
    return {"status": status, "snr_db": snr_db, "harmonic_snr_db": harm,
            "peak_freq_hz": round(float(freqs[idx]), 3)}


def _analyze_hum_once(freqs: np.ndarray, psum: np.ndarray, target: float,
                      half_bins: int) -> Optional[float]:
    df = float(freqs[1] - freqs[0]) if len(freqs) > 1 else 0.0
    if df <= 0 or target >= freqs[-1]:
        return None
    idx = int(np.argmin(np.abs(freqs - target)))
    lo = max(0, idx - half_bins)
    hi = min(len(psum), idx + half_bins + 1)
    peak = float(np.max(psum[lo:hi]))
    flank_lo = max(0, lo - max(4, half_bins * 2))
    flank_hi = min(len(psum), hi + max(4, half_bins * 2))
    flank = np.concatenate([psum[flank_lo:lo], psum[hi:flank_hi]])
    flank = flank[np.isfinite(flank) & (flank > 0)]
    if len(flank) == 0 or peak <= 0:
        return None
    return round(10.0 * math.log10(peak / float(np.median(flank))), 4)


class StereoAccumulator:
    """RMS/picos/correlación y energía Mid/Side acumulados (streaming)."""

    __slots__ = ("n_ch", "_sum_sq", "_sum_lr", "_sum_l", "_sum_r", "_peak",
                 "_sum_mid_sq", "_sum_side_sq", "_n")

    def __init__(self, n_ch: int):
        self.n_ch = int(n_ch)
        self._sum_sq = [0.0] * self.n_ch
        self._peak = [0.0] * self.n_ch
        self._sum_lr = 0.0
        self._sum_l = 0.0
        self._sum_r = 0.0
        self._sum_mid_sq = 0.0
        self._sum_side_sq = 0.0
        self._n = 0

    def push(self, block: np.ndarray) -> None:
        if len(block) == 0:
            return
        self._n += len(block)
        for c in range(self.n_ch):
            x = block[:, c]
            self._sum_sq[c] += float(np.dot(x, x))
            mx = float(np.max(np.abs(x)))
            if mx > self._peak[c]:
                self._peak[c] = mx
        if self.n_ch >= 2:
            left = block[:, 0]
            right = block[:, 1]
            self._sum_lr += float(np.dot(left, right))
            self._sum_l += float(np.dot(left, left))
            self._sum_r += float(np.dot(right, right))
            mid = 0.5 * (left + right)
            side = 0.5 * (left - right)
            self._sum_mid_sq += float(np.dot(mid, mid))
            self._sum_side_sq += float(np.dot(side, side))

    def finish(self) -> Dict[str, Any]:
        n = max(1, self._n)
        rms = [math.sqrt(v / n) for v in self._sum_sq]
        peak = list(self._peak)
        rms_db = [_round_or_none(_db(v), 4) for v in rms]
        crest_db = [
            _round_or_none(20.0 * math.log10(p / r) if (p > 0 and r > 0) else None, 4)
            for p, r in zip(peak, rms)
        ]
        out: Dict[str, Any] = {
            "channels": self.n_ch,
            "per_channel_rms_db": rms_db,
            "per_channel_peak_dbfs": [_round_or_none(_db(v), 4) for v in peak],
            "per_channel_crest_db": crest_db,
            "rms_global_db": _round_or_none(_db(math.sqrt(sum(self._sum_sq) / (n * self.n_ch))), 4),
            "crest_factor_db": _round_or_none(max([c for c in crest_db if c is not None]), 4)
                if any(c is not None for c in crest_db) else None,
            "phase_correlation": None,
            "mid_rms_db": None,
            "side_rms_db": None,
            "mid_side_ratio_db": None,
            "mono_fold_loss_db": None,
            "mid_over_side_db": None,
            "side_energy_fraction": None,
            "anti_phase_flag": None,
            "stereo_note": "",
        }
        if self.n_ch < 2:
            out["mid_rms_db"] = rms_db[0]
            out["stereo_note"] = (
                "Fuente mono de 1 canal: la correlación de fase no aplica (N/A)."
            )
            out["phase_correlation"] = None
            return out

        mid_rms = math.sqrt(self._sum_mid_sq / n)
        side_rms = math.sqrt(self._sum_side_sq / n)
        out["mid_rms_db"] = _round_or_none(_db(mid_rms), 4)
        out["side_rms_db"] = _round_or_none(_db(side_rms), 4)
        out["mid_side_ratio_db"] = _round_or_none(
            20.0 * math.log10(mid_rms / side_rms) if (mid_rms > 0 and side_rms > 0)
            else (None if mid_rms <= 0 and side_rms <= 0 else (99.0 if side_rms <= 0 else -99.0)), 4)
        # Correlación tipo medidor de fase (coseno no centrado); None si indefinida
        denom = math.sqrt(self._sum_l * self._sum_r)
        if denom > 0.0:
            out["phase_correlation"] = round(self._sum_lr / denom, 6)
        else:
            out["phase_correlation"] = None
            out["stereo_note"] = (
                "Correlación indefinida: al menos un canal está en silencio total "
                "(se reporta null, nunca 0.0)."
            )
        # Pérdida real por suma mono respecto de la potencia media de canales
        avg_ch_power = 0.5 * (self._sum_l / n + self._sum_r / n)
        if avg_ch_power > 0:
            if mid_rms > 0:
                out["mono_fold_loss_db"] = round(
                    10.0 * math.log10((mid_rms ** 2) / avg_ch_power), 4)
            else:
                out["mono_fold_loss_db"] = None
                out["stereo_note"] = (out["stereo_note"] + " " if out["stereo_note"] else "") + \
                    "La suma mono es nula (contenido 100% antifásico)."
        total_power = self._sum_l + self._sum_r
        if total_power > 0:
            out["side_energy_fraction"] = round(
                (self._sum_side_sq * 2.0) / total_power, 6)
        pc = out["phase_correlation"]
        out["anti_phase_flag"] = bool(pc is not None and pc < -0.5)
        return out


# =============================================================================
# MÓDULO 1 — FORENSIC_ANALYZER : lector forense por bloques
# =============================================================================
class ForensicAnalyzer:
    """
    Analizador forense de sólo lectura.

    Nunca modifica el archivo fuente. Lee siempre en float64 (jamás float32)
    y procesa por bloques para que la memoria permanezca acotada incluso con
    pistas largas a alta frecuencia de muestreo.

    Métricas obligatorias por archivo:
      - L, R, estéreo combinado, Mid y Side analizados por separado.
      - True Peak por canal (banco polifásico validado) y pico de muestra.
      - Detección de recorte multi-criterio y estado de certeza.
      - RMS, crest factor por canal, correlación de fase y pérdida mono.
      - TT DR14 de referencia (calibrado) por canal.
      - Sonoridad integrada BS.1770-4.
      - Espectro de potencia por canal + Mid + Side, hum 50/60 Hz por canal.
      - Piso de ruido por bloques y análisis de DC por ventanas múltiples.
      - Transitorios por canal con ventanas activas.
    """

    BLOCK_FRAMES = 262144  # 262144 frames x N canales en float64 (memoria acotada)

    def __init__(self):
        self._sha_cache: Dict[str, str] = {}

    # ------------------------------------------------------------------ IO
    def get_file_info(self, path: Path):
        try:
            return sf.info(str(path))
        except Exception:
            return None

    @staticmethod
    def get_file_size(path: Path) -> int:
        try:
            return int(Path(path).stat().st_size)
        except OSError:
            return 0

    def get_file_hash(self, path: Path) -> str:
        try:
            st = os.stat(path)
            key = f"{Path(path).resolve()}|{st.st_size}|{st.st_mtime_ns}"
        except OSError:
            key = None
        if key and key in self._sha_cache:
            return self._sha_cache[key]
        digest = sha256_file(Path(path))
        if key:
            self._sha_cache[key] = digest
        return digest

    def validate_input(self, path: Path, info) -> Tuple[bool, str]:
        ext = Path(path).suffix.lower()
        if ext not in ACCEPTED_EXTENSIONS:
            return False, (f"Formato no aceptado: '{ext}'. Sólo .wav y .flac son "
                           f"admitidos como entrada.")
        if info is None:
            return False, "No se pudo leer la información del archivo (sf.info falló)."
        sr = int(getattr(info, "samplerate", 0) or 0)
        if sr <= 0:
            return False, "Frecuencia de muestreo ilegible."
        if sr < MIN_SAMPLE_RATE:
            return False, (f"Sample rate {sr} Hz < {MIN_SAMPLE_RATE} Hz. No se aplica "
                           f"upsampling artificial: archivo rechazado.")
        subtype = str(getattr(info, "subtype", "") or "")
        if subtype not in BITS_BY_SUBTYPE and "PCM" not in subtype:
            return False, f"Subtipo no soportado: {subtype}"
        if int(getattr(info, "frames", 0) or 0) <= 0:
            return False, "Archivo sin muestras de audio (0 frames)."
        return True, "OK"

    def iter_blocks(self, path: Path, blocksize: Optional[int] = None):
        """Itera bloques (frames, canales) float64 SIN cargar la pista completa."""
        bs = int(blocksize or self.BLOCK_FRAMES)
        with sf.SoundFile(str(path), mode="r") as fh:
            while True:
                block = fh.read(bs, dtype="float64", always_2d=True)
                if block.size == 0:
                    break
                yield block
                if len(block) < bs:
                    break

    # ------------------------------------------------------- metadatos
    @staticmethod
    def _flac_tags_pure_python(path: Path) -> Dict[str, str]:
        """Lee VORBIS_COMMENT de un FLAC sin dependencias externas."""
        tags: Dict[str, str] = {}
        with open(path, "rb") as fh:
            if fh.read(4) != b"fLaC":
                return tags
            while True:
                header = fh.read(4)
                if len(header) != 4:
                    break
                is_last = bool(header[0] & 0x80)
                btype = header[0] & 0x7F
                length = int.from_bytes(header[1:4], "big")
                if btype == 4:
                    body = fh.read(length)
                    if len(body) < 8:
                        return tags
                    pos = 0
                    vlen = int.from_bytes(body[pos:pos + 4], "little")
                    pos += 4 + vlen
                    if pos + 4 > len(body):
                        return tags
                    n = int.from_bytes(body[pos:pos + 4], "little")
                    pos += 4
                    for _ in range(n):
                        if pos + 4 > len(body):
                            break
                        clen = int.from_bytes(body[pos:pos + 4], "little")
                        pos += 4
                        raw = body[pos:pos + clen]
                        pos += clen
                        try:
                            text = raw.decode("utf-8", errors="replace")
                        except Exception:
                            continue
                        if "=" in text:
                            k, v = text.split("=", 1)
                            k = k.strip().upper()
                            if k and v.strip():
                                tags[k] = v.strip()
                    return tags
                fh.seek(length, os.SEEK_CUR)
                if is_last:
                    break
        return tags

    @staticmethod
    def _wav_tags_pure_python(path: Path) -> Dict[str, str]:
        """Lee el chunk LIST/INFO de un WAV (INAM, IART, IPRD, ICRD, IGNR...)."""
        tags: Dict[str, str] = {}
        mapping = {
            "INAM": "TITLE", "IART": "ARTIST", "IPRD": "ALBUM", "ICRD": "DATE",
            "IGNR": "GENRE", "ITRK": "TRACKNUMBER", "IPRT": "TRACKNUMBER",
            "ICMT": "COMMENT", "ISFT": "ENCODER", "IENG": "ENGINEER",
            "ICOP": "COPYRIGHT", "ISRC": "ISRC", "IAS1": "ARTIST",
            "IALB": "ALBUM", "ITIT": "TITLE", "IYER": "DATE",
        }
        try:
            with open(path, "rb") as fh:
                head = fh.read(12)
                if len(head) < 12 or head[:4] not in (b"RIFF", b"RF64") or head[8:12] != b"WAVE":
                    return tags
                while True:
                    cid = fh.read(4)
                    if len(cid) < 4:
                        break
                    size_raw = fh.read(4)
                    if len(size_raw) < 4:
                        break
                    size = int.from_bytes(size_raw, "little")
                    if cid == b"LIST":
                        body = fh.read(size)
                        if len(body) >= 4 and body[:4] == b"INFO":
                            pos = 4
                            while pos + 8 <= len(body):
                                sid = body[pos:pos + 4]
                                slen = int.from_bytes(body[pos + 4:pos + 8], "little")
                                pos += 8
                                raw = body[pos:pos + slen]
                                pos += slen + (slen & 1)
                                key = sid.decode("latin-1", errors="replace").upper()
                                if key in mapping:
                                    val = raw.rstrip(b"\x00").decode("utf-8", errors="replace").strip()
                                    if val:
                                        tags[mapping[key]] = val
                        else:
                            fh.seek(size + (size & 1), os.SEEK_CUR)
                    else:
                        fh.seek(size + (size & 1), os.SEEK_CUR)
        except Exception:
            return tags
        return tags

    def extract_embedded_tags(self, path: Path) -> Dict[str, str]:
        ext = Path(path).suffix.lower()
        try:
            if ext == ".flac":
                tags = self._flac_tags_pure_python(Path(path))
                if tags:
                    return tags
                if HAS_METAFLAC:
                    return self._tags_via_metaflac(Path(path))
                return {}
            if ext == ".wav":
                return self._wav_tags_pure_python(Path(path))
        except Exception:
            return {}
        return {}

    @staticmethod
    def _tags_via_metaflac(path: Path) -> Dict[str, str]:
        tags: Dict[str, str] = {}
        try:
            res = subprocess.run(["metaflac", "--export-tags-to=-", str(path)],
                                 capture_output=True, text=True, timeout=20,
                                 stdin=subprocess.DEVNULL)
            if res.returncode != 0:
                return {}
            for line in res.stdout.splitlines():
                if "=" in line:
                    k, v = line.split("=", 1)
                    if k.strip() and v.strip():
                        tags[k.strip().upper()] = v.strip()
        except Exception:
            return {}
        return tags

    @staticmethod
    def extract_identity_from_tags(tags: Dict) -> Dict[str, str]:
        if not isinstance(tags, dict):
            tags = {}
        def g(*keys):
            for k in keys:
                v = tags.get(k)
                if v:
                    return str(v).strip()
            return ""
        return {
            "artist": g("ARTIST", "ALBUMARTIST"),
            "title": g("TITLE"),
            "album": g("ALBUM"),
            "album_artist": g("ALBUMARTIST", "ALBUM_ARTIST"),
            "track_number": g("TRACKNUMBER", "TRACK"),
            "date": g("DATE", "YEAR"),
            "genre": g("GENRE"),
            "isrc": g("ISRC"),
        }

    def read_lateral_sidecar(self, audio_path: Path) -> Dict[str, str]:
        """
        Sidecar JSON lateral (<stem>.json): sólo rellena huecos de identidad.
        Se ignoran los informes propios para no crear bucles de retroalimentación.
        """
        sidecar = Path(audio_path).with_suffix(".json")
        if not sidecar.exists():
            return {}
        try:
            with open(sidecar, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except Exception:
            return {}
        if not isinstance(data, dict):
            return {}
        tool = data.get("tool")
        if isinstance(tool, dict) and tool.get("name") in (TOOL_NAME, "mvsep_prep_v2"):
            return {}
        has_extractor = bool(data.get("sgm_extractor_version"))
        has_schema = str(data.get("sidecar_schema", "")).startswith("sgm")
        has_io = bool(data.get("source_file")) and bool(data.get("output_file"))
        identity_keys = ["track_artist", "track_title", "album", "album_artist"]
        identity_count = sum(1 for k in identity_keys if data.get(k))
        if not (has_extractor or has_schema or has_io or identity_count >= 2):
            return {}
        def s(key):
            v = data.get(key, "")
            return "" if v is None else str(v).strip()
        return {
            "artist": s("track_artist"), "title": s("track_title"),
            "album": s("album"), "album_artist": s("album_artist"),
            "track_number": s("track_number"), "date": s("date"),
            "genre": s("genre"), "isrc": s("isrc"),
        }

    # ------------------------------------------------------- análisis
    def analyze_full(self, path: Path, light: bool = False) -> Dict[str, Any]:
        """Análisis completo en una sola pasada por bloques."""
        path = Path(path)
        result: Dict[str, Any] = {
            "status": "ERROR", "reason": "",
            "file": {}, "audio_info": {}, "integrity": {}, "spectrum": {},
            "spectrum_per_channel": {}, "spectrum_mid": {}, "spectrum_side": {},
            "dynamics": {}, "stereo_dynamics": {}, "hum": {}, "hum_per_channel": {},
            "noise_floor_db": None, "dc_analysis": {}, "tags": {}, "identity": {},
            "computed": {}, "mono_source": False, "channel_names": [],
        }
        info = self.get_file_info(path)
        size_bytes = self.get_file_size(path)
        result["file"] = {
            "path": str(path.absolute()),
            "name": path.name,
            "ext": path.suffix.lower(),
            "size_bytes": size_bytes,
            "size_mb": _round_or_none(size_bytes / (1024 * 1024), 4),
            "sha256": self.get_file_hash(path),
        }
        valid, reason = self.validate_input(path, info)
        if not valid:
            result["status"] = "REJECTED"
            result["reason"] = reason
            return result

        fs = int(info.samplerate)
        n_ch = int(info.channels)
        frames = int(info.frames)
        subtype = str(info.subtype)
        result["audio_info"] = {
            "samplerate": fs,
            "subtype": subtype,
            "channels": n_ch,
            "duration": _round_or_none(float(info.duration), 4),
            "format": str(info.format),
            "frames": frames,
            "bits": BITS_BY_SUBTYPE.get(subtype, None),
            "is_float": subtype in FLOAT_SUBTYPES,
            "is_pcm_integer": subtype in PCM_SUBTYPES,
            "endian": getattr(info, "endian", None),
        }
        result["mono_source"] = (n_ch == 1)
        result["channel_names"] = ["L", "R"] if n_ch >= 2 else ["M"]

        bank = build_polyphase_tp_bank()
        tp = TruePeakMeter(n_ch, bank)
        sp = SamplePeakMeter(n_ch)
        clip = ClippingDetector(n_ch)
        dc = DCMeter(n_ch, fs)
        dr = TTDRMeter(n_ch, fs)
        loud = LoudnessMeter(n_ch, fs)
        noise = NoiseFloorMeter(n_ch, fs)
        trans = TransientMeter(n_ch, fs)
        stereo = StereoAccumulator(n_ch)
        spec = SpectralAccumulator(n_ch, fs, frames)
        minv = np.full(n_ch, np.inf, dtype=np.float64)
        maxv = np.full(n_ch, -np.inf, dtype=np.float64)

        try:
            for block in self.iter_blocks(path):
                tp.push(block)
                sp.push(block)
                clip.push(block)
                dc.push(block)
                dr.push(block)
                loud.push(block)
                noise.push(block)
                trans.push(block)
                stereo.push(block)
                spec.push(block)
                minv = np.minimum(minv, np.min(block, axis=0))
                maxv = np.maximum(maxv, np.max(block, axis=0))
        except Exception as exc:
            result["status"] = "ERROR"
            result["reason"] = f"Error leyendo audio: {exc}"
            return result

        tp_peaks = tp.finish()
        sp_peaks = sp.peaks
        dc_res = dc.finish()
        # RMS de la componente AC por canal (DC eliminado): distingue una
        # señal constante de una onda musical.
        ac_rms = np.zeros(n_ch, dtype=np.float64)
        per_ch_rms_lin = []
        for c in range(n_ch):
            r = stereo._sum_sq[c] / max(1, stereo._n)
            mu = float(dc_res["per_channel"][c]["mean_linear"]) if dc_res["per_channel"] else 0.0
            per_ch_rms_lin.append(math.sqrt(max(r, 0.0)))
            ac_rms[c] = math.sqrt(max(r - mu * mu, 0.0))
        clipping = clip.result(sp_peaks, ac_rms)
        dr_res = dr.finish()
        lufs = loud.finish()
        noise_res = noise.finish()
        trans_res = trans.finish()
        stereo_res = stereo.finish()
        freqs, psum = spec.spectrum()

        # --- Integridad por canal -----------------------------------------
        names = result["channel_names"]
        per_channel: Dict[str, Any] = {}
        for c in range(n_ch):
            name = names[c] if c < len(names) else f"ch{c+1}"
            mu = float(dc_res["per_channel"][c]["mean_linear"]) if dc_res["per_channel"] else 0.0
            ch_clip = clipping["per_channel"][c] if c < len(clipping["per_channel"]) else {}
            runs = int(ch_clip.get("peak_level_plateaus", 0))
            per_channel[f"ch{c+1}"] = {
                "label": name,
                "sample_peak_db": _round_or_none(_db(sp_peaks[c]), 4),
                "sample_peak_linear": float(sp_peaks[c]),
                "true_peak_db": _round_or_none(_db(tp_peaks[c]), 4),
                "true_peak_linear": float(tp_peaks[c]),
                "inter_sample_peak_over_db": _round_or_none(
                    _db(tp_peaks[c]) - _db(sp_peaks[c])
                    if (_db(tp_peaks[c]) is not None and _db(sp_peaks[c]) is not None) else None, 4),
                "clip_status": ch_clip.get("status", "NO_CLIPPING_EVIDENCE"),
                "clip_detail": ch_clip.get("detail", ""),
                "peak_level_plateaus": int(runs),
                "low_level_plateaus": int(ch_clip.get("low_level_plateaus", 0)),
                "consecutive_clipped_samples": int(runs),
                "fullscale_hits": int(ch_clip.get("fullscale_hits", 0)),
                "dc_offset_linear": mu,
                "dc_offset_db": _round_or_none(_db(mu), 4),
                "min_sample": float(minv[c]) if math.isfinite(minv[c]) else 0.0,
                "max_sample": float(maxv[c]) if math.isfinite(maxv[c]) else 0.0,
                "rms_db": None,
                "crest_db": None,
            }
        for c, val in enumerate(stereo_res["per_channel_rms_db"]):
            key = f"ch{c+1}"
            if key in per_channel:
                per_channel[key]["rms_db"] = val
        for c, val in enumerate(stereo_res["per_channel_crest_db"]):
            key = f"ch{c+1}"
            if key in per_channel:
                per_channel[key]["crest_db"] = val

        result["integrity"] = {
            "per_channel": per_channel,
            "true_peak_max": _round_or_none(_db(float(np.max(tp_peaks))) if np.max(tp_peaks) > 0 else None, 4),
            "sample_peak_max": _round_or_none(_db(float(np.max(sp_peaks))) if np.max(sp_peaks) > 0 else None, 4),
            "true_peak_method": TP_METHOD_LABEL,
            "true_peak_oversample": TP_OVERSAMPLE,
            "clipping": clipping,
        }

        # --- Espectro -------------------------------------------------------
        result["spectrum"] = _analyze_spectrum(freqs, np.sum(psum, axis=1), fs)
        result["spectrum"]["analysis_domain"] = "power_sum_of_channels"
        for c in range(n_ch):
            name = names[c] if c < len(names) else f"ch{c+1}"
            result["spectrum_per_channel"][name] = _analyze_spectrum(freqs, psum[:, c], fs)
        if n_ch >= 2:
            # Mid/Side espectral: se reconstruye de los canales en el dominio
            # temporal durante el streaming, por lo que se aproxima del
            # promedio/resta de potencias cruzadas ya acumuladas. Para evitar
            # aproximaciones, se recalcula con una segunda pasada ligera.
            mid_spec, side_spec = self._mid_side_spectrum(path, fs, n_ch)
            result["spectrum_mid"] = _analyze_spectrum(*mid_spec, fs) if mid_spec is not None else {}
            result["spectrum_side"] = _analyze_spectrum(*side_spec, fs) if side_spec is not None else {}

        # --- Hum (por canal y conjunto) -------------------------------------
        for c in range(n_ch):
            name = names[c] if c < len(names) else f"ch{c+1}"
            result["hum_per_channel"][name] = {
                "50Hz": _analyze_hum(freqs, psum[:, c], 50.0),
                "60Hz": _analyze_hum(freqs, psum[:, c], 60.0),
            }
        result["hum"] = {
            "50Hz": _analyze_hum(freqs, np.sum(psum, axis=1), 50.0),
            "60Hz": _analyze_hum(freqs, np.sum(psum, axis=1), 60.0),
        }

        # --- Dinámica --------------------------------------------------------
        result["dynamics"] = {
            "dr14": dr_res["per_channel_dr"],
            "dr14_avg": dr_res["dr_avg"],
            "dr14_official_int": dr_res["dr_official_int"],
            "dr_metric": dr_res["method"],
            "dr_blocks": dr_res["blocks"],
            "loudness_lufs": lufs,
            "loudness_method": "ITU-R BS.1770-4 (K-weighting, 400 ms / 75%, gates -70 y -10)",
            "transients": trans_res,
        }
        result["stereo_dynamics"] = stereo_res
        result["noise_floor_db"] = noise_res["db"]
        result["noise_floor"] = noise_res

        # --- DC ---------------------------------------------------------------
        dc_per = dc_res["per_channel"]
        # La fracción sub-graves EXCLUYE el bin DC y su fuga de ventana (>= 5 Hz):
        # de lo contrario un DC constante se contaría a sí mismo como "subs-bajo".
        df_hz = float(freqs[1] - freqs[0]) if len(freqs) > 1 else 1.0
        sub_lo = max(5.0, 3.0 * df_hz)
        mask_sub = (freqs >= sub_lo) & (freqs < 20.0)
        mask_above = freqs >= sub_lo
        sub_bass_per_ch = []
        for c in range(n_ch):
            den = float(np.sum(psum[mask_above, c]))
            if den > 0 and np.any(mask_sub):
                sub_bass_per_ch.append(round(float(np.sum(psum[mask_sub, c]) / den), 8))
            else:
                sub_bass_per_ch.append(None)
        dc_verdicts = []
        for c in range(n_ch):
            entry = dc_per[c] if c < len(dc_per) else None
            mu = float(entry["mean_linear"]) if entry else 0.0
            spread = float(entry["relative_spread"]) if entry else 0.0
            stable = bool(entry and entry["sign_consistent"] and spread <= DC_STABILITY_MAX_SPREAD)
            significant = abs(mu) >= DC_SIGNIFICANT_LINEAR
            sub_frac = sub_bass_per_ch[c]
            sub_energy_high = bool(sub_frac is not None and sub_frac > DC_SUBBASS_ENERGY_MAX)
            if not significant:
                verdict = "NO_OP_INSIGNIFICANT"
            elif not stable:
                verdict = "NO_OP_NOT_CONSTANT"
            elif sub_energy_high:
                verdict = "NO_OP_SUBBASS_DOMINANT"
            else:
                verdict = "CANDIDATE_CONSTANT_DC"
            # Interacción: ¿el desplazamiento afecta la onda de forma medible?
            interaction = _db(abs(mu))
            if interaction is not None and interaction < DC_INTERACTION_FLOOR_DB:
                if verdict == "CANDIDATE_CONSTANT_DC":
                    verdict = "NO_OP_BELOW_INTERACTION_FLOOR"
            dc_verdicts.append({
                "channel": names[c] if c < len(names) else f"ch{c+1}",
                "mean_linear": mu,
                "mean_db": _round_or_none(_db(mu), 4),
                "stable_constant": stable,
                "relative_spread": round(spread, 6),
                "significant": significant,
                "sub_bass_power_fraction_below_20hz": sub_frac,
                "verdict": verdict,
            })
        result["dc_analysis"] = {
            "windows_seconds": SEG_DC_SECONDS,
            "per_channel": dc_verdicts,
            "method": ("medias por ventanas contiguas de 1 s + dispersión relativa + "
                       "fracción de potencia espectral en la banda subsónica "
                       f"({sub_lo:.1f}-20 Hz, excluye el bin DC)"),
            "thresholds": {
                "insignificant_linear": DC_INSIGNIFICANT_LINEAR,
                "significant_linear": DC_SIGNIFICANT_LINEAR,
                "stability_max_relative_spread": DC_STABILITY_MAX_SPREAD,
                "sub_bass_max_power_fraction": DC_SUBBASS_ENERGY_MAX,
            },
        }

        # --- Tags / identidad -------------------------------------------------
        tags = self.extract_embedded_tags(path)
        result["tags"] = tags if isinstance(tags, dict) else {}
        result["identity"] = self.extract_identity_from_tags(result["tags"])
        sidecar = self.read_lateral_sidecar(path)
        if sidecar:
            for key in ("artist", "title", "album", "album_artist",
                        "track_number", "date", "genre", "isrc"):
                if not result["identity"].get(key) and sidecar.get(key):
                    result["identity"][key] = sidecar[key]

        # --- Campos computados -------------------------------------------------
        tp_max = result["integrity"]["true_peak_max"]
        sp_max = result["integrity"]["sample_peak_max"]
        result["computed"] = {
            "peak_dbfs": sp_max,
            "true_peak_dbtp": tp_max,
            "headroom_db": _round_or_none(-tp_max, 4) if tp_max is not None else None,
            "duration_seconds": result["audio_info"]["duration"],
            "needs_src": fs > TARGET_SAMPLE_RATE,
            "excess_dbfs_over_fullscale": _round_or_none(
                max(0.0, sp_max) if sp_max is not None else None, 4),
        }
        result["status"] = "OK"
        return result

    # --------------------------------------------------- Mid/Side spectum
    def _mid_side_spectrum(self, path: Path, fs: int, n_ch: int):
        """Segunda pasada ligera para el espectro real de Mid y Side."""
        if n_ch < 2:
            return None, None
        nperseg = STFT_FFT_SIZE if fs <= 96000 else (8192 if fs <= 192000 else 16384)
        info = self.get_file_info(path)
        total = int(getattr(info, "frames", 0) or 0)
        need = int(math.ceil(max(total, 1) / max(1, MAX_SPECTRAL_FRAMES)))
        hop = max(nperseg // 2, need)
        win = np.hanning(nperseg)
        psum_mid = None
        psum_side = None
        count = 0
        seen = 0
        buf = None
        try:
            for block in self.iter_blocks(path, blocksize=max(self.BLOCK_FRAMES, hop * 4)):
                buf = block if buf is None else np.concatenate([buf, block], axis=0)
                pos = 0
                while pos + nperseg <= len(buf):
                    if (seen % hop) == 0:
                        seg = buf[pos:pos + nperseg]
                        mid = 0.5 * (seg[:, 0] + seg[:, 1])
                        side = 0.5 * (seg[:, 0] - seg[:, 1])
                        fm = np.abs(np.fft.rfft(mid * win)) ** 2
                        fsv = np.abs(np.fft.rfft(side * win)) ** 2
                        psum_mid = fm if psum_mid is None else psum_mid + fm
                        psum_side = fsv if psum_side is None else psum_side + fsv
                        count += 1
                    seen += hop
                    pos += hop
                buf = buf[pos:].copy() if pos < len(buf) else None
        except Exception:
            return None, None
        if psum_mid is None or count == 0:
            return None, None
        freqs = np.fft.rfftfreq(nperseg, d=1.0 / fs)
        return (freqs, psum_mid / count), (freqs, psum_side / count)

    # ------------------------------------------------- quick integrity
    @staticmethod
    def measure_quick_integrity(data: np.ndarray, fs: int) -> Dict[str, Any]:
        """
        Medición de integridad sobre un buffer en memoria (post-proceso),
        en bloques, sin copiar la señal completa.
        """
        x = np.asarray(data)
        if x.ndim == 1:
            x = x[:, None]
        n_ch = x.shape[1]
        bank = build_polyphase_tp_bank()
        tp = TruePeakMeter(n_ch, bank)
        sp = SamplePeakMeter(n_ch)
        clip = ClippingDetector(n_ch)
        dc = DCMeter(n_ch, fs)
        step = 262144
        for start in range(0, len(x), step):
            blk = x[start:start + step]
            tp.push(np.asarray(blk, dtype=np.float64))
            sp.push(np.asarray(blk, dtype=np.float64))
            clip.push(np.asarray(blk, dtype=np.float64))
            dc.push(np.asarray(blk, dtype=np.float64))
        tp_peaks = tp.finish()
        dc_res = dc.finish()
        per_ch = {}
        for c in range(n_ch):
            per_ch[f"ch{c+1}"] = {
                "sample_peak_db": _round_or_none(_db(sp.peaks[c]), 4),
                "sample_peak_linear": float(sp.peaks[c]),
                "true_peak_db": _round_or_none(_db(tp_peaks[c]), 4),
                "true_peak_linear": float(tp_peaks[c]),
                "dc_offset_linear": float(dc_res["per_channel"][c]["mean_linear"]),
                "dc_offset_db": _round_or_none(_db(dc_res["per_channel"][c]["mean_linear"]), 4),
            }
        return {
            "per_channel": per_ch,
            "true_peak_max": _round_or_none(_db(float(np.max(tp_peaks))) if np.max(tp_peaks) > 0 else None, 4),
            "sample_peak_max": _round_or_none(_db(float(np.max(sp.peaks))) if np.max(sp.peaks) > 0 else None, 4),
            "clipping": clip.result(sp.peaks, None),
            "worst_dc_linear": float(max((abs(v["dc_offset_linear"]) for v in per_ch.values()), default=0.0)),
            "per_channel_dc": [float(v["dc_offset_linear"]) for v in per_ch.values()],
        }


# =============================================================================
# MÓDULO 2 — DECISION_ENGINE
# =============================================================================
class DecisionEngine:
    """
    Genera un plan determinista SIN modificar audio.

    Reglas (intervención cero por defecto):
      SRC  : 44.1 kHz -> NO_OP | > 44.1 kHz -> DOWNSAMPLE | < 44.1 kHz -> REJECT
      DC   : sólo si el desplazamiento es constante, significativo y no
             explicable por contenido subsónico; en caso ambiguo -> NO_OP.
      GAIN : NO_OP salvo que la exportación a PCM entero vaya a recortar.
             Nunca se amplifica. Nunca se persigue un objetivo de dBTP.
      FORMATO: preserva la resolución nativa; sólo reduce si el tamaño real
             medido excede el techo operativo.
      Todos los diagnósticos (RMS/LUFS/DR/crest/espectro/género/transitorios)
      son informativos y NUNCA disparan procesamiento.
    """

    def __init__(self, size_limit_bytes: int = OPERATIONAL_SIZE_LIMIT_BYTES):
        self.size_limit_bytes = int(size_limit_bytes)

    # ---------------------------------------------------------------- SRC
    @staticmethod
    def decide_src(analysis: Dict[str, Any]) -> Dict[str, Any]:
        fs = int(analysis.get("audio_info", {}).get("samplerate") or 0)
        if fs == TARGET_SAMPLE_RATE:
            return {"decision": "NO_OP", "source_sr": fs, "target_sr": TARGET_SAMPLE_RATE,
                    "reason": "La fuente ya está a 44.1 kHz: no se aplica SRC.",
                    "epistemic": "VERIFIED_FACT"}
        if fs > TARGET_SAMPLE_RATE:
            return {"decision": "DOWNSAMPLE", "source_sr": fs, "target_sr": TARGET_SAMPLE_RATE,
                    "reason": (f"Fuente a {fs} Hz > 44.1 kHz: se requiere conversión de "
                               f"frecuencia de muestreo a 44.1 kHz con filtro antialias "
                               f"validado."),
                    "epistemic": "VERIFIED_FACT"}
        return {"decision": "REJECT", "source_sr": fs, "target_sr": TARGET_SAMPLE_RATE,
                "reason": (f"Fuente a {fs} Hz < 44.1 kHz: se rechaza sin upsampling "
                           f"artificial (R9)."),
                "epistemic": "VERIFIED_FACT"}

    # ----------------------------------------------------------------- DC
    @staticmethod
    def decide_dc_correction(analysis: Dict[str, Any]) -> Dict[str, Any]:
        dc = analysis.get("dc_analysis", {}) or {}
        per_ch = dc.get("per_channel", []) or []
        affected = [d["channel"] for d in per_ch if d.get("verdict") == "CANDIDATE_CONSTANT_DC"]
        ambiguous = [d["channel"] for d in per_ch
                     if d.get("verdict") in ("NO_OP_NOT_CONSTANT", "NO_OP_SUBBASS_DOMINANT",
                                             "NO_OP_BELOW_INTERACTION_FLOOR")]
        if affected:
            means = {d["channel"]: d["mean_linear"] for d in per_ch if d["channel"] in affected}
            return {
                "decision": "CORRECT",
                "method": "mean_subtraction_float64_per_affected_channel",
                "affected_channels": affected,
                "means_linear": means,
                "reason": ("Desplazamiento DC constante y significativo confirmado por "
                           "múltiples ventanas y descartada la explicación subsónica; se "
                           "resta la media aritmética en float64 SOLO en los canales "
                           "afectados."),
                "epistemic": "EXPERIMENTAL_RESULT",
            }
        if ambiguous:
            return {
                "decision": "NO_OP",
                "method": "none",
                "affected_channels": [],
                "reason": ("Evidencia de DC ambigua en: " + ", ".join(ambiguous) +
                           ". Se elige NO_OP y se reporta la sospecha."),
                "epistemic": "UNKNOWN",
            }
        return {"decision": "NO_OP", "method": "none", "affected_channels": [],
                "reason": "Sin desplazamiento DC constante y significativo.",
                "epistemic": "VERIFIED_FACT"}

    # --------------------------------------------------------------- GAIN
    @staticmethod
    def decide_gain(analysis_working: Dict[str, Any],
                    export_subtype: str,
                    tp_linear: Optional[float] = None,
                    sp_linear: Optional[float] = None) -> Dict[str, Any]:
        """
        Sólo atenúa (nunca amplifica) y sólo si la exportación a PCM entero
        recortaría inevitablemente. En float no hay recorte: NO_OP.

        RONDA 2 / P3: para decidir si habrá recorte en PCM entero, SÓLO
        importa el pico de muestra (sp_linear). El True Peak (tp_linear)
        es diagnóstico y no debe gatillar atenuación.
        """
        if export_subtype in FLOAT_SUBTYPES:
            return {"decision": "NO_OP", "gain_db": 0.0,
                    "reason": ("Exportación en coma flotante: no existe recorte de "
                               "entero y no se aplica ganancia."),
                    "epistemic": "VERIFIED_FACT"}
        
        integrity = analysis_working.get("integrity", {}) or {}
        
        if sp_linear is None:
            sp_linear = integrity.get("sample_peak_max")
            sp_linear = 10 ** (sp_linear / 20.0) if sp_linear is not None else None
            
        peak = sp_linear if sp_linear is not None else 0.0

        if peak <= 1.0:
            peak_db = _db(peak) if peak > 0 else -math.inf
            peak_str = f"{peak_db:+.4f}" if math.isfinite(peak_db) else "-inf"
            return {"decision": "NO_OP", "gain_db": 0.0,
                    "peak_linear_considered": peak,
                    "reason": f"El pico máximo ({peak_str} dBFS) no excede 0 dBFS: no se requiere atenuación.",
                    "epistemic": "VERIFIED_FACT"}
        
        needed_db = -20.0 * math.log10(peak)
        safe_db = needed_db - 0.0005
        return {
            "decision": "APPLY",
            "gain_db": round(safe_db, 6),
            "peak_linear_considered": peak,
            "reason": (f"El material excede 0 dBFS ({_db(peak):+.4f} dBFS) y la "
                       f"exportación es PCM entero: se aplica la atenuación mínima "
                       f"suficiente ({safe_db:+.6f} dB) para impedir recorte."),
            "epistemic": "THEORETICAL_DEDUCTION",
        }
    

    # ------------------------------------------------------------- FORMATO
    def decide_format(self, analysis: Dict[str, Any], working_subtype: str) -> Dict[str, Any]:
        """
        Plan inicial de formato expresado en SUBTIPOS explícitos.

        La decisión definitiva la toma el procesador midiendo el tamaño REAL
        del archivo escrito (nunca con una tasa de compresión asumida).
        """
        info = analysis.get("audio_info", {}) or {}
        src_subtype = str(info.get("subtype") or "")
        src_bits = int(info.get("bits") or BITS_BY_SUBTYPE.get(src_subtype, 24) or 24)
        src_format = str(info.get("format") or "").upper()
        frames = int(info.get("frames") or 0)
        channels = int(info.get("channels") or 1)
        size_bytes = int(analysis.get("file", {}).get("size_bytes") or 0)
        exact_src = int(info.get("samplerate") or 0) == TARGET_SAMPLE_RATE
        float_source = src_subtype in FLOAT_SUBTYPES

        if exact_src and src_subtype in (PCM_SUBTYPES | FLOAT_SUBTYPES):
            # Sin conversión: se preserva el contenedor y la profundidad nativos.
            if src_format == "FLAC" and src_subtype in ("PCM_16", "PCM_24"):
                prefer = ("FLAC", src_subtype)
            elif src_format in ("WAV", "WAVEX") and src_subtype in (
                    "PCM_16", "PCM_24", "PCM_32", "FLOAT", "DOUBLE"):
                prefer = ("WAV", src_subtype)
            elif src_subtype == "DOUBLE":
                prefer = ("WAV", "DOUBLE")
            elif src_subtype in FLOAT_SUBTYPES:
                # Contenedor no-WAV con floats: se conserva coma flotante.
                prefer = ("WAV", src_subtype)
            elif src_bits <= 16:
                prefer = ("FLAC", "PCM_16")
            elif src_bits <= 24:
                prefer = ("FLAC", "PCM_24")
            else:
                prefer = ("WAV", "PCM_32")
        else:
            # Hubo SRC: se reconstruye la señal; FLAC 24 conserva el rango útil
            # de 24 bits con contención de tamaño.
            prefer = ("FLAC", "PCM_24") if src_bits >= 24 else ("FLAC", "PCM_16")

        hierarchy = self._hierarchy(*prefer, float_source=float_source)
        return {
            "prefer_format": prefer[0],
            "prefer_subtype": prefer[1],
            "prefer_bits": BITS_BY_SUBTYPE.get(prefer[1], src_bits),
            "hierarchy": hierarchy,
            "size_limit_bytes": self.size_limit_bytes,
            "estimated": {
                "frames_at_target_sr": int(round(
                    frames * TARGET_SAMPLE_RATE / max(1, int(info.get("samplerate") or TARGET_SAMPLE_RATE)))),
                "channels": channels,
                "raw_bytes_per_second_at_prefer": channels *
                    (BITS_BY_SUBTYPE.get(prefer[1], 24) // 8) * TARGET_SAMPLE_RATE,
                "source_size_bytes": size_bytes,
            },
            "reason": (
                f"Se preserva la resolución nativa ({src_bits} bits, {src_format}, "
                f"{src_subtype}) porque no hay conversión de frecuencia de muestreo; "
                f"el tamaño real se verifica tras escribir."
                if exact_src else
                "Hubo conversión de frecuencia de muestreo: se escribe FLAC 24 bits y se "
                "verifica el tamaño REAL, descendiendo sólo si excede el techo operativo."),
            "epistemic": "VERIFIED_FACT",
        }

    @staticmethod
    def _hierarchy(fmt: str, subtype: str, float_source: bool = False) -> List[Tuple[str, str]]:
        """
        Jerarquía de descenso (máxima resolución viable primero), en subtipos.

        Reglas:
          - FLAC no admite 32 bits enteros en libsndfile: nunca se propone.
          - Una fuente FLOAT que cabe en el techo se conserva FLOAT (cero
            cuantización); sólo si excede el techo se convierte a PCM 24 con la
            atenuación mínima documentada.
          - Fuente PCM entera: nunca se promueve a mayor profundidad.
          - RONDA 3 / P4: FLAC PCM_24 se prueba antes de WAV PCM_16 para
            preservar la mayor resolución lossless que realmente quepa.
        """
        order: List[Tuple[str, str]] = []
        if float_source:
            order = [("WAV", "FLOAT"), ("WAV", "PCM_32"), ("WAV", "PCM_24"), ("FLAC", "PCM_24"), ("FLAC", "PCM_16"), ("WAV", "PCM_16")]
        elif fmt == "FLAC":
            if subtype == "PCM_24":
                order = [("FLAC", "PCM_24"), ("FLAC", "PCM_16"), ("WAV", "PCM_16")]
            else:
                order = [("FLAC", "PCM_16"), ("WAV", "PCM_16")]
        elif fmt == "WAV":
            order = [("WAV", subtype)]
            if subtype == "PCM_32":
                order += [("WAV", "PCM_24"), ("FLAC", "PCM_24"), ("FLAC", "PCM_16"), ("WAV", "PCM_16")]
            elif subtype == "PCM_24":
                order += [("FLAC", "PCM_24"), ("FLAC", "PCM_16"), ("WAV", "PCM_16")]
            else:
                order += [("FLAC", "PCM_16"), ("WAV", "PCM_16")]
        else:
            order = [("FLAC", "PCM_24"), ("FLAC", "PCM_16"), ("WAV", "PCM_16")]
        seen = set()
        out = []
        for item in order:
            if item not in seen:
                seen.add(item)
                out.append(item)
        return out

    # --------------------------------------------------------- BYPASS
    def decide_bit_exact_bypass(self, analysis: Dict[str, Any],
                                dc_decision: Dict[str, Any],
                                gain_decision: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Copia byte a byte cuando: 44.1 kHz, lossless aceptado, tamaño dentro del
        techo, sin corrección DC justificada y sin recorte en la exportación.
        """
        info = analysis.get("audio_info", {}) or {}
        file_info = analysis.get("file", {}) or {}
        sr = int(info.get("samplerate") or 0)
        fmt = str(info.get("format") or "").upper()
        size = int(file_info.get("size_bytes") or 0)
        subtype = str(info.get("subtype") or "")
        reasons = []
        ok = True
        if sr != TARGET_SAMPLE_RATE:
            ok = False
            reasons.append(f"sample rate {sr} Hz != 44100 Hz")
        if fmt not in LOSSLESS_FORMATS:
            ok = False
            reasons.append(f"contenedor {fmt} no aceptado como lossless de origen")
        if subtype not in PCM_SUBTYPES | FLOAT_SUBTYPES:
            ok = False
            reasons.append(f"subtipo {subtype} no soportado")
        if size <= 0 or size > self.size_limit_bytes:
            ok = False
            reasons.append(f"tamaño {size} bytes excede el techo de salida ({self.size_limit_bytes}); se re-encodeará para MVSEP")
        if dc_decision.get("decision") != "NO_OP":
            ok = False
            reasons.append("se requiere corrección DC")
        return {
            "eligible": bool(ok),
            "reason": ("Copia bit-exacta aplicable: nada que corregir y tamaño dentro del techo."
                       if ok else "No aplicable: " + "; ".join(reasons)),
            "checks": {
                "sample_rate_44100": sr == TARGET_SAMPLE_RATE,
                "lossless_format": fmt in LOSSLESS_FORMATS,
                "size_within_limit": 0 < size <= self.size_limit_bytes,
                "no_dc_correction": dc_decision.get("decision") == "NO_OP",
                "no_quantization_in_copy": True,
            },
            "sample_clipping_note": (
                "Copia verbatim: no hay cuantización ni re-encode, por lo que no "
                "puede aparecer recorte nuevo. El True Peak medido del original se "
                "reporta tal cual (es una propiedad del archivo, no del proceso)."
                if ok else ""),
            "epistemic": "VERIFIED_FACT",
        }

    # -------------------------------------------------------------- PLAN
    def build_plan(self, analysis: Dict[str, Any]) -> Dict[str, Any]:
        src = self.decide_src(analysis)
        dc = self.decide_dc_correction(analysis)
        info = analysis.get("audio_info", {}) or {}
        # Subtype de exportación previsto (para decidir si el recorte es posible)
        provisional = self.decide_format(analysis, str(info.get("subtype") or ""))
        export_subtype = str(provisional.get("prefer_subtype") or "PCM_24")
        gain = self.decide_gain(analysis, export_subtype)
        bypass = self.decide_bit_exact_bypass(analysis, dc)
        if bypass["eligible"]:
            # La copia verbatim no cuantiza: no se requiere ganancia de seguridad.
            gain = {"decision": "NO_OP", "gain_db": 0.0,
                    "reason": ("Copia bit-exacta: no hay cuantización ni conversión, "
                               "por lo que no se requiere atenuación alguna."),
                    "epistemic": "VERIFIED_FACT"}

        ops = []
        if src["decision"] == "DOWNSAMPLE":
            ops.append("SRC")
        if dc["decision"] == "CORRECT":
            ops.append("DC_CORRECTION")
        if gain["decision"] == "APPLY":
            ops.append("GAIN_ATTENUATION")
        if bypass["eligible"]:
            ops.append("BIT_EXACT_COPY")
        else:
            ops.append("ENCODE")

        diagnostics_only = {
            "dynamics_rms": "informativo: no dispara ninguna operación",
            "loudness_lufs": "informativo: no se persigue ningún objetivo de sonoridad",
            "dr_crest_factor": "informativo: no dispara compresión ni limitación",
            "spectrum_genre_era": "informativo/contextual",
            "transients": "informativo: no dispara limitación ni expansión",
            "hum_noise": "informativo: no se aplica reducción de ruido",
            "stereo_mid_side": "informativo: nunca se altera la imagen estéreo",
        }
        return {
            "status": "REJECT" if src["decision"] == "REJECT" else "ACCEPTED",
            "src_decision": src,
            "dc_decision": dc,
            "gain_decision": gain,
            "format_plan": provisional,
            "bypass_decision": bypass,
            "order_trace": ops,
            "diagnostics_only": diagnostics_only,
            "intervention_default": "ZERO",
            "epistemic": "THEORETICAL_DEDUCTION",
        }


# =============================================================================
# MÓDULO 3 — PROCESSOR_AND_AUDITOR
# =============================================================================
def build_resample_bank(up: int, taps_per_phase: int = 512, beta: float = 12.0,
                        cutoff_ratio: float = 0.4762) -> np.ndarray:
    """
    Banco polifásico explícito para remuestreo racional `up`/`down`.

    Para cada fase p = 0..up-1 se diseña una sinc de Kaiser con retardo
    fraccionario tau = p/up y corte `cutoff_ratio * 2 * fs_in`. En las rutas de
    downsample el corte se escala además por fs_out/fs_in, centrando la
    transición cerca de 21 kHz con el valor predeterminado 0.4762.

    Todas las fases aplican el filtro antialias completo, incluida la fase 0.
    La longitud efectiva se adapta a fs_in mediante `_src_taps_for_rate()` para
    evitar que la transición se ensanche en entradas de 176,4/192 kHz.
    Las respuestas medidas se documentan en el informe de validación adjunto;
    no se presume una atenuación fija en todo el eje de frecuencias.
    """
    if taps_per_phase % 2 != 0:
        raise ValueError("taps_per_phase debe ser par")
    from scipy.special import i0
    half = taps_per_phase // 2
    bank = np.zeros((taps_per_phase, up), dtype=np.float64)
    offsets = np.arange(taps_per_phase, dtype=np.float64) - (half - 1)
    for p in range(up):
        # RONDA 1 / P2: la fase 0 NO es un delta en un resampler descendente.
        # Con tau=0 el filtro sinc centrado en la rejilla reproduce el filtro
        # antialias completo, igual que las demás fases. La versión anterior
        # ponía bank[half-1, 0] = 1.0 y saltaba el filtro en 1/up de las
        # muestras de salida, generando aliasing en esas posiciones.
        tau = p / float(up)
        d = offsets - tau
        u = np.clip(d / float(half), -1.0, 1.0)
        w = i0(beta * np.sqrt(1.0 - u * u)) / i0(beta)
        hp = np.sinc(2.0 * cutoff_ratio * d) * w
        total = float(np.sum(hp))
        if total != 0.0:
            hp /= total
        bank[:, p] = hp
    return bank


def _polyphase_rows(p_buf: np.ndarray, starts: np.ndarray, phases: np.ndarray,
                    bank: np.ndarray, up: int, chunk_rows: int = 16384) -> np.ndarray:
    """
    Aplica el banco polifásico a ventanas de `p_buf` (buffer de entrada ya
    delimitado con el contexto necesario). `starts` son los índices de inicio
    de ventana dentro de `p_buf` y `phases` la fase (0..up-1) de cada fila.
    Devuelve una matriz (filas, canales).
    """
    from numpy.lib.stride_tricks import sliding_window_view
    K = bank.shape[0]
    n_rows = len(starts)
    n_ch = p_buf.shape[1]
    out = np.zeros((n_rows, n_ch), dtype=np.float64)
    win = sliding_window_view(p_buf, K, axis=0)      # (filas válidas, C, K)
    n_win = win.shape[0]
    for ph in range(up):
        sel = np.flatnonzero(phases == ph)
        if sel.size == 0:
            continue
        w = bank[:, ph]
        for r0 in range(0, sel.size, chunk_rows):
            part = sel[r0:r0 + chunk_rows]
            idx = starts[part]
            valid = (idx >= 0) & (idx < n_win)
            if not np.any(valid):
                continue
            sub = win[idx[valid]]                      # (m, C, K)
            if n_ch == 1:
                out[part[valid], 0] = sub[:, 0, :] @ w
            else:
                out[part[valid]] = np.einsum('mck,k->mc', sub, w, optimize=True)
    return out


def _src_taps_for_rate(fs_in: int, base_taps: int = 512) -> int:
    """Mantiene la transición validada a 96 kHz al aumentar la frecuencia de entrada.

    A 176,4/192 kHz el mismo número de coeficientes ensancha demasiado la
    transición alrededor de Nyquist. Escalar la longitud con fs_in conserva la
    construcción del filtro y acota el cambio a su dimensión temporal.
    """
    base = max(8, int(base_taps))
    taps = max(base, int(math.ceil(base * float(fs_in) / 96000.0)))
    return taps + (taps % 2)


def polyphase_resample(x: np.ndarray, fs_in: int, fs_out: int,
                       taps_per_phase: int = 512, beta: float = 12.0,
                       cutoff_ratio: float = 0.4762,
                       chunk_rows: int = 16384) -> Tuple[np.ndarray, Dict[str, Any]]:
    """
    Remuestreo racional polifásico explícito en float64, vectorizado.

    y[t] = sum_k bank[k, p_t] * x[n_t - (M-1) + k],  m_t = t*down,
    n_t = m_t // up, p_t = m_t % up,  M = taps_per_phase // 2

    - Resultado determinista y reproducible (misma entrada -> mismo bit a bit).
    - Memoria acotada: nunca materializa la señal alzada en frecuencia.
    - Nº de tramas = ceil(N_in * up / down) (regla de redondeo matemáticamente
      justificada y verificada).
    """
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 1:
        x = x[:, None]
    g = math.gcd(int(fs_in), int(fs_out))
    up = int(fs_out) // g
    down = int(fs_in) // g
    if up == 1 and down == 1:
        return x.copy(), {"engine": "none", "reason": "NO_OP (misma frecuencia de muestreo)"}
    # RONDA 1.1: escalar el corte si estamos bajando la frecuencia para evitar aliasing
    eff_cutoff = cutoff_ratio * min(1.0, float(fs_out) / float(fs_in))
    effective_taps = _src_taps_for_rate(fs_in, taps_per_phase)
    bank = build_resample_bank(up, effective_taps, beta, eff_cutoff)
    K = bank.shape[0]
    half = K // 2
    n_in, n_ch = x.shape
    n_out = int(math.ceil(n_in * up / down))
    p_buf = np.zeros((n_in + K + 4, n_ch), dtype=np.float64)
    p_buf[half - 1:half - 1 + n_in] = x
    t = np.arange(n_out, dtype=np.int64)
    m = t * down
    starts = m // up
    phases = m % up
    y = _polyphase_rows(p_buf, starts, phases, bank, up, chunk_rows)
    info = {
        "engine": "scipy_polyphase_explicit",
        "settings": (f"Kaiser beta={beta}, {effective_taps} taps/fase, corte efectivo "
                     f"{eff_cutoff * 2 * 100:.4f}% de fs_in, up={up}, down={down}, float64"),
        "fs_in": int(fs_in), "fs_out": int(fs_out),
        "up": up, "down": down, "taps_per_phase": int(effective_taps),
        "expected_frames": int(round(n_in * fs_out / float(fs_in))),
        "frames": int(n_out),
        "frame_delta": int(n_out - round(n_in * fs_out / float(fs_in))),
        "passband_ripple_db_documented": "ver informe de validación adjunto",
        "stopband_attenuation_db_documented": "ver informe de validación adjunto; no es una garantía espectral universal",
    }
    return y, info


class SRCEngine:
    """Conversión de frecuencia de muestreo con cadena de motores validada."""

    def __init__(self, target_sr: int = TARGET_SAMPLE_RATE):
        self.target_sr = int(target_sr)

    def resample_array(self, data: np.ndarray, fs_in: int) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        Remuestrea un ARRAY en memoria (float64) usando exactamente el mismo
        motor validado que el procesador de archivos (soxr VHQ -> sox -> ffmpeg
        -> SciPy Kaiser). Devuelve (array, informe del motor).
        """
        import tempfile
        x = np.asarray(data, dtype=np.float64)
        if x.ndim == 1:
            x = x[:, None]
        expected = int(round(len(x) * self.target_sr / float(fs_in)))
        info: Dict[str, Any] = {"fs_in": int(fs_in), "fs_out": int(self.target_sr),
                                "expected_frames": expected, "attempts": []}
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "in.wav"
            dst = Path(td) / "out.wav"
            sf.write(str(src), x, int(fs_in), subtype="DOUBLE", format="WAV")
            rep = processor_stream_resample(src, int(fs_in), dst, int(self.target_sr))
            info.update({k: v for k, v in rep.items() if k != "attempts"})
            info["attempts"] = rep.get("attempts", [])
            y, sr = sf.read(str(dst), dtype="float64", always_2d=True)
            if sr != self.target_sr:
                raise RuntimeError(f"sample rate de salida inesperado: {sr}")
            if len(y) > expected:
                y = y[:expected]
            elif len(y) < expected:
                raise RuntimeError(f"El motor SRC produjo {len(y)} frames, se esperaban {expected} (faltan {expected - len(y)}).")
        return y, info


def processor_stream_resample(in_path: Path, fs_in: int, temp_path: Path,
                              fs_out: int = TARGET_SAMPLE_RATE) -> Dict[str, Any]:
    """
    Remuestrea ARCHIVO -> ARCHIVO en float64 por bloques (memoria acotada).

    Cadena: soxr VHQ (streaming) -> sox rate -v -> ffmpeg soxr -> SciPy Kaiser
    polifásico con estado entre bloques. Devuelve el informe del motor.
    """
    info = sf.info(str(in_path))
    n_ch = int(info.channels)
    total_in = int(info.frames)
    expected = int(round(total_in * fs_out / float(fs_in)))
    report: Dict[str, Any] = {"fs_in": int(fs_in), "fs_out": int(fs_out),
                              "expected_frames": expected, "attempts": []}

    if HAS_SOXR:
        try:
            stream = _soxr.ResampleStream(fs_in, fs_out, n_ch, dtype="float64",
                                          quality="VHQ")
            written = 0
            with sf.SoundFile(str(in_path), "r") as fh_in, \
                    sf.SoundFile(str(temp_path), "w", samplerate=fs_out, channels=n_ch,
                                 subtype="DOUBLE", format="WAV") as fh_out:
                while True:
                    block = fh_in.read(262144, dtype="float64", always_2d=True)
                    last = len(block) < 262144
                    if block.size:
                        out = stream.resample_chunk(block, last=last)
                        if len(out):
                            fh_out.write(out)
                            written += len(out)
                    elif last:
                        out = stream.resample_chunk(block, last=True)
                        if len(out):
                            fh_out.write(out)
                            written += len(out)
                    if last:
                        break
            out_info = sf.info(str(temp_path))
            out_sr = int(getattr(out_info, "samplerate", 0) or 0)
            out_ch = int(getattr(out_info, "channels", 0) or 0)
            if out_sr != int(fs_out):
                raise RuntimeError(f"soxr: SR de salida inesperado {out_sr} != {fs_out}")
            if out_ch != n_ch:
                raise RuntimeError(f"soxr: canales de salida inesperados {out_ch} != {n_ch}")
            written = int(out_info.frames)
            report.update({"engine": "soxr",
                           "settings": "quality=VHQ (libsoxr, streaming por bloques)",
                           "frames": written, "frame_delta": written - expected,
                           "frame_ok": abs(written - expected) <= 1})
            return report
        except Exception as exc:  # pragma: no cover
            report["attempts"].append({"engine": "soxr", "error": str(exc)})

    for name, available in (("sox", HAS_SOX_BIN), ("ffmpeg", HAS_FFMPEG_BIN)):
        if not available:
            continue
        try:
            if name == "sox":
                cmd = ["sox", str(in_path), "-b", "64", "-e", "floating-point",
                       str(temp_path), "rate", "-v", str(fs_out)]
                settings = f"rate -v {fs_out} (very high quality)"
            else:
                cmd = ["ffmpeg", "-y", "-nostdin", "-hide_banner", "-v", "error",
                       "-i", str(in_path), "-af", "aresample=resampler=soxr:precision=28",
                       "-ar", str(fs_out), "-c:a", "pcm_f64le", str(temp_path)]
                settings = "aresample=resampler=soxr:precision=28"
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=7200,
                                 stdin=subprocess.DEVNULL)
            if res.returncode != 0 or not Path(temp_path).exists():
                raise RuntimeError((res.stderr or "").strip()[-300:] or f"rc={res.returncode}")
            out_info = sf.info(str(temp_path))
            out_sr = int(getattr(out_info, "samplerate", 0) or 0)
            out_ch = int(getattr(out_info, "channels", 0) or 0)
            if out_sr != int(fs_out):
                raise RuntimeError(f"{name}: SR de salida inesperado {out_sr} != {fs_out}")
            if out_ch != n_ch:
                raise RuntimeError(f"{name}: canales de salida inesperados {out_ch} != {n_ch}")
            frames = int(out_info.frames)
            report.update({"engine": name, "settings": settings, "frames": frames,
                           "frame_delta": frames - expected,
                           "frame_ok": abs(frames - expected) <= 1})
            return report
        except Exception as exc:
            report["attempts"].append({"engine": name, "error": str(exc)})

    # SciPy: resampler polifásico explícito (misma construcción validada que
    # `polyphase_resample`), aplicado tramo a tramo con contexto para acotar la
    # memoria. Nunca se materializa la pista completa ni la rejilla alzada.
    g = math.gcd(int(fs_in), int(fs_out))
    up = int(fs_out) // g
    down = int(fs_in) // g
    # RONDA 1.1: escalar el corte si estamos bajando la frecuencia
    eff_cutoff = 0.4762 * min(1.0, float(fs_out) / float(fs_in))
    effective_taps = _src_taps_for_rate(fs_in)
    bank = build_resample_bank(up, taps_per_phase=effective_taps, cutoff_ratio=eff_cutoff)
    K = bank.shape[0]
    half = K // 2
    n_out = int(math.ceil(total_in * up / down))
    written = 0
    chunk_in = 65536
    with sf.SoundFile(str(in_path), "r") as fh_in, \
            sf.SoundFile(str(temp_path), "w", samplerate=fs_out, channels=n_ch,
                         subtype="DOUBLE", format="WAV") as fh_out:
        s_abs = 0
        while True:
            chunk = fh_in.read(chunk_in, dtype="float64", always_2d=True)
            last = len(chunk) < chunk_in
            if chunk.size:
                e_abs = s_abs + len(chunk)
                t_hi = min(int(math.ceil(e_abs * up / float(down))), n_out)
                if t_hi > written:
                    # Ventana de entrada que alimenta exactamente [written, t_hi)
                    lo = max(0, int(written * down // up) - half)
                    hi = min(total_in, int((t_hi - 1) * down // up) + half + 2)
                    fh_in.seek(lo)
                    got = fh_in.read(hi - lo, dtype="float64", always_2d=True)
                    fh_in.seek(e_abs)
                    p_buf = np.zeros((len(got) + 2 * K, n_ch), dtype=np.float64)
                    # Mismo layout de filtro que `polyphase_resample`: la
                    # ventana que produce y[t] empieza en x[n0-(half-1)] con
                    # n0 = (t*down)//up.  Como got[0] == x[lo], el índice
                    # relativo es directamente n0 - lo.
                    p_buf[half - 1:half - 1 + len(got)] = got
                    tt = np.arange(written, t_hi, dtype=np.int64)
                    mm = tt * down
                    starts = mm // up - lo
                    phases = mm % up
                    fh_out.write(_polyphase_rows(p_buf, starts, phases, bank, up))
                    written = t_hi
                s_abs = e_abs
            if last:
                break
        if written < n_out:
            raise RuntimeError(f"SciPy produjo {written} frames, se esperaban {n_out}; no se añade padding.")
    report.update({"engine": "scipy_polyphase_explicit",
                   "settings": (f"Kaiser beta=12.0, {effective_taps} taps/fase, corte efectivo "
                                f"{eff_cutoff*200:.4f}% de fs_in, up={up}, down={down}, float64"),
                   "frames": written, "frame_delta": written - expected,
                   "frame_ok": abs(written - expected) <= 1,
                   "filter_taps": int(K)})
    return report


class TPDFDither:
    """Ruido triangular TPDF determinista (semilla fija) para reducción a 16 bits."""

    def __init__(self, seed: int = DITHER_SEED):
        self.seed = int(seed)

    def apply(self, x: np.ndarray, n_ch: int, bits_target: int, offset: int) -> np.ndarray:
        q = 1.0 / float(1 << (bits_target - 1))
        rng = np.random.default_rng(self.seed + int(offset))
        noise = rng.random((len(x), n_ch)) - rng.random((len(x), n_ch))
        return x + noise * q


def _bit_depth_reduction_cause(result: Dict[str, Any], before_bits: int,
                               after_bits: int) -> Optional[str]:
    """
    Devuelve la causa registrada de una reducción de profundidad de bits, o
    None si la reducción no está justificada por ningún dato de la ejecución.

    Causas aceptadas (todas verificables en el propio resultado):
      * `size_limit`: el intento de mayor profundidad NO cabía en el techo.
      * `format_cap`: el formato elegido (FLAC/WAV) no admite esa profundidad.
    """
    if after_bits >= before_bits:
        return None
    for att in result.get("format_attempts", []) or []:
        if att.get("accepted"):
            continue
        if att.get("bytes") is None:
            continue
        margin = att.get("margin_bytes")
        if margin is not None and margin < 0 and int(att.get("bits") or 0) > after_bits:
            return (f"size_limit: {att.get('format')} {att.get('subtype')} requería "
                    f"{-int(margin)} bytes por encima del techo operativo")
    for op in result.get("operations_performed", []) or []:
        if op.get("op") == "ENCODE":
            params = op.get("params", {}) or {}
            fmt = str(params.get("format") or result.get("final_format") or "").upper()
            if fmt == "FLAC" and after_bits == 24 and before_bits > 24:
                return "format_cap: FLAC admite como máximo 24 bits (fuente >24 bits)"
            if fmt == "WAV" and after_bits == 32 and before_bits > 32:
                return "format_cap: WAV PCM_32 es el máximo entero de la jerarquía (fuente >32 bits)"
    return None


class ProcessorAndAuditor:
    """Ejecuta el plan aprobado, exporta y audita de forma independiente."""

    def __init__(self, analyzer: Optional[ForensicAnalyzer] = None,
                 target_sr: int = TARGET_SAMPLE_RATE):
        self.analyzer = analyzer or ForensicAnalyzer()
        self.target_sr = int(target_sr)
        self.src_engine = SRCEngine(self.target_sr)

    # --------------------------------------------------------------- UTIL
    @staticmethod
    def _subtype_for(fmt: str, bits: int) -> Optional[str]:
        if fmt == "WAV":
            return {16: "PCM_16", 24: "PCM_24", 32: "PCM_32",
                    64: "DOUBLE"}.get(bits)
        if fmt == "FLAC":
            return {16: "PCM_16", 24: "PCM_24"}.get(bits)
        return None

    @staticmethod
    def _peak_for_subtype(bits: int) -> float:
        return 1.0 - (1.0 / float(1 << (bits - 1)))

    # ------------------------------------------------------------ WRITE
    def write_audio(self, data: np.ndarray, fs: int, out_path: Path, fmt: str,
                    subtype: str, dither_from_bits: Optional[int] = None) -> Tuple[bool, str]:
        """
        Escribe en `out_path` con el subtipo exacto indicado. Aplica TPDF sólo
        si `dither_from_bits` > bits (reducción real de profundidad entera).
        """
        bits = int(BITS_BY_SUBTYPE.get(subtype, 0))
        if subtype not in BITS_BY_SUBTYPE or (fmt == "FLAC" and subtype not in ("PCM_16", "PCM_24")):
            return False, f"Combinación no soportada: {fmt} / {subtype}"
        x = np.asarray(data, dtype=np.float64)
        if x.ndim == 1:
            x = x[:, None]
        offset = 0
        step = 1 << 18
        dither = TPDFDither()
        if dither_from_bits is not None and bits > 0 and dither_from_bits > bits:
            out = np.empty_like(x)
            for start in range(0, len(x), step):
                blk = x[start:start + step]
                out[start:start + len(blk)] = dither.apply(blk, x.shape[1], bits, offset)
                offset += len(blk)
            x = out
        peak_limit = self._peak_for_subtype(bits) if subtype.startswith("PCM") else None
        if peak_limit is not None and np.max(np.abs(x)) > peak_limit:
            return False, (f"El material excede el rango de {subtype} "
                           f"({_db(np.max(np.abs(x))):+.4f} dBFS): recorte evitado, "
                           f"exportación rechazada")
        try:
            with sf.SoundFile(str(out_path), mode="w", samplerate=fs,
                              channels=x.shape[1], subtype=subtype, format=fmt) as fh:
                for start in range(0, len(x), step):
                    fh.write(x[start:start + step])
        except Exception as exc:
            return False, f"Error escribiendo audio: {exc}"
        if not out_path.exists() or out_path.stat().st_size == 0:
            return False, "Archivo escrito pero vacío"
        return True, f"{fmt} {bits} bits ({subtype})"

    # --------------------------------------------------------- STREAMING
    def measure_file_integrity(self, path: Path) -> Dict[str, Any]:
        """TP/SP/DC/recorte por bloques sobre un archivo (sin cargarlo en RAM)."""
        info = sf.info(str(path))
        n_ch = int(info.channels)
        fs = int(info.samplerate)
        bank = build_polyphase_tp_bank()
        tp = TruePeakMeter(n_ch, bank)
        sp = SamplePeakMeter(n_ch)
        clip = ClippingDetector(n_ch)
        dc = DCMeter(n_ch, fs)
        sq = np.zeros(n_ch, dtype=np.float64)
        n = 0
        with sf.SoundFile(str(path), "r") as fh:
            while True:
                block = fh.read(262144, dtype="float64", always_2d=True)
                if block.size == 0:
                    break
                tp.push(block)
                sp.push(block)
                clip.push(block)
                dc.push(block)
                sq += np.sum(block ** 2, axis=0)
                n += len(block)
                if len(block) < 262144:
                    break
        peaks = tp.finish()
        dc_res = dc.finish()
        rms = np.sqrt(sq / max(1, n))
        means = np.array([d["mean_linear"] for d in dc_res["per_channel"]]) if dc_res["per_channel"] else np.zeros(n_ch)
        ac = np.sqrt(np.maximum(rms ** 2 - means ** 2, 0.0))
        return {
            "per_channel": {
                f"ch{c+1}": {
                    "sample_peak_db": _round_or_none(_db(sp.peaks[c]), 4),
                    "sample_peak_linear": float(sp.peaks[c]),
                    "true_peak_db": _round_or_none(_db(peaks[c]), 4),
                    "true_peak_linear": float(peaks[c]),
                    "dc_offset_linear": float(means[c]),
                } for c in range(n_ch)
            },
            "true_peak_max": _round_or_none(_db(float(np.max(peaks))) if np.max(peaks) > 0 else None, 4),
            "sample_peak_max": _round_or_none(_db(float(np.max(sp.peaks))) if np.max(sp.peaks) > 0 else None, 4),
            "true_peak_linear": float(np.max(peaks)),
            "sample_peak_linear": float(np.max(sp.peaks)),
            "clipping": clip.result(sp.peaks, ac),
            "worst_dc_linear": float(max((abs(v) for v in means), default=0.0)),
        }

    def stream_resample_to_temp(self, in_path: Path, fs_in: int, temp_path: Path) -> Dict[str, Any]:
        """SRC archivo -> archivo por bloques (ver `processor_stream_resample`)."""
        return processor_stream_resample(Path(in_path), int(fs_in), Path(temp_path),
                                         int(self.target_sr))

    def _stream_export(self, in_path: Path, out_path: Path, fmt: str, subtype: str,
                       dc_offsets: Dict[int, float], gain_factor: float,
                       dither_from_bits: Optional[int], expected_frames: Optional[int],
                       resample_from: Optional[int] = None) -> Tuple[bool, str, int]:
        """
        Exporta `in_path` a `out_path` aplicando DC/gain/dither por bloques.

        No materializa la pista completa: memoria ~ block_frames * canales * 8.
        """
        bits = int(BITS_BY_SUBTYPE.get(subtype, 0))
        if subtype not in BITS_BY_SUBTYPE:
            return False, f"Subtipo no soportado: {subtype}", 0
        if fmt == "FLAC" and subtype not in ("PCM_16", "PCM_24"):
            return False, f"FLAC no admite {subtype}", 0
        try:
            info = sf.info(str(in_path))
        except Exception as exc:
            return False, f"No se pudo leer el intermedio: {exc}", 0
        fs = int(info.samplerate)
        n_ch = int(info.channels)
        # RONDA 1 / P8: si venimos de un SRC, el intermedio DEBE estar a 44100 Hz.
        if resample_from is not None and fs != TARGET_SAMPLE_RATE:
            return False, (f"SR del intermedio no es {TARGET_SAMPLE_RATE} Hz "
                           f"(es {fs} Hz); se aborta la exportación."), 0
        dither = TPDFDither() if (dither_from_bits is not None and bits > 0
                                  and dither_from_bits > bits) else None
        peak_limit = None
        if subtype.startswith("PCM"):
            peak_limit = 1.0 - (1.0 / float(1 << (bits - 1)))
        written = 0
        offset = 0
        try:
            with sf.SoundFile(str(in_path), "r") as fh_in, \
                    sf.SoundFile(str(out_path), "w", samplerate=fs, channels=n_ch,
                                 subtype=subtype, format=fmt) as fh_out:
                while True:
                    block = fh_in.read(262144, dtype="float64", always_2d=True)
                    if block.size == 0:
                        break
                    for idx, mu in dc_offsets.items():
                        if 0 <= idx < n_ch:
                            block[:, idx] -= mu
                    if gain_factor != 1.0:
                        block *= gain_factor
                    if dither is not None:
                        block = dither.apply(block, n_ch, bits, offset)
                        offset += len(block)
                    if peak_limit is not None:
                        m = float(np.max(np.abs(block)))
                        if m > peak_limit:
                            return False, (f"El material excede el rango de {subtype} "
                                           f"({_db(m):+.4f} dBFS)"), 0
                    fh_out.write(block)
                    written += len(block)
                    if len(block) < 262144:
                        break
                if expected_frames is not None and written < expected_frames:
                    raise RuntimeError(f"Exportación incompleta: {written} frames escritos, {expected_frames} esperados.")
        except Exception as exc:
            return False, f"Error escribiendo audio: {exc}", 0
        # La evidencia de dither se devuelve desde el propio exportador: es la
        # única fuente autoritativa de que la reducción realmente ocurrió.
        return True, {"message": f"{fmt} {subtype}",
                      "dither_applied": dither is not None,
                      "dither_from_bits": dither_from_bits,
                      "dither_to_bits": bits if dither is not None else None}, written

    # -------------------------------------------------------------- MAIN
    def execute(self, source_path: Path, analysis_before: Dict[str, Any],
                plan: Dict[str, Any], out_dir: Path) -> Dict[str, Any]:
        """Ejecuta el plan completo con memoria acotada y auditoría final."""
        out: Dict[str, Any] = {
            "status": "ERROR", "reason": "", "operations_performed": [],
            "operations_not_performed": [], "output_audio": None,
            "output_json": None, "output_txt": None, "sha256_output": None,
            "bytes_output": None, "final_format": None, "final_bits": None,
            "final_subtype": None, "format_attempts": [], "bit_exact": False,
            "validation": {}, "analysis_after": None, "src_info": None,
            "dither_applied": False, "gain_applied_db": 0.0, "dc_applied": [],
            "expected_frames": None,
        }
        src_decision = plan["src_decision"]
        dc_decision = plan["dc_decision"]
        gain_decision = plan["gain_decision"]
        bypass = plan["bypass_decision"]
        fmt_plan = plan["format_plan"]
        info = analysis_before.get("audio_info", {}) or {}
        src_subtype = str(info.get("subtype") or "")
        src_bits = int(info.get("bits") or BITS_BY_SUBTYPE.get(src_subtype, 24) or 24)
        src_fs = int(info.get("samplerate") or TARGET_SAMPLE_RATE)
        src_frames = int(info.get("frames") or 0)

        for key, label in (("src_decision", "SRC"), ("dc_decision", "DC_CORRECTION"),
                           ("gain_decision", "GAIN_ATTENUATION")):
            d = plan.get(key, {}) or {}
            if d.get("decision") == "NO_OP":
                out["operations_not_performed"].append({"op": label,
                                                        "reason": d.get("reason", "")})

        # ---------- 1. Copia bit-exacta -----------------------------------
        if bypass.get("eligible"):
            audio_path = self._reserve_path(out_dir, source_path.stem,
                                            source_path.suffix.lower().lstrip("."))
            try:
                shutil.copy2(str(source_path), str(audio_path))
            except Exception as exc:
                out["status"] = "ERROR"
                out["reason"] = f"Copia bit-exacta falló: {exc}"
                return out
            src_hash = analysis_before.get("file", {}).get("sha256")
            dst_hash = sha256_file(audio_path)
            if src_hash != dst_hash:
                out["status"] = "VALIDATION_FAILED"
                out["reason"] = ("La copia bit-exacta no coincide en SHA-256 con el "
                                 "original; se descarta la salida.")
                try:
                    audio_path.unlink()
                except OSError:
                    pass
                return out
            out.update({
                "status": "READY", "output_audio": audio_path,
                "sha256_output": dst_hash,
                "bytes_output": audio_path.stat().st_size,
                "final_format": str(info.get("format") or "").upper(),
                "final_bits": src_bits,
                "final_subtype": src_subtype,
                "bit_exact": True,
                "expected_frames": src_frames,
            })
            out["operations_performed"].append({
                "op": "BIT_EXACT_COPY",
                "params": {"method": "shutil.copy2", "sha256": dst_hash,
                           "bytes": out["bytes_output"],
                           "source_sha256_equals_destination": True},
                "reason": bypass["reason"],
            })
            out["format_attempts"].append({
                "format": out["final_format"], "subtype": src_subtype, "bits": src_bits,
                "bytes": out["bytes_output"], "accepted": True,
                "note": "copia bit-exacta, sin re-encode",
            })
            return out

        # ---------- 2. SRC por bloques a un temporal -----------------------
        work_path = Path(source_path)
        fs = src_fs
        expected_frames = src_frames
        temp_dir = Path(out_dir) / f".mvsep_tmp_{os.getpid()}"
        temp_dir.mkdir(parents=True, exist_ok=True)
        try:
            if src_decision["decision"] == "DOWNSAMPLE":
                temp_src = temp_dir / "post_src.wav"
                try:
                    src_info = self.stream_resample_to_temp(Path(source_path), src_fs, temp_src)
                except Exception as exc:
                    out["status"] = "ERROR"
                    out["reason"] = f"SRC falló en todos los motores: {exc}"
                    return out
                out["src_info"] = src_info
                if src_info.get("frame_ok") is False:
                    exp_ok = src_info.get("expected_frames")
                    out["status"] = "VALIDATION_FAILED"
                    err_eng = repr(src_info.get("engine"))
                    err_fr = src_info.get("frames")
                    err_del = src_info.get("frame_delta")
                    out["reason"] = f"El motor SRC {err_eng} produjo {err_fr} frames, esperados {exp_ok} (delta {err_del}). Se aborta antes de exportar."
                    return out
                work_path = temp_src
                fs = TARGET_SAMPLE_RATE
                expected_frames = int(round(src_frames * TARGET_SAMPLE_RATE / float(src_fs)))
                out["operations_performed"].append({
                    "op": "SRC",
                    "params": {"source_sr": src_fs, "target_sr": TARGET_SAMPLE_RATE,
                               "engine": src_info.get("engine"),
                               "settings": src_info.get("settings"),
                               "frames_in": src_frames,
                               "frames_out": src_info.get("frames"),
                               "expected_frames": expected_frames,
                               "frame_delta": int((src_info.get("frames") or 0) - expected_frames),
                               "attempts": src_info.get("attempts", [])},
                    "reason": src_decision["reason"],
                })
            out["expected_frames"] = int(expected_frames)

            # ---------- 3. Integridad del material de trabajo --------------
            work_integrity = self.measure_file_integrity(work_path)
            dc_offsets: Dict[int, float] = {}
            if dc_decision["decision"] == "CORRECT":
                labels = analysis_before.get("channel_names") or []
                for chan in dc_decision["affected_channels"]:
                    idx = None
                    if chan in labels:
                        idx = labels.index(chan)
                    elif str(chan).lower().startswith("ch") and str(chan)[2:].isdigit():
                        idx = int(str(chan)[2:]) - 1
                    if idx is None:
                        continue
                    mu = float(dc_decision.get("means_linear", {}).get(chan, 0.0))
                    if not math.isfinite(mu):
                        continue
                    dc_offsets[idx] = mu
                    out["dc_applied"].append({"channel": chan, "mean_subtracted": mu})
                if dc_offsets:
                    out["operations_performed"].append({
                        "op": "DC_CORRECTION",
                        "params": {"method": dc_decision["method"],
                                   "affected_channels": dc_decision["affected_channels"],
                                   "details": out["dc_applied"]},
                        "reason": dc_decision["reason"],
                    })

            # ---------- 4. Exportación con medición REAL de tamaño --------
            accepted = None
            attempts: List[Dict[str, Any]] = []
            for fmt, subtype in fmt_plan["hierarchy"]:
                bits = int(BITS_BY_SUBTYPE.get(subtype, 24))
                ext = "flac" if fmt == "FLAC" else "wav"
                candidate = self._reserve_path(out_dir, source_path.stem, ext)

                # RONDA 5: Ganancia evaluada por candidato real (P0.4)
                gain2 = DecisionEngine.decide_gain(
                    {"integrity": work_integrity}, subtype,
                    tp_linear=work_integrity.get("true_peak_linear"),
                    sp_linear=work_integrity.get("sample_peak_linear"))
                
                gain_factor = 1.0
                if gain2["decision"] == "APPLY":
                    gain_factor = 10.0 ** (float(gain2["gain_db"]) / 20.0)
                    out["gain_applied_db"] = float(gain2["gain_db"])
                    out["operations_not_performed"] = [
                        op for op in out["operations_not_performed"]
                        if op["op"] != "GAIN_ATTENUATION"]
                    out["operations_performed"].append({
                        "op": "GAIN_ATTENUATION",
                        "params": {"gain_db": gain2["gain_db"],
                                   "peak_before_linear": gain2.get("peak_linear_considered"),
                                   "direction": "atenuación (nunca amplificación)"},
                        "reason": gain2["reason"],
                    })
                else:
                    out["gain_applied_db"] = 0.0

                # RONDA 5: Dither por evento real de cuantización (P1.5)
                dither_from_bits = None
                if subtype in PCM_SUBTYPES:
                    if src_subtype in FLOAT_SUBTYPES:
                        dither_from_bits = 64 if src_subtype == "DOUBLE" else 32
                    elif src_subtype in PCM_SUBTYPES:
                        dither_from_bits = src_bits
                    
                    # SRC genera nuevas muestras flotantes: hay cuantización a entero
                    # incluso si origen y destino declaran la misma profundidad.
                    # RONDA 6: También forzar si hubo transformación real (DC o Ganancia)
                    has_transform = bool(dc_offsets) or (gain_factor != 1.0)
                    if src_decision["decision"] == "DOWNSAMPLE" or has_transform:
                        dither_from_bits = max(int(dither_from_bits or 0), bits + 1)

                reduce = (dither_from_bits is not None and subtype in PCM_SUBTYPES
                          and bits < dither_from_bits)
                resample_from_arg = src_fs if src_decision["decision"] == "DOWNSAMPLE" else None
                ok, msg, frames_written = self._stream_export(
                    work_path, candidate, fmt, subtype, dc_offsets, gain_factor,
                    dither_from_bits, expected_frames, resample_from=resample_from_arg)
                if not ok:
                    attempts.append({"format": fmt, "subtype": subtype, "bits": bits,
                                     "bytes": None, "accepted": False, "error": msg})
                    try:
                        candidate.unlink()
                    except OSError:
                        pass
                    continue
                size = candidate.stat().st_size
                fits = size <= int(fmt_plan["size_limit_bytes"])
                # `reduce` se calcula ANTES de exportar; la evidencia autoritativa
                # es la que devuelve el exportador (dither realmente aplicado).
                reduce_effective = bool(reduce)
                if isinstance(msg, dict):
                    reduce_effective = bool(msg.get("dither_applied", reduce))
                attempts.append({"format": fmt, "subtype": subtype, "bits": bits,
                                 "bytes": int(size), "accepted": bool(fits),
                                 "dither_tpdf": bool(reduce_effective),
                                 "margin_bytes": int(fmt_plan["size_limit_bytes"] - size),
                                 "frames": int(frames_written)})
                if fits:
                    accepted = (fmt, bits, subtype, candidate, size, reduce, msg)
                    break
                try:
                    candidate.unlink()
                except OSError:
                    pass
            out["format_attempts"] = attempts
            if accepted is None:
                last = attempts[-1] if attempts else {}
                out["status"] = "REJECTED"
                out["reason"] = ("Ningún formato lossless de la jerarquía queda por debajo "
                                 f"del techo operativo de {fmt_plan['size_limit_bytes']} "
                                 f"bytes (último intento: {last.get('bytes')} bytes).")
                return out
            fmt, bits, subtype, audio_path, size, reduce, msg = accepted
            out.update({
                "output_audio": audio_path, "bytes_output": int(size),
                "final_format": fmt, "final_bits": int(bits), "final_subtype": subtype,
                "dither_applied": bool(reduce), "sha256_output": sha256_file(audio_path),
            })
            out["operations_performed"].append({
                "op": "ENCODE",
                "params": {"format": fmt, "subtype": subtype, "bits": int(bits),
                           "bytes": int(size),
                           "limit_bytes": fmt_plan["size_limit_bytes"],
                           "margin_bytes": int(fmt_plan["size_limit_bytes"] - size),
                           "tpdf_dither": bool(reduce),
                           "dither_from_bits": (msg.get("dither_from_bits")
                                                if isinstance(msg, dict) else None),
                           "encoder_message": (msg.get("message") if isinstance(msg, dict)
                                               else msg),
                           "frames_written": int(frames_written)},
                "reason": ("Formato de máxima resolución que cabe en el techo "
                           "operativo, medido sobre el archivo REAL."),
            })
            out["status"] = "READY"
            return out
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

    @staticmethod
    def _reserve_path(out_dir: Path, stem: str, ext: str, register: bool = True) -> Path:
        """Ruta libre con sufijo incremental acotado (sin bucles infinitos)."""
        out_dir = Path(out_dir)
        ext = ext.lstrip(".")
        candidate = out_dir / f"{stem}.{ext}"
        if not candidate.exists():
            return candidate
        for n in range(2, MAX_COLLISION_SLOTS + 1):
            alt = out_dir / f"{stem}_{n}.{ext}"
            if not alt.exists():
                return alt
        raise RuntimeError("No hay nombres libres disponibles en la carpeta de salida")

    @staticmethod
    def _load_float64(path: Path) -> Optional[np.ndarray]:
        try:
            data, _ = sf.read(str(path), dtype="float64", always_2d=True)
            return data
        except Exception:
            return None


# =============================================================================
# MÓDULO 3b — AUDITORÍA INDEPENDIENTE Y COMPARACIÓN
# =============================================================================
class Auditor:
    """
    Re-analiza el archivo de salida de forma independiente y compara con el
    original. Jamás muta el análisis original (se clona antes de cualquier uso
    derivado). Emite el veredicto final:
        READY | READY_WITH_WARNINGS | REJECTED | VALIDATION_FAILED
    """

    def __init__(self, analyzer: ForensicAnalyzer):
        self.analyzer = analyzer

    @staticmethod
    def _delta(before, after) -> Optional[float]:
        if before is None or after is None:
            return None
        if isinstance(before, str) or isinstance(after, str):
            return None
        try:
            return _round_or_none(float(after) - float(before), 4)
        except (TypeError, ValueError):
            return None

    def check_mvsep_compatibility(self, analysis_after: Dict[str, Any],
                                 size_bytes: int) -> Dict[str, Any]:
        info = analysis_after.get("audio_info", {}) or {}
        sr = info.get("samplerate")
        subtype = str(info.get("subtype") or "").upper()
        bits = BITS_BY_SUBTYPE.get(subtype)
        checks = [
            {"check": "sample_rate_44100", "value": sr, "target": TARGET_SAMPLE_RATE,
             "pass": sr == TARGET_SAMPLE_RATE},
            {"check": "channels_preserved", "value": info.get("channels"),
             "target": analysis_after.get("expected_channels"),
             "pass": (analysis_after.get("expected_channels") in (None, info.get("channels")))},
            {"check": "size_below_operational_limit", "value_bytes": int(size_bytes),
             "limit_bytes": OPERATIONAL_SIZE_LIMIT_BYTES,
             "margin_bytes": int(OPERATIONAL_SIZE_LIMIT_BYTES - int(size_bytes)),
             "pass": 0 < int(size_bytes) <= OPERATIONAL_SIZE_LIMIT_BYTES},
            # Formatos enteros contemplados operativamente. DOUBLE puede ser
            # legible localmente, pero su aceptación por MVSEP no está verificada.
            {"check": "bit_depth_supported", "value": bits, "supported": [16, 24, 32],
             "pass": bits in (16, 24, 32)},
            {"check": "lossless_container", "value": info.get("format"),
             "pass": str(info.get("format") or "").upper() in ("WAV", "WAVEX", "FLAC")},
        ]
        apt = all(c["pass"] for c in checks)
        reason = ("Archivo apto: 44.1 kHz, lossless, canales y profundidad válidos, "
                  "tamaño dentro del techo operativo." if apt else
                  "NO apto: fallan " + ", ".join(c["check"] for c in checks if not c["pass"]))
        return {"apt": bool(apt), "checks": checks, "reason": reason,
                "size_limit_note": SIZE_LIMIT_NOTE}

    def build_comparison(self, before: Dict[str, Any], after: Dict[str, Any]) -> Dict[str, Any]:
        b_info = before.get("audio_info", {}) or {}
        a_info = after.get("audio_info", {}) or {}
        b_int = before.get("integrity", {}) or {}
        a_int = after.get("integrity", {}) or {}
        b_dyn = before.get("dynamics", {}) or {}
        a_dyn = after.get("dynamics", {}) or {}
        b_st = before.get("stereo_dynamics", {}) or {}
        a_st = after.get("stereo_dynamics", {}) or {}
        b_file = before.get("file", {}) or {}
        a_file = after.get("file", {}) or {}

        def worst_dc(block: Dict[str, Any]) -> Optional[float]:
            per = block.get("per_channel", {}) or {}
            vals = [abs(float(v.get("dc_offset_linear") or 0.0)) for v in per.values()]
            return max(vals) if vals else None

        rows = {
            "sample_rate": (b_info.get("samplerate"), a_info.get("samplerate")),
            "bit_depth": (b_info.get("subtype"), a_info.get("subtype")),
            "channels": (b_info.get("channels"), a_info.get("channels")),
            "frames": (b_info.get("frames"), a_info.get("frames")),
            "duration_sec": (b_info.get("duration"), a_info.get("duration")),
            "file_size_bytes": (b_file.get("size_bytes"), a_file.get("size_bytes")),
            "sample_peak_max_db": (b_int.get("sample_peak_max"), a_int.get("sample_peak_max")),
            "true_peak_max_db": (b_int.get("true_peak_max"), a_int.get("true_peak_max")),
            "worst_dc_offset_linear": (worst_dc(b_int), worst_dc(a_int)),
            "dr_avg_db": (b_dyn.get("dr14_avg"), a_dyn.get("dr14_avg")),
            "loudness_lufs": (b_dyn.get("loudness_lufs"), a_dyn.get("loudness_lufs")),
            "crest_factor_db": (b_st.get("crest_factor_db"), a_st.get("crest_factor_db")),
            "rms_global_db": (b_st.get("rms_global_db"), a_st.get("rms_global_db")),
            "phase_correlation": (b_st.get("phase_correlation"), a_st.get("phase_correlation")),
            "mid_side_ratio_db": (b_st.get("mid_side_ratio_db"), a_st.get("mid_side_ratio_db")),
            "noise_floor_db": (before.get("noise_floor_db"), after.get("noise_floor_db")),
        }
        out = {}
        for key, (b, a) in rows.items():
            entry = {"before": b, "after": a}
            entry["delta"] = None if key in ("sample_rate", "bit_depth", "channels") \
                else self._delta(b, a)
            out[key] = entry
        return out

    def validate(self, source_path: Path, analysis_before: Dict[str, Any],
                 result: Dict[str, Any]) -> Dict[str, Any]:
        audio = result.get("output_audio")
        validation: Dict[str, Any] = {
            "checks": [], "comparison": {}, "mvsep_compatibility": {},
            "analysis_after": None, "passed": False, "warnings": [], "errors": [],
        }
        if audio is None or not Path(audio).exists():
            validation["errors"].append("No existe archivo de salida para auditar.")
            return validation

        after = self.analyzer.analyze_full(Path(audio), light=True)
        if after.get("status") != "OK":
            validation["errors"].append(
                f"No se pudo re-analizar la salida: {after.get('reason')}")
            return validation
        after["expected_channels"] = analysis_before.get("audio_info", {}).get("channels")
        validation["analysis_after"] = after

        b_info = analysis_before.get("audio_info", {}) or {}
        a_info = after.get("audio_info", {}) or {}
        size_bytes = int(after.get("file", {}).get("size_bytes") or 0)

        def add(name: str, ok: bool, detail: Dict[str, Any]):
            validation["checks"].append({"check": name, "pass": bool(ok), **detail})

        add("output_readable", True, {"frames": a_info.get("frames")})
        add("sample_rate_is_44100", a_info.get("samplerate") == TARGET_SAMPLE_RATE,
            {"value": a_info.get("samplerate")})
        exp_frames = result.get("expected_frames")
        if exp_frames is None:
            exp_frames = int(round(int(b_info.get("frames") or 0) * TARGET_SAMPLE_RATE /
                                   max(1, int(b_info.get("samplerate") or TARGET_SAMPLE_RATE))))
        add("frame_count_matches_expected", abs(int(a_info.get("frames") or 0) - int(exp_frames)) <= 1,
            {"value": a_info.get("frames"), "expected": int(exp_frames),
             "delta": int(a_info.get("frames") or 0) - int(exp_frames)})
        add("channels_preserved", a_info.get("channels") == b_info.get("channels"),
            {"before": b_info.get("channels"), "after": a_info.get("channels")})
        add("size_within_limit", 0 < size_bytes <= OPERATIONAL_SIZE_LIMIT_BYTES,
            {"bytes": size_bytes, "limit": OPERATIONAL_SIZE_LIMIT_BYTES,
             "margin": OPERATIONAL_SIZE_LIMIT_BYTES - size_bytes})
        a_bits = int(a_info.get("bits") or 0)
        b_bits = int(b_info.get("bits") or 0)
        # La reducción de profundidad es legítima cuando la provoca una causa
        # REGISTRADA en el plan/ejecución (techo de tamaño, o formato que no
        # admite esa profundidad). Sin causa registrada => fallo de validación.
        depth_reduce_reason = _bit_depth_reduction_cause(result, b_bits, a_bits)
        add("no_unnecessary_bit_depth_reduction",
            a_bits >= min(b_bits, 16) and
            (a_bits >= b_bits or depth_reduce_reason is not None),
            {"before": b_bits, "after": a_bits,
             "justified_by": depth_reduce_reason})

        # Recorte introducido por el proceso
        b_clip = analysis_before.get("integrity", {}).get("clipping", {}).get("status")
        a_clip = after.get("integrity", {}).get("clipping", {}).get("status")
        introduced = (a_clip == "CLIPPING_CONFIRMED" and b_clip != "CLIPPING_CONFIRMED")
        add("no_clipping_introduced", not introduced, {"before": b_clip, "after": a_clip})

        # Ganancia no explicada
        a_tp = after.get("integrity", {}).get("true_peak_max")
        b_tp = analysis_before.get("integrity", {}).get("true_peak_max")
        explained = float(result.get("gain_applied_db") or 0.0)
        drift = self._delta(b_tp, a_tp)
        src_applied = result.get("src_info") is not None
        # RONDA 7: El SRC altera la fase y puede subir el TP. Tolerancia 0.5 dB si hubo SRC.
        allowed = 0.05 + abs(explained) + (0.5 if src_applied else 0.0)
        unexplained = (drift is not None and drift > allowed)
        add("no_unexplained_gain", not unexplained,
            {"true_peak_before": b_tp, "true_peak_after": a_tp, "delta_db": drift,
             "explained_gain_db": explained, "tolerance_db": round(allowed, 4)})

        if result.get("bit_exact"):
            add("bit_exact_sha256_match", True,
                {"sha256": result.get("sha256_output")})

        compat = self.check_mvsep_compatibility(after, size_bytes)
        validation["mvsep_compatibility"] = compat
        add("mvsep_compatibility", compat["apt"], {"reason": compat["reason"]})
        validation["comparison"] = self.build_comparison(analysis_before, after)
        validation["passed"] = all(c["pass"] for c in validation["checks"])
        for c in validation["checks"]:
            if not c["pass"]:
                validation["errors"].append(f"Fallo de validación: {c['check']}")
        # Advertencias no bloqueantes
        if a_clip == "UNCERTAIN_NEAR_FULLSCALE_NO_FLAT_TOP":
            validation["warnings"].append(
                "La salida tiene muestras en fondo de escala sin tramos planos: la "
                "presencia de recorte no puede confirmarse ni descartarse.")
        return validation


# =============================================================================
# CONTEXTO DE GÉNERO / ERA (opcional, nunca dispara procesamiento)
# =============================================================================
class GenreContextHelper:
    """
    Contexto musical para los "model_selection_hints" del informe.

    Carga `Perfiles_Psicoacusticos_DeepSeek.json` si existe junto al script; si
    no, usa un perfil embebido mínimo (GENERICO). Cualquier valor no numérico
    (p. ej. `loudness_lufs = "OPTIONAL_DEPENDENCY_MISSING"` en el original)
    se ignora en lugar de provocar TypeError.
    """

    DEFAULT_PROFILE_FILE = Path(__file__).parent / "Perfiles_Psicoacusticos_DeepSeek.json"

    def __init__(self, profile_file: Optional[Path] = None):
        self.profile_file = Path(profile_file) if profile_file else self.DEFAULT_PROFILE_FILE
        self.profiles_base: Dict[str, Any] = {}
        self.eras: Dict[str, Any] = {}
        self.artist_overrides: Dict[str, str] = {}
        self.thresholds: Dict[str, Any] = {}
        self.source = "embedded_fallback"
        self._load()

    def _load(self):
        try:
            with open(self.profile_file, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            self.profiles_base = data.get("perfiles_base", {}) or {}
            self.eras = data.get("eras", {}) or {}
            raw_over = data.get("artist_genre_overrides", {}) or {}
            self.artist_overrides = {_fold_text(k): v for k, v in raw_over.items()}
            self.thresholds = (data.get("reglas_deteccion_era", {}) or {}).get(
                "metric_thresholds_for_anomaly", {}) or {}
            if not self.profiles_base:
                raise ValueError("perfiles_base vacío")
            self.source = f"file:{self.profile_file.name}"
        except Exception:
            self.profiles_base = {
                "GENERICO": {"metricas": {
                    "loudness_lufs": {"ideal": [-14.0, -8.0], "tolerancia": 3.0},
                    "dr14_avg": {"ideal": [8.0, 14.0], "tolerancia": 3.0},
                    "crest_factor_db": {"ideal": [10.0, 16.0], "tolerancia": 3.5},
                    "spectral_centroid": {"ideal": [2000, 4500], "tolerancia": 700},
                }}
            }
            self.eras = {}
            self.artist_overrides = {}
            self.thresholds = {
                "high_dynamic_signature": {"dr14_min": 14.0, "lufs_max": -14.0, "crest_min": 16.0},
                "strong_loudness_signature": {"dr14_max": 8.0, "lufs_min": -10.0, "crest_max": 10.0},
            }
            self.source = "embedded_fallback"

    @staticmethod
    def _num(value) -> Optional[float]:
        if value is None or isinstance(value, bool):
            return None
        if isinstance(value, (int, float)):
            v = float(value)
            return v if math.isfinite(v) else None
        return None

    @staticmethod
    def _normalize_genre(text: str) -> Optional[str]:
        if not text:
            return None
        s = _fold_text(text)
        rules = [
            (("sinfonic", "symphonic"), "METAL_SINFONICO"),
            (("gotico", "gothic"), "METAL_GOTICO"),
            (("pop dance", "dance"), "POP_DANCE"),
            (("alternativ",), "ROCK_ALTERNATIVO"),
            (("trance",), "TRANCE"),
            (("classical crossover", "crossover"), "CLASSICAL_CROSSOVER_ELECTRONIC"),
            (("pop",), "POP"),
            (("metal",), "METAL"),
            (("rock",), "ROCK"),
            (("electron", "edm", "techno", "house"), "ELECTRONICA"),
            (("classic", "orchestr", "cinemat", "opera"), "CLASICA_CINEMATICA"),
        ]
        for keys, genre in rules:
            if any(k in s for k in keys):
                return genre
        return None

    def detect_genre(self, tags: Dict[str, Any], identity: Dict[str, Any],
                     metrics: Dict[str, Any]) -> Dict[str, Any]:
        tag = ""
        if isinstance(tags, dict):
            tag = str(tags.get("GENRE") or tags.get("GROUPING") or "")
        if tag:
            g = self._normalize_genre(tag)
            if g:
                return {"value": g, "raw_value": tag, "source": "embedded_tags",
                        "confidence": "HIGH"}
        artist = str((tags or {}).get("ARTIST") or (identity or {}).get("artist") or "")
        if artist:
            folded = _fold_text(artist)
            if folded in self.artist_overrides:
                return {"value": self.artist_overrides[folded], "raw_value": artist,
                        "source": "artist_override", "confidence": "HIGH"}
        scores = []
        for genre, profile in self.profiles_base.items():
            if genre == "GENERICO":
                continue
            total, count = 0.0, 0
            for key, spec in (profile.get("metricas", {}) or {}).items():
                val = self._num(metrics.get(key))
                if val is None:
                    continue
                low, high = spec.get("ideal", [None, None])
                tol = float(spec.get("tolerancia") or 0.0)
                if low is None or high is None or tol <= 0:
                    continue
                if low <= val <= high:
                    sim = 100.0
                else:
                    dist = (low - val) if val < low else (val - high)
                    sim = max(0.0, 100.0 - (dist / tol) * 100.0)
                total += sim
                count += 1
            if count:
                scores.append((total / count, genre))
        scores.sort(reverse=True)
        if scores and scores[0][0] >= 50.0 and (len(scores) == 1 or scores[0][0] - scores[1][0] >= 5.0):
            return {"value": scores[0][1], "raw_value": "", "source": "inference",
                    "confidence": "LOW"}
        return {"value": "GENERICO", "raw_value": tag, "source": "fallback",
                "confidence": "LOW"}

    def detect_era(self, metrics: Dict[str, Any], release_year: Optional[int]) -> Dict[str, Any]:
        if release_year is not None:
            if release_year < 1990:
                era = "PRE_LOUDNESS"
            elif release_year <= 1994:
                era = "TRANSICION_LOUDNESS"
            elif release_year <= 2005:
                era = "LOUDNESS_WAR"
            else:
                era = "POST_LOUDNESS"
            return {"era": era, "source": "RELEASE_YEAR", "confidence": "MEDIUM",
                    "release_year": release_year}
        dr = self._num(metrics.get("dr14_avg"))
        lufs = self._num(metrics.get("loudness_lufs"))
        crest = self._num(metrics.get("crest_factor_db"))
        if dr is None or lufs is None or crest is None:
            return {"era": "UNKNOWN", "source": "UNKNOWN", "confidence": "LOW",
                    "release_year": None}
        hi = self.thresholds.get("high_dynamic_signature", {}) or {}
        lo = self.thresholds.get("strong_loudness_signature", {}) or {}
        if dr > float(hi.get("dr14_min", 14.0)) and lufs < float(hi.get("lufs_max", -14.0)) \
                and crest > float(hi.get("crest_min", 16.0)):
            era = "PRE_LOUDNESS"
        elif dr < float(lo.get("dr14_max", 8.0)) and lufs > float(lo.get("lufs_min", -10.0)) \
                and crest < float(lo.get("crest_max", 10.0)):
            era = "LOUDNESS_WAR"
        else:
            era = "POST_LOUDNESS"
        return {"era": era, "source": "AUDIO_METRICS", "confidence": "LOW",
                "release_year": None}

    def classify_sonic_character(self, metrics: Dict[str, Any]) -> str:
        dr = self._num(metrics.get("dr14_avg"))
        lufs = self._num(metrics.get("loudness_lufs"))
        crest = self._num(metrics.get("crest_factor_db"))
        if dr is None or lufs is None or crest is None:
            return "AMBIGUOUS"
        if dr > 12 and lufs < -14 and crest > 14:
            return "HIGH_DYNAMIC_RANGE"
        if dr < 10 and lufs > -10 and crest < 12:
            return "DENSE_MASTER"
        return "MODERATE_DYNAMIC_RANGE"

    def difficulty_factors(self, analysis: Dict[str, Any]) -> List[str]:
        factors: List[str] = []
        spec = analysis.get("spectrum", {}) or {}
        dist = spec.get("energy_distribution_percent", {}) or {}
        dyn = analysis.get("dynamics", {}) or {}
        st = analysis.get("stereo_dynamics", {}) or {}
        integ = analysis.get("integrity", {}) or {}
        dr = self._num(dyn.get("dr14_avg"))
        lufs = self._num(dyn.get("loudness_lufs"))
        crest = self._num(st.get("crest_factor_db"))
        tp = self._num(integ.get("true_peak_max"))
        corr = self._num(st.get("phase_correlation"))
        fold = self._num(st.get("mono_fold_loss_db"))
        ms = self._num(st.get("mid_side_ratio_db"))
        noise = self._num(analysis.get("noise_floor_db"))
        trans = dyn.get("transients") or {}
        avg_micro = self._num(trans.get("avg_micro_crest")) if isinstance(trans, dict) else None

        if (self._num(dist.get("60-150Hz")) or 0) > 15:
            factors.append("high_bass_content")
        if (self._num(dist.get("20-60Hz")) or 0) > 8:
            factors.append("deep_sub_bass_content")
        if dr is not None and lufs is not None and crest is not None:
            if dr < 8 and lufs > -10 and crest < 12:
                factors.append("aggressive_limiting_signature")
        if tp is not None and tp > -0.5:
            factors.append("elevated_true_peak")
        for key in ("12-22kHz", "12-20kHz", "12-21kHz", "12-44kHz", "12-48kHz"):
            if (self._num(dist.get(key)) or 0) > 15:
                factors.append("extended_hf_content")
                break
        if fold is not None and fold < -1.0:
            factors.append("mono_fold_down_loss")
        if corr is not None and corr < 0.3:
            factors.append("low_phase_correlation")
        if ms is not None and ms < 5:
            factors.append("wide_stereo_image")
        if noise is not None and noise > -40:
            factors.append("noisy_source")
        if avg_micro is not None and avg_micro < 3.0:
            factors.append("possible_attack_limitation")
        if (self._num(dist.get("5-12kHz")) or 0) > 25:
            factors.append("bright_high_frequency_content")
        return sorted(set(factors))


# =============================================================================
# REPORT BUILDER (JSON RFC 8259 + TXT [A]..[J])
# =============================================================================
class ReportBuilder:
    """Construye el informe JSON y TXT conservando la organización del v1.0.0."""

    def __init__(self, tool_version: str = VERSION_STR):
        self.tool_version = tool_version

    # ---------------------------------------------------------------- JSON
    def build_json(self, analysis_before: Dict[str, Any], analysis_after: Optional[Dict[str, Any]],
                   plan: Dict[str, Any], result: Dict[str, Any],
                   comparison: Dict[str, Any], mvsep: Dict[str, Any],
                   genre: Dict[str, Any], era: Dict[str, Any], sonic: str,
                   difficulties: List[str], started_at: str, finished_at: str,
                   status: str, warnings: List[str], errors: List[str],
                   genre_source: str, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        b = analysis_before
        a = analysis_after or {}
        identity = b.get("identity", {}) or {}
        src = b.get("file", {}) or {}
        src_info = b.get("audio_info", {}) or {}
        out_file = (a.get("file", {}) or {}) if analysis_after else {}
        out_info = (a.get("audio_info", {}) or {}) if analysis_after else {}
        integ_b = b.get("integrity", {}) or {}
        integ_a = (a.get("integrity", {}) or {}) if analysis_after else {}
        dyn_b = b.get("dynamics", {}) or {}
        dyn_a = (a.get("dynamics", {}) or {}) if analysis_after else {}
        st_b = b.get("stereo_dynamics", {}) or {}
        st_a = (a.get("stereo_dynamics", {}) or {}) if analysis_after else {}

        def worst_dc(block):
            per = (block or {}).get("per_channel", {}) or {}
            vals = [abs(float(v.get("dc_offset_linear") or 0.0)) for v in per.values()]
            return max(vals) if vals else None

        report = {
            "tool": {"name": TOOL_NAME, "version": self.tool_version,
                     "module": "MVSEP_PRE_v2"},
            "status": status,
            "processing_metadata": {
                "started_at": started_at, "finished_at": finished_at,
                "mode": "single_file_preparation_for_mvsep",
                "non_destructive": True,
                "source_never_modified": True,
                "bit_exact_bypass": bool(result.get("bit_exact")),
                "physically_processed": not bool(result.get("bit_exact")),
                "size_limit_bytes": OPERATIONAL_SIZE_LIMIT_BYTES,
                "size_limit_note": SIZE_LIMIT_NOTE,
                "true_peak_method": TP_METHOD_LABEL,
                "priority_order": ["SIGNAL_INTEGRITY", "MEASUREMENT_ACCURACY",
                                   "OUTPUT_COMPATIBILITY", "OPERATIONAL_RELIABILITY"],
            },
            "identification": {
                "artist": identity.get("artist", ""),
                "title": identity.get("title", ""),
                "album": identity.get("album", ""),
                "album_artist": identity.get("album_artist", ""),
                "track_number": identity.get("track_number", ""),
                "year": identity.get("date", ""),
                "genre_tag_raw": identity.get("genre", ""),
                "isrc": identity.get("isrc", ""),
                "tags_source": ("flac_vorbis_comment_pure_python" if b.get("audio_info", {}).get("format") == "FLAC"
                                else ("wav_riff_info_pure_python" if b.get("audio_info", {}).get("format") in ("WAV", "WAVEX") else "none")),
            },
            "source": {
                "path": src.get("path"), "filename": src.get("name"),
                "format": src_info.get("format"), "sample_rate": src_info.get("samplerate"),
                "bit_depth": src_info.get("subtype"), "bits": src_info.get("bits"),
                "channels": src_info.get("channels"),
                "duration_sec": src_info.get("duration"),
                "size_bytes": src.get("size_bytes"), "sha256": src.get("sha256"),
                "is_float": src_info.get("is_float"),
                "is_pcm_integer": src_info.get("is_pcm_integer"),
            },
            "source_metrics": {
                "integrity": integ_b,
                "clipping": integ_b.get("clipping"),
                "dc_analysis": b.get("dc_analysis"),
                "spectrum": b.get("spectrum"),
                "spectrum_per_channel": b.get("spectrum_per_channel"),
                "spectrum_mid": b.get("spectrum_mid"),
                "spectrum_side": b.get("spectrum_side"),
                "dynamics": dyn_b,
                "stereo_dynamics": st_b,
                "hum": b.get("hum"),
                "hum_per_channel": b.get("hum_per_channel"),
                "noise_floor_db": b.get("noise_floor_db"),
                "noise_floor": b.get("noise_floor"),
                "mono_source": b.get("mono_source"),
                "channel_names": b.get("channel_names"),
                "computed": b.get("computed"),
            },
            "processing_plan": {
                "status": plan.get("status"),
                "intervention_default": plan.get("intervention_default"),
                "order_trace": plan.get("order_trace", []),
                "src_decision": plan.get("src_decision"),
                "dc_decision": plan.get("dc_decision"),
                "gain_decision": plan.get("gain_decision"),
                "bypass_decision": plan.get("bypass_decision"),
                "diagnostics_only": plan.get("diagnostics_only"),
                "format_plan": plan.get("format_plan"),
            },
            "operations_performed": result.get("operations_performed", []),
            "operations_not_performed": result.get("operations_not_performed", []),
            "format_selection": {
                "attempts": result.get("format_attempts", []),
                "final_format": result.get("final_format"),
                "final_bits": result.get("final_bits"),
                "tpdf_dither_applied": bool(result.get("dither_applied")),
                "measured_not_estimated": True,
            },
            "output": {
                "path": str(result.get("output_audio")) if result.get("output_audio") else None,
                "filename": Path(result["output_audio"]).name if result.get("output_audio") else None,
                "format": out_info.get("format"), "sample_rate": out_info.get("samplerate"),
                "bit_depth": out_info.get("subtype"), "bits": out_info.get("bits"),
                "channels": out_info.get("channels"),
                "duration_sec": out_info.get("duration"),
                "size_bytes": out_file.get("size_bytes"),
                "sha256": result.get("sha256_output") or out_file.get("sha256"),
                "codec_container": f"{out_info.get('format')}/{out_info.get('subtype')}",
                "bit_exact_copy": bool(result.get("bit_exact")),
            },
            "output_metrics": {
                "integrity": integ_a,
                "clipping": integ_a.get("clipping"),
                "dc_analysis": a.get("dc_analysis"),
                "spectrum": a.get("spectrum"),
                "spectrum_per_channel": a.get("spectrum_per_channel"),
                "spectrum_mid": a.get("spectrum_mid"),
                "spectrum_side": a.get("spectrum_side"),
                "dynamics": dyn_a,
                "stereo_dynamics": st_a,
                "hum": a.get("hum"),
                "hum_per_channel": a.get("hum_per_channel"),
                "noise_floor_db": a.get("noise_floor_db"),
                "noise_floor": a.get("noise_floor"),
                "computed": a.get("computed"),
            } if analysis_after else {},
            "before_after": comparison,
            "validation": result.get("validation", {}),
            "mvsep_compatibility": mvsep,
            "model_selection_hints": {
                "track_identity": {
                    "artist": identity.get("artist", ""), "title": identity.get("title", ""),
                    "album": identity.get("album", ""),
                    "album_artist": identity.get("album_artist", ""),
                    "track_number": identity.get("track_number", ""),
                    "year": identity.get("date", ""),
                },
                "genre": genre,
                "genre_profile_source": genre_source,
                "sonic_context": {"sonic_character": sonic, "era": era.get("era", "UNKNOWN"),
                                  "era_source": era.get("source", "UNKNOWN"),
                                  "era_confidence": era.get("confidence", "LOW")},
                "dynamics": {
                    "dr_avg_db": dyn_b.get("dr14_avg"),
                    "dr_metric": dyn_b.get("dr_metric"),
                    "loudness_lufs": dyn_b.get("loudness_lufs"),
                    "crest_factor_db": st_b.get("crest_factor_db"),
                    "avg_micro_crest": (dyn_b.get("transients") or {}).get("avg_micro_crest")
                        if isinstance(dyn_b.get("transients"), dict) else None,
                    "transient_status": (dyn_b.get("transients") or {}).get("transient_status")
                        if isinstance(dyn_b.get("transients"), dict) else "UNKNOWN",
                },
                "spectral": {
                    "centroid_hz": (b.get("spectrum") or {}).get("centroid"),
                    "estimated_lowpass_cutoff_hz": (b.get("spectrum") or {}).get("estimated_lowpass_cutoff"),
                    "energy_distribution_percent": (b.get("spectrum") or {}).get("energy_distribution_percent", {}),
                },
                "stereo": {
                    "phase_correlation": st_b.get("phase_correlation"),
                    "mid_side_ratio_db": st_b.get("mid_side_ratio_db"),
                    "mid_rms_db": st_b.get("mid_rms_db"),
                    "side_rms_db": st_b.get("side_rms_db"),
                    "mono_fold_loss_db": st_b.get("mono_fold_loss_db"),
                    "channels": st_b.get("channels"),
                },
                "signal_integrity": {
                    "true_peak_max_dbtp": integ_b.get("true_peak_max"),
                    "sample_peak_max_dbfs": integ_b.get("sample_peak_max"),
                    "dc_offset_worst_linear": worst_dc(integ_b),
                    "clipping_status": (integ_b.get("clipping") or {}).get("status"),
                    "clipping_certainty": (integ_b.get("clipping") or {}).get("certainty"),
                },
                "noise": {
                    "noise_floor_db": b.get("noise_floor_db"),
                    "hum_50hz_status": ((b.get("hum") or {}).get("50Hz") or {}).get("status", "UNKNOWN"),
                    "hum_60hz_status": ((b.get("hum") or {}).get("60Hz") or {}).get("status", "UNKNOWN"),
                },
                "difficulty_factors": difficulties,
            },
            "warnings": warnings,
            "errors": errors,
            "epistemic_labels": {
                "measurements": "VERIFIED_FACT (medidos sobre el archivo real de esta ejecución)",
                "true_peak": "EXPERIMENTAL_RESULT (método polifásico validado contra referencia 64x)",
                "dc_thresholds": "THEORETICAL_DEDUCTION (umbrales provisionales documentados)",
                "genre_era": "HYPOTHESIS (heurística contextual, nunca afecta el audio)",
                "mvsep_backend": "UNKNOWN (no se asume ningún comportamiento privado de MVSEP)",
            },
        }
        if extra:
            report["diagnostics_extended"] = extra
        return _sanitize_json(report)

    # ----------------------------------------------------------------- TXT
    def build_txt(self, report: Dict[str, Any]) -> str:
        lines: List[str] = []
        W = 72

        def sep(ch="─"):
            lines.append(ch * W)

        def eq():
            lines.append("═" * W)

        ident = report.get("identification", {}) or {}
        src = report.get("source", {}) or {}
        out = report.get("output", {}) or {}
        plan = report.get("processing_plan", {}) or {}
        mvsep = report.get("mvsep_compatibility", {}) or {}
        ba = report.get("before_after", {}) or {}
        hints = report.get("model_selection_hints", {}) or {}
        ops = report.get("operations_performed", []) or []
        skip = report.get("operations_not_performed", []) or []
        status = report.get("status", "UNKNOWN")

        eq()
        lines.append(f"  {APP_TITLE} v{self.tool_version}")
        lines.append("  Preprocesamiento forense de audio para MVSEP")
        eq()
        lines.append("")
        lines.append(f"  Archivo : {src.get('filename', 'N/D')}")
        lines.append(f"  Fecha   : {report.get('processing_metadata', {}).get('finished_at', 'N/D')}")
        lines.append(f"  Estado  : {status}")
        if report.get("processing_metadata", {}).get("bit_exact_bypass"):
            lines.append("  Modo    : COPIA BIT-EXACTA (SHA-256 origen == destino)")
        else:
            lines.append("  Modo    : PROCESADO FÍSICAMENTE (re-codificado)")
        lines.append("")

        sep()
        lines.append("[A] IDENTIFICACIÓN")
        sep()
        for label, key in (("Artista", "artist"), ("Título", "title"), ("Álbum", "album"),
                           ("Año", "year"), ("Género tag", "genre_tag_raw"),
                           ("ISRC", "isrc")):
            lines.append(f"  {label:<11}: {ident.get(key) or 'N/D'}")
        lines.append("")

        sep()
        lines.append("[B] ARCHIVO ORIGINAL")
        sep()
        lines.append(f"  Ruta       : {src.get('path', '')}")
        lines.append(f"  Formato    : {src.get('format', '')} / {src.get('bit_depth', '')}")
        lines.append(f"  SampleRate : {src.get('sample_rate', '')} Hz")
        lines.append(f"  Canales    : {src.get('channels', '')}")
        lines.append(f"  Duración   : {src.get('duration_sec', '')} s")
        lines.append(f"  Tamaño     : {(src.get('size_bytes') or 0)/1048576:.2f} MiB "
                     f"({src.get('size_bytes', 0)} bytes)")
        lines.append(f"  SHA-256    : {src.get('sha256', '')}")
        lines.append("")

        sm = report.get("source_metrics", {}) or {}
        integ_b = sm.get("integrity", {}) or {}
        dyn_b = sm.get("dynamics", {}) or {}
        st_b = sm.get("stereo_dynamics", {}) or {}
        clip_b = sm.get("clipping", {}) or {}
        sep()
        lines.append("[C] MÉTRICAS ORIGINALES (por canal: L / R / Mid / Side)")
        sep()
        lines.append(f"  True Peak       : {integ_b.get('true_peak_max', 'N/D')} dBTP "
                     f"[{integ_b.get('true_peak_method', '')}]")
        lines.append(f"  Sample Peak     : {integ_b.get('sample_peak_max', 'N/D')} dBFS")
        per_ch = integ_b.get("per_channel", {}) or {}
        for ck, cv in per_ch.items():
            lines.append(f"    {ck}: SP {cv.get('sample_peak_db')} dBFS | "
                         f"TP {cv.get('true_peak_db')} dBTP | "
                         f"DC {cv.get('dc_offset_db')} dB | {cv.get('clip_status')}")
        lines.append(f"  TT DR (DR14)    : {dyn_b.get('dr14_avg', 'N/D')} dB "
                     f"(por canal: {dyn_b.get('dr14')}) [{dyn_b.get('dr_metric', '')}]")
        lines.append(f"  Loudness        : {dyn_b.get('loudness_lufs', 'N/D')} LUFS")
        lines.append(f"  Crest Factor    : {st_b.get('crest_factor_db', 'N/D')} dB "
                     f"(por canal: {st_b.get('per_channel_crest_db')})")
        lines.append(f"  RMS global      : {st_b.get('rms_global_db', 'N/D')} dBFS "
                     f"(por canal: {st_b.get('per_channel_rms_db')})")
        lines.append(f"  Correlación     : {st_b.get('phase_correlation')}"
                     f"{'  (N/A: fuente mono)' if st_b.get('channels') == 1 else ''}")
        lines.append(f"  Mid / Side RMS  : {st_b.get('mid_rms_db')} / {st_b.get('side_rms_db')} dBFS "
                     f"(M/S {st_b.get('mid_side_ratio_db')} dB)")
        lines.append(f"  Pérdida mono    : {st_b.get('mono_fold_loss_db')} dB")
        lines.append(f"  Recorte         : {clip_b.get('status', 'N/D')} — {clip_b.get('detail', '')}")
        lines.append(f"  Piso de ruido   : {sm.get('noise_floor_db')} dBFS")
        hum = sm.get("hum", {}) or {}
        lines.append(f"  Hum 50/60 Hz    : {((hum.get('50Hz') or {}).get('status'))} / "
                     f"{((hum.get('60Hz') or {}).get('status'))}")
        dc = (sm.get("dc_analysis") or {}).get("per_channel", []) or []
        for d in dc:
            lines.append(f"  DC {d.get('channel')}: media {d.get('mean_db')} dBFS, "
                         f"dispersión rel. {d.get('relative_spread')} -> {d.get('verdict')}")
        lines.append("")

        sep()
        lines.append("[D] PLAN DE PROCESAMIENTO")
        sep()
        lines.append(f"  Estado     : {plan.get('status', 'N/D')}")
        lines.append(f"  Intervención por defecto: {plan.get('intervention_default')}")
        lines.append(f"  Orden      : {' -> '.join(plan.get('order_trace', [])) or '(sin operaciones)'}")
        for key, label in (("src_decision", "SRC"), ("dc_decision", "DC"),
                           ("gain_decision", "GANANCIA"), ("bypass_decision", "BYPASS")):
            d = plan.get(key, {}) or {}
            decision = d.get("decision", "N/A")
            if key == "bypass_decision":
                decision = "ELIGIBLE" if d.get("eligible") else "NOT_ELIGIBLE"
            lines.append(f"  {label:<10} : {decision}")
            lines.append(f"               {d.get('reason', '')}")
        lines.append("")

        sep()
        lines.append("[E] OPERACIONES REALIZADAS")
        sep()
        if ops:
            for i, op in enumerate(ops, 1):
                lines.append(f"  {i}. {op.get('op', 'N/D')}")
                for k, v in (op.get("params", {}) or {}).items():
                    lines.append(f"       {k}: {v}")
                lines.append(f"       Motivo: {op.get('reason', '')}")
                lines.append("")
        else:
            lines.append("  (ninguna operación aplicada)")
            lines.append("")

        sep()
        lines.append("[F] OPERACIONES NO APLICADAS")
        sep()
        if skip:
            for op in skip:
                lines.append(f"  - {op.get('op', 'N/D')}: {op.get('reason', '')}")
        else:
            lines.append("  (todas las operaciones planificadas se ejecutaron)")
        lines.append("")

        sep()
        lines.append("[G] FORMATO FINAL (medido, no estimado)")
        sep()
        lines.append(f"  Formato     : {out.get('format', 'N/D')} / {out.get('bit_depth', '')} "
                     f"({out.get('bits')} bits)")
        lines.append(f"  SampleRate  : {out.get('sample_rate', 'N/D')} Hz")
        lines.append(f"  Canales     : {out.get('channels', 'N/D')}")
        lines.append(f"  Duración    : {out.get('duration_sec', 'N/D')} s")
        lines.append(f"  Tamaño      : {(out.get('size_bytes') or 0)/1048576:.2f} MiB "
                     f"({out.get('size_bytes', 0)} bytes) — "
                     f"margen {OPERATIONAL_SIZE_LIMIT_BYTES - int(out.get('size_bytes') or 0)} bytes")
        lines.append(f"  SHA-256     : {out.get('sha256', 'N/D')}")
        lines.append(f"  Bit-exacto  : {'SÍ' if out.get('bit_exact_copy') else 'NO'}")
        fs_block = report.get("format_selection", {}) or {}
        for at in fs_block.get("attempts", []) or []:
            lines.append(f"    intento: {at.get('format')} {at.get('bits')} bits -> "
                         f"{at.get('bytes')} bytes, aceptado={at.get('accepted')}")
        lines.append(f"  Dither TPDF : {'SÍ' if fs_block.get('tpdf_dither_applied') else 'NO'}")
        lines.append("")

        sep()
        lines.append("[H] COMPARACIÓN BEFORE / AFTER")
        sep()
        for key, entry in ba.items():
            b = entry.get("before")
            a = entry.get("after")
            d = entry.get("delta")
            if d is None:
                lines.append(f"  {key:28s}: {b} -> {a}")
            else:
                lines.append(f"  {key:28s}: {b} -> {a}  (delta {d:+.4f})")
        lines.append("")

        sep()
        lines.append("[I] VALIDACIÓN Y COMPATIBILIDAD MVSEP")
        sep()
        val = report.get("validation", {}) or {}
        for chk in val.get("checks", []) or []:
            mark = "OK " if chk.get("pass") else "FAIL"
            lines.append(f"  [{mark}] {chk.get('check')}")
        lines.append(f"  Apto para MVSEP: {'SÍ' if mvsep.get('apt') else 'NO'}")
        lines.append(f"  Motivo          : {mvsep.get('reason', '')}")
        lines.append(f"  Nota de tamaño  : {mvsep.get('size_limit_note', '')}")
        lines.append("")

        sep()
        lines.append("[J] CONTEXTO PARA SELECCIÓN DE MODELO MVSEP")
        sep()
        genre = hints.get("genre", {}) or {}
        sonic = hints.get("sonic_context", {}) or {}
        lines.append(f"  Género detectado : {genre.get('value', '')} "
                     f"(fuente: {genre.get('source', '')}, confianza: {genre.get('confidence', '')})")
        lines.append(f"  Carácter sónico  : {sonic.get('sonic_character', '')}")
        lines.append(f"  Era contextual   : {sonic.get('era', '')} (fuente: {sonic.get('era_source', '')})")
        factors = hints.get("difficulty_factors", []) or []
        lines.append("  Factores de dificultad:" +
                     ("" if factors else " (ninguno)"))
        for f in factors:
            lines.append(f"    - {f}")
        lines.append("")

        warns = report.get("warnings", []) or []
        errs = report.get("errors", []) or []
        if warns or errs:
            sep()
            lines.append("[K] AVISOS Y ERRORES")
            sep()
            for w in warns:
                lines.append(f"  [!] {w}")
            for e in errs:
                lines.append(f"  [X] {e}")
            lines.append("")

        eq()
        if status == "READY":
            lines.append("  ARCHIVO APTO PARA MVSEP")
        elif status == "READY_WITH_WARNINGS":
            lines.append("  ARCHIVO APTO PARA MVSEP (CON AVISOS)")
        elif status == "REJECTED":
            lines.append("  ARCHIVO NO APTO PARA MVSEP (RECHAZADO)")
        else:
            lines.append("  VALIDACIÓN FALLIDA: ARCHIVO NO APTO PARA MVSEP")
        eq()
        return "\n".join(lines)


# =============================================================================
# ORQUESTADOR POR ARCHIVO / LOTE
# =============================================================================
class BatchOrchestrator:
    """Pipeline completo por archivo, independiente y tolerante a fallos."""

    def __init__(self, output_dir: Path, profile_file: Optional[Path] = None):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.analyzer = ForensicAnalyzer()
        self.engine = DecisionEngine()
        self.processor = ProcessorAndAuditor(self.analyzer)
        self.auditor = Auditor(self.analyzer)
        self.report_builder = ReportBuilder()
        self.context = GenreContextHelper(profile_file)

    # --------------------------------------------------------- nombres
    @staticmethod
    def _reserve_triplet(out_dir: Path, stem: str, ext: str) -> Tuple[Path, Path, Path]:
        """
        Reserva un trío (audio, json, txt) con el MISMO sufijo y sin bucles
        infinitos ni sobrescrituras.
        """
        out_dir = Path(out_dir)
        ext = ext.lstrip(".")
        for n in range(1, MAX_COLLISION_SLOTS + 1):
            base = stem if n == 1 else f"{stem}_{n}"
            audio = out_dir / f"{base}.{ext}"
            js = out_dir / f"{base}.json"
            tx = out_dir / f"{base}.txt"
            if not (audio.exists() or js.exists() or tx.exists()):
                return audio, js, tx
        raise RuntimeError("No hay nombres de salida libres disponibles")

    # --------------------------------------------------------- pipeline
    def process_single(self, source_path: Path) -> Dict[str, Any]:
        started_at = datetime.now().isoformat(timespec="seconds")
        summary: Dict[str, Any] = {
            "source": str(source_path), "filename": Path(source_path).name,
            "status": "UNKNOWN", "reason": "", "output_audio": None,
            "output_json": None, "output_txt": None, "duration_sec": None,
            "genre_hint": None, "warnings": [], "errors": [],
        }
        try:
            analysis_before = self.analyzer.analyze_full(Path(source_path))
        except Exception as exc:
            summary.update(status="ERROR", reason=f"Excepción en el análisis inicial: {exc}")
            return summary
        if analysis_before.get("status") != "OK":
            summary.update(status=analysis_before.get("status", "REJECTED"),
                           reason=analysis_before.get("reason", "Análisis inicial fallido."))
            return summary

        analysis_before = copy.deepcopy(analysis_before)  # nunca se muta
        size_mb = analysis_before.get("file", {}).get("size_mb", 0)
        if size_mb and size_mb > 100:
            print(f"       [i] Archivo de entrada grande ({size_mb:.1f} MB). Procesando en bloques para no consumir RAM.")
        summary["duration_sec"] = analysis_before.get("audio_info", {}).get("duration")

        plan = self.engine.build_plan(analysis_before)
        if plan["status"] == "REJECT":
            summary.update(status="REJECTED", reason=plan["src_decision"]["reason"])
            return summary

        metrics = {
            "dr14_avg": analysis_before.get("dynamics", {}).get("dr14_avg"),
            "loudness_lufs": analysis_before.get("dynamics", {}).get("loudness_lufs"),
            "crest_factor_db": analysis_before.get("stereo_dynamics", {}).get("crest_factor_db"),
            "spectral_centroid": analysis_before.get("spectrum", {}).get("centroid"),
            "energy_2_5k": (analysis_before.get("spectrum", {}).get("energy_distribution_percent") or {}).get("2-5kHz"),
            "energy_60_150": (analysis_before.get("spectrum", {}).get("energy_distribution_percent") or {}).get("60-150Hz"),
            "phase_correlation": analysis_before.get("stereo_dynamics", {}).get("phase_correlation"),
            "mid_side_ratio_db": analysis_before.get("stereo_dynamics", {}).get("mid_side_ratio_db"),
        }
        genre = self.context.detect_genre(analysis_before.get("tags", {}),
                                          analysis_before.get("identity", {}), metrics)
        release_year = None
        date_tag = str((analysis_before.get("identity") or {}).get("date") or "")
        if date_tag:
            import re as _re
            m = _re.search(r"\b(?:19|20)\d{2}\b", date_tag)
            if m:
                release_year = int(m.group(0))
        era = self.context.detect_era(metrics, release_year)
        sonic = self.context.classify_sonic_character(metrics)
        difficulties = self.context.difficulty_factors(analysis_before)
        summary["genre_hint"] = genre.get("value")

        # Ejecución
        ext = "flac" if plan["bypass_decision"]["eligible"] and \
            str(analysis_before.get("audio_info", {}).get("format")).upper() == "FLAC" else \
            ("wav" if plan["bypass_decision"]["eligible"] else
             ("flac" if plan["format_plan"]["prefer_format"] == "FLAC" else "wav"))
        audio_path, json_path, txt_path = self._reserve_triplet(
            self.output_dir, Path(source_path).stem, ext)
        result = self.processor.execute(Path(source_path), analysis_before, plan,
                                        self.output_dir)
        # Reubicar la salida del procesador al nombre reservado (evita carreras)
        produced = result.get("output_audio")
        if produced is not None:
            produced = Path(produced)
            if produced != audio_path:
                try:
                    if audio_path.exists():
                        audio_path, json_path, txt_path = self._reserve_triplet(
                            self.output_dir, Path(source_path).stem, produced.suffix.lstrip("."))
                    produced.rename(audio_path)
                    result["output_audio"] = audio_path
                except OSError:
                    audio_path = produced
                    json_path = produced.with_suffix(".json")
                    txt_path = produced.with_suffix(".txt")
            result["output_audio"] = audio_path
            json_path = audio_path.with_suffix(".json")
            txt_path = audio_path.with_suffix(".txt")

        if result["status"] not in ("READY",):
            status = result["status"] if result["status"] != "ERROR" else "REJECTED"
            summary.update(status=status, reason=result.get("reason", ""),
                           output_audio=str(result["output_audio"]) if result.get("output_audio") else None)
            # Aun así se emite un informe mínimo para trazabilidad
            report = self.report_builder.build_json(
                analysis_before, None, plan, result, {}, {"apt": False, "checks": [],
                                                          "reason": result.get("reason", "")},
                genre, era, sonic, difficulties, started_at,
                datetime.now().isoformat(timespec="seconds"), status,
                summary["warnings"], [result.get("reason", "")] or summary["errors"],
                self.context.source)
            self._write_reports(report, self.output_dir, Path(source_path).stem, summary)
            return summary

        # Auditoría independiente
        validation = self.auditor.validate(Path(source_path), analysis_before, result)
        result["validation"] = validation
        warnings = list(validation.get("warnings", []))
        errors = list(validation.get("errors", []))
        if not validation.get("passed"):
            status = "VALIDATION_FAILED"
        elif warnings:
            status = "READY_WITH_WARNINGS"
        else:
            status = "READY"
        if status in ("READY", "READY_WITH_WARNINGS"):
            if result.get("bit_exact"):
                warnings.append("Copia bit-exacta verificada por SHA-256: cero alteración "
                                "de muestras, profundidad, canales y metadatos.")
            if result.get("dither_applied"):
                warnings.append("Se aplicó dither TPDF por reducción real de profundidad "
                                "de bits entera.")
        report = self.report_builder.build_json(
            analysis_before, validation.get("analysis_after"), plan, result,
            validation.get("comparison", {}), validation.get("mvsep_compatibility", {}),
            genre, era, sonic, difficulties, started_at,
            datetime.now().isoformat(timespec="seconds"), status, warnings, errors,
            self.context.source)
        written = self._write_reports(report, self.output_dir,
                                      Path(source_path).stem, summary,
                                      prefer=(audio_path, json_path, txt_path))
        fail_reason = validation.get("mvsep_compatibility", {}).get("reason", "")
        if status == "VALIDATION_FAILED":
            fail_reason = "; ".join(errors) if errors else "Fallo de validación"
        summary.update(status=status,
                       reason=fail_reason,
                       output_audio=str(audio_path), warnings=warnings, errors=errors)
        summary["output_json"] = written.get("json")
        summary["output_txt"] = written.get("txt")
        return summary

    def _write_reports(self, report: Dict[str, Any], out_dir: Path, stem: str,
                       summary: Dict[str, Any],
                       prefer: Optional[Tuple[Path, Path, Path]] = None) -> Dict[str, Optional[str]]:
        json_path: Optional[Path] = None
        txt_path: Optional[Path] = None
        if prefer and prefer[0] is not None:
            audio, json_path, txt_path = prefer
        else:
            audio, json_path, txt_path = self._reserve_triplet(out_dir, stem, "json")
        if json_path is None or txt_path is None:
            try:
                json_path = Path(audio).with_suffix(".json")
                txt_path = Path(audio).with_suffix(".txt")
            except Exception:
                return {"json": None, "txt": None}
        try:
            with open(json_path, "w", encoding="utf-8") as fh:
                json.dump(_sanitize_json(report), fh, indent=2, ensure_ascii=False,
                          allow_nan=False)
        except Exception as exc:
            summary.setdefault("errors", []).append(f"No se pudo escribir el JSON: {exc}")
            json_path = None
        try:
            with open(txt_path, "w", encoding="utf-8") as fh:
                fh.write(self.report_builder.build_txt(report))
        except Exception as exc:
            summary.setdefault("errors", []).append(f"No se pudo escribir el TXT: {exc}")
            txt_path = None
        return {"json": str(json_path) if json_path else None,
                "txt": str(txt_path) if txt_path else None}

    # ------------------------------------------------------------- lote
    def process_batch(self, files: List[Path]) -> Dict[str, Any]:
        total = len(files)
        results = []
        counters = {"READY": 0, "READY_WITH_WARNINGS": 0, "REJECTED": 0,
                    "VALIDATION_FAILED": 0, "ERROR": 0, "UNKNOWN": 0}
        print("")
        print("=" * 65)
        print(f"  PROCESANDO {total} ARCHIVO(S)")
        print("=" * 65)
        print("")
        for idx, f in enumerate(files, 1):
            print(f"[{idx}/{total}] {Path(f).name}")
            try:
                res = self.process_single(Path(f))
            except Exception as exc:
                res = {"source": str(f), "filename": Path(f).name, "status": "ERROR",
                       "reason": f"Excepción no controlada: {exc}"}
            results.append(res)
            status = res.get("status", "UNKNOWN")
            counters[status] = counters.get(status, 0) + 1
            mark = {"READY": "✓", "READY_WITH_WARNINGS": "!",
                    "REJECTED": "✗", "VALIDATION_FAILED": "✗"}.get(status, "!")
            print(f"       [{mark}] {status}: {res.get('reason', '')}")
            if res.get("output_audio"):
                print(f"           audio: {res['output_audio']}")
            print("")

        summary = {
            "tool": TOOL_NAME, "version": VERSION_STR,
            "processed_at": datetime.now().isoformat(timespec="seconds"),
            "output_dir": str(self.output_dir), "total": total,
            "counters": counters, "results": _sanitize_json(results),
        }
        summary_path = None
        if total > 1:
            summary_path = self.output_dir / "_BATCH_SUMMARY.json"
            try:
                with open(summary_path, "w", encoding="utf-8") as fh:
                    json.dump(_sanitize_json(summary), fh, indent=2, ensure_ascii=False,
                              allow_nan=False)
            except Exception:
                summary_path = None
        print("=" * 65)
        print("  RESUMEN FINAL")
        print("=" * 65)
        for k, v in counters.items():
            if v > 0:
                print(f"  {k:20s}: {v}")
        print("=" * 65)
        if summary_path is not None:
            print(f"  Resumen completo: {summary_path}")
        else:
            print("  (Sin _BATCH_SUMMARY.json: lote de un solo archivo)")
        print("")
        return summary


# =============================================================================
# CLI (flujo interactivo idéntico al original)
# =============================================================================
class CLI:
    """
    Interfaz interactiva estilo CUE Splitter: detección de archivos, listado
    numerado, selección flexible, carpeta de salida, confirmación.

    Diferencias documentadas respecto de v1.0.0 (todas por defecto inseguro):
      1. Ruta fija `/storage/emulated/0/...` -> se comprueba en tiempo de
         ejecución y, si no es accesible, se ofrece alternativa interactiva
         (nunca se aborta ni se escribe en una ruta inexistente).
      2. Los nombres de salida ya no pueden colisionar en bucle infinito.
    """

    def __init__(self):
        self.analyzer = ForensicAnalyzer()

    # ---------------------------------------------------- presentación
    @staticmethod
    def _sep(char: str = "=", width: int = 65):
        print(char * width)

    @staticmethod
    def _human_duration(seconds) -> str:
        return human_duration(seconds)

    # ------------------------------------------------------ detección
    def scan_folder(self, folder: Path) -> List[Path]:
        if not folder.is_dir():
            return []
        files = []
        try:
            for entry in sorted(folder.iterdir()):
                try:
                    if entry.is_file() and entry.suffix.lower() in ACCEPTED_EXTENSIONS:
                        files.append(entry)
                except OSError:
                    continue
        except OSError:
            return []
        return files

    def _list_files(self, files: List[Path]) -> List[Dict[str, Any]]:
        rows = []
        for idx, f in enumerate(files, 1):
            info = self.analyzer.get_file_info(f)
            size_bytes = self.analyzer.get_file_size(f)
            row = {
                "index": idx, "path": f, "name": f.name, "ext": f.suffix.lower(),
                "duration": None, "samplerate": None, "bits": None, "channels": None,
                "size_mb": _round_or_none(size_bytes / (1024 * 1024), 2),
                "valid": False, "reason": "",
            }
            if info is None:
                row["reason"] = "sf.info falló"
                rows.append(row)
                continue
            row["duration"] = float(getattr(info, "duration", 0.0) or 0.0)
            row["samplerate"] = int(getattr(info, "samplerate", 0) or 0)
            row["bits"] = str(getattr(info, "subtype", "") or "")
            row["channels"] = int(getattr(info, "channels", 0) or 0)
            valid, reason = self.analyzer.validate_input(f, info)
            row["valid"] = valid
            row["reason"] = "" if valid else reason
            rows.append(row)
        return rows

    def _print_table(self, rows: List[Dict[str, Any]]):
        self._sep()
        print("  ARCHIVOS DETECTADOS")
        self._sep()
        print(f"  {'#':>3}  {'NOMBRE':<40} {'DUR':>8} {'SR':>7} {'BITS':>9} {'MB':>6}")
        print(f"  {'---':>3}  {'-'*40} {'-'*8} {'-'*7} {'-'*9} {'-'*6}")
        for r in rows:
            name = r["name"]
            if len(name) > 40:
                name = name[:37] + "..."
            dur = self._human_duration(r["duration"]) if r["duration"] else "N/D"
            sr = f"{r['samplerate']}" if r["samplerate"] else "N/D"
            bits = r["bits"] or "N/D"
            mb = f"{r['size_mb']:.1f}" if r["size_mb"] is not None else "N/D"
            flag = "✓" if r["valid"] else "✗"
            print(f"  {r['index']:>3}  {name:<40} {dur:>8} {sr:>7} {bits:>9} {mb:>6}  {flag}")
        self._sep()

    @staticmethod
    def _parse_selection(raw: str, max_idx: int) -> Optional[List[int]]:
        raw = raw.strip().lower()
        if raw == "q":
            return None
        if raw == "all":
            return list(range(1, max_idx + 1))
        try:
            chosen = set()
            for part in raw.split(","):
                part = part.strip()
                if not part:
                    continue
                if "-" in part:
                    a, b = part.split("-", 1)
                    a_i, b_i = int(a), int(b)
                    if a_i < 1 or b_i > max_idx or a_i > b_i:
                        return []
                    chosen.update(range(a_i, b_i + 1))
                else:
                    n = int(part)
                    if n < 1 or n > max_idx:
                        return []
                    chosen.add(n)
            return sorted(chosen)
        except Exception:
            return []

    # --------------------------------------------------- carpeta salida
    @staticmethod
    def _storage_root_candidates() -> List[Path]:
        cands = [DEFAULT_OUTPUT_DIR]
        cands.append(TERMUX_SHARED_DOWNLOAD)
        try:
            cands.append(Path.home() / "storage" / "downloads" /
                         "SGM Music" / "Proyecto MVSEP")
        except Exception:
            pass
        try:
            cands.append(Path.cwd() / "MVSEP_PREP_OUTPUT")
        except Exception:
            pass
        return cands

    def _resolve_default_output_root(self) -> Tuple[Path, Optional[str]]:
        """Primera ruta escribible entre las candidatas; nunca falla con excepción."""
        for cand in self._storage_root_candidates():
            try:
                cand.mkdir(parents=True, exist_ok=True)
                probe = cand / ".mvsep_write_test"
                with open(probe, "w", encoding="utf-8") as fh:
                    fh.write("ok")
                probe.unlink()
                note = None
                if cand != DEFAULT_OUTPUT_DIR:
                    note = (f"La ruta original {DEFAULT_OUTPUT_DIR} no es accesible; se usa "
                            f"{cand}.")
                return cand, note
            except Exception:
                continue
        return Path.cwd(), "Ninguna ruta compartida accesible; se usa el directorio actual."

    def _ask_output_dir(self, default_dir: Optional[Path] = None) -> Optional[Path]:
        if default_dir is None:
            default_dir = Path.cwd() / "MVSEP_PREP_OUTPUT"
        try:
            raw = input(f"  Carpeta de salida [{default_dir}]: ").strip()
        except EOFError:
            return None
        if not raw:
            return default_dir
        return Path(raw).expanduser()

    def _check_dependencies(self) -> List[str]:
        warnings = []
        if not HAS_SOXR:
            warnings.append("soxr no instalado: la conversión de frecuencia de muestreo "
                            "usará sox/ffmpeg/SciPy (con filtro antialias validado). "
                            "Instala con: pip install soxr")
        if not HAS_SOX_BIN:
            warnings.append("sox no encontrado: SRC usará soxr o SciPy. "
                            "Instala con: pkg install sox")
        if not HAS_FFMPEG_BIN:
            warnings.append("ffmpeg no encontrado: no se usará como motor alternativo de SRC. "
                            "Instala con: pkg install ffmpeg")
        if not HAS_METAFLAC:
            warnings.append("metaflac no encontrado: los tags FLAC se leen con el parser "
                            "Vorbis interno (sin pérdida de funcionalidad). "
                            "Instala con: pkg install flac")
        return warnings

    # ------------------------------------------------------------- run
    def run(self) -> int:
        warnings = self._check_dependencies()
        if warnings:
            print("")
            print("[!] Avisos de dependencias opcionales:")
            for w in warnings:
                print(f"    - {w}")
            print("")

        print("")
        self._sep()
        print(f"  {APP_TITLE} v{VERSION_STR}")
        print("  Preprocesamiento forense de audio para MVSEP")
        self._sep()
        print("")
        print("  Formatos admitidos : WAV, FLAC")
        print("  Sample rate mínimo : 44.1 kHz")
        print(f"  Límite de salida   : {OPERATIONAL_SIZE_LIMIT_BYTES:,} bytes decimales (límite MVSEP)")
        print("  Fidelidad          : intervención cero por defecto, sin targets fijos")
        print("")

        try:
            raw_input_path = input("  Ruta de archivo o carpeta: ").strip()
        except EOFError:
            print("[X] Sin entrada. Abortando.")
            return 1
        if not raw_input_path:
            print("[X] Ruta vacía. Abortando.")
            return 1

        input_path = Path(raw_input_path).expanduser()
        if not input_path.exists():
            print(f"[X] Ruta inexistente: {input_path}")
            return 1

        if input_path.is_file():
            if input_path.suffix.lower() not in ACCEPTED_EXTENSIONS:
                print(f"[X] Formato no admitido: {input_path.suffix}. Sólo WAV/FLAC.")
                return 1
            files_pool = [input_path]
            print("")
            print(f"  Archivo individual: {input_path.name}")
        elif input_path.is_dir():
            files_pool = self.scan_folder(input_path)
            if not files_pool:
                print(f"[X] No se encontraron archivos WAV/FLAC en: {input_path}")
                return 1
        else:
            print(f"[X] Ruta no válida: {input_path}")
            return 1

        rows = self._list_files(files_pool)
        print("")
        self._print_table(rows)

        if len(rows) == 1:
            selected_indices = [1]
            print("  Selección automática: único archivo")
        else:
            while True:
                try:
                    raw = input("  Seleccione archivos (ej: all | 1,3,5 | 1-5 | q): ").strip()
                except EOFError:
                    print("  [X] stdin cerrado. Cancelando.")
                    return 1
                parsed = self._parse_selection(raw, len(rows))
                if parsed is None:
                    print("  Cancelado por el usuario.")
                    return 0
                if parsed:
                    selected_indices = parsed
                    break
                print("  [X] Formato inválido. Ejemplos: all | 1,3,5 | 1-5 | q")

        selected_rows = [rows[i - 1] for i in selected_indices]

        invalid = [r for r in selected_rows if not r["valid"]]
        if invalid:
            print("")
            print("  [!] Algunos archivos seleccionados no son válidos:")
            for r in invalid:
                print(f"      - {r['name']}: {r['reason']}")
            try:
                confirm = input("  ¿Continuar de todos modos? (s/n) [n]: ").strip().lower()
            except EOFError:
                confirm = "n"
            if confirm != "s":
                selected_rows = [r for r in selected_rows if r["valid"]]
                if not selected_rows:
                    print("  [X] Sin archivos válidos tras filtrar. Cancelando.")
                    return 1

        print("")
        root, note = self._resolve_default_output_root()
        if note:
            print(f"  [!] {note}")
        batch_subdir_name = datetime.now().strftime(BATCH_SUBDIR_FORMAT)
        out_dir = root / batch_subdir_name
        print(f"  Carpeta base : {root}")
        print(f"  Batch actual : {batch_subdir_name}")
        try:
            out_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            print(f"  [!] No se pudo crear {out_dir} ({exc}). Se solicitará otra ruta.")
            chosen = self._ask_output_dir(Path.cwd() / "MVSEP_PREP_OUTPUT")
            if chosen is None:
                print("  Cancelado por el usuario.")
                return 0
            out_dir = chosen
            try:
                out_dir.mkdir(parents=True, exist_ok=True)
            except OSError as exc2:
                print(f"[X] No se pudo crear la carpeta de salida: {exc2}")
                return 1

        print("")
        self._sep()
        print("  RESUMEN DE SELECCIÓN")
        self._sep()
        print(f"  Archivos a procesar : {len(selected_rows)}")
        for r in selected_rows:
            print(f"    - {r['name']}")
        print(f"  Carpeta de salida   : {out_dir}")
        print(f"  Carpeta de originales: {input_path.parent}  (no se modifica)")
        self._sep()
        try:
            confirm = input("  ¿Comenzar el procesamiento? (s/n) [s]: ").strip().lower()
        except EOFError:
            confirm = "s"
        if confirm and confirm != "s":
            print("  Cancelado por el usuario.")
            return 0

        paths = [r["path"] for r in selected_rows]
        orchestrator = BatchOrchestrator(out_dir)
        summary = orchestrator.process_batch(paths)
        ok = summary["counters"].get("READY", 0) + summary["counters"].get("READY_WITH_WARNINGS", 0)
        return 0 if ok > 0 else 2


# =============================================================================
# ENTRY POINT
# =============================================================================
def main():
    try:
        exit_code = CLI().run()
    except KeyboardInterrupt:
        print("")
        print("[!] Interrumpido por el usuario.")
        exit_code = 130
    except Exception as exc:
        print(f"[X] Error no controlado: {exc}")
        exit_code = 1
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
