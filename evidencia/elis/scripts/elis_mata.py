import soundfile as sf
import numpy as np
import json, csv
from pathlib import Path

AUDIO = Path("/storage/emulated/0/Download/SGM Music/Proyecto MVSEP/Proyecto renovado Nov/Elis - Die Stadt/CodeRabbit_Audios/Elis - Die Stadt.flac")
OUT = AUDIO.parent
JSON_OUT = OUT / "MATA_caracterizacion_Elis.json"
CSV_OUT = OUT / "MATA_tramos_Elis.csv"

BANDS = [
    ("20-60", 20, 60), ("60-120", 60, 120),
    ("120-250", 120, 250), ("250-500", 250, 500),
    ("500-1k", 500, 1000), ("1k-2k", 1000, 2000),
    ("2k-4k", 2000, 4000), ("4k-8k", 4000, 8000),
    ("8k-16k", 8000, 16000), ("16k-20k", 16000, 20000)
]

def db(x):
    return float(20 * np.log10(max(float(x), 1e-12)))

def spectral_features(x, sr, nfft, window):
    spec = np.abs(np.fft.rfft(x * window, n=nfft)).astype(np.float64)
    power = spec * spec
    total = float(power.sum()) + 1e-20
    freqs = np.fft.rfftfreq(nfft, 1.0 / sr)

    centroid = float((freqs * power).sum() / total)
    positive = power[power > 0]
    flatness = float(np.exp(np.mean(np.log(positive + 1e-20))) /
                     (np.mean(power) + 1e-20))

    distribution = power / total
    band_pct = {}
    for name, lo, hi in BANDS:
        mask = (freqs >= lo) & (freqs < hi)
        band_pct[name] = round(float(distribution[mask].sum() * 100), 4)

    mag = spec / (spec.sum() + 1e-20)
    return centroid, flatness, band_pct, mag

if not AUDIO.is_file():
    raise SystemExit(f"No se encuentra el archivo: {AUDIO}")

with sf.SoundFile(str(AUDIO)) as f:
    sr = f.samplerate
    channels = f.channels
    frames_total = len(f)
    if channels != 2:
        raise SystemExit(f"Se esperaba estéreo; se detectaron {channels} canales.")

    block = sr  # ventanas de 1 segundo
    nfft = 65536
    window = np.hanning(block).astype(np.float32)

    rows = []
    prev_mag = None
    flux_values = []

    # Acumuladores para correlación estéreo global
    sum_l = sum_r = sum_l2 = sum_r2 = sum_lr = 0.0
    count = 0

    for start in range(0, frames_total, block):
        f.seek(start)
        x = f.read(min(block, frames_total - start), dtype="float32", always_2d=True)
        valid = len(x)
        if valid == 0:
            continue

        if valid < block:
            padded = np.zeros((block, 2), dtype=np.float32)
            padded[:valid] = x
            x = padded

        l = x[:, 0]
        r = x[:, 1]
        mid = (l + r) * 0.5
        side = (l - r) * 0.5

        sum_l += float(np.sum(l[:valid], dtype=np.float64))
        sum_r += float(np.sum(r[:valid], dtype=np.float64))
        sum_l2 += float(np.sum(l[:valid].astype(np.float64)**2))
        sum_r2 += float(np.sum(r[:valid].astype(np.float64)**2))
        sum_lr += float(np.sum(l[:valid].astype(np.float64) * r[:valid].astype(np.float64)))
        count += valid

        rms_l = float(np.sqrt(np.mean(l[:valid].astype(np.float64)**2)))
        rms_r = float(np.sqrt(np.mean(r[:valid].astype(np.float64)**2)))
        peak_l = float(np.max(np.abs(l[:valid])))
        peak_r = float(np.max(np.abs(r[:valid])))

        cl, fl, bl, ml = spectral_features(l, sr, nfft, window)
        cr, fr, br, mr = spectral_features(r, sr, nfft, window)
        _, _, bm, _ = spectral_features(mid, sr, nfft, window)
        _, _, bs, _ = spectral_features(side, sr, nfft, window)

        mag = (ml + mr) * 0.5
        flux = 0.0 if prev_mag is None else float(np.maximum(mag - prev_mag, 0).sum())
        prev_mag = mag
        flux_values.append(flux)

        rows.append({
            "start_s": round(start / sr, 3),
            "end_s": round((start + valid) / sr, 3),
            "rms_L_dbfs": round(db(rms_l), 3),
            "rms_R_dbfs": round(db(rms_r), 3),
            "peak_L_dbfs": round(db(peak_l), 3),
            "peak_R_dbfs": round(db(peak_r), 3),
            "crest_L_db": round(db(peak_l / max(rms_l, 1e-12)), 3),
            "crest_R_db": round(db(peak_r / max(rms_r, 1e-12)), 3),
            "centroid_L_hz": round(cl, 2),
            "centroid_R_hz": round(cr, 2),
            "flatness_L": round(fl, 6),
            "flatness_R": round(fr, 6),
            "spectral_flux": round(flux, 7),
            "bands_L_pct": bl,
            "bands_R_pct": br,
            "bands_M_pct": bm,
            "bands_S_pct": bs
        })

# Correlación global L/R con eliminación de componente DC
mean_l = sum_l / count
mean_r = sum_r / count
cov = sum_lr / count - mean_l * mean_r
var_l = sum_l2 / count - mean_l**2
var_r = sum_r2 / count - mean_r**2
corr = cov / max(np.sqrt(max(var_l, 0) * max(var_r, 0)), 1e-20)

flux = np.array(flux_values[1:], dtype=np.float64)
if len(flux):
    med = float(np.median(flux))
    mad = float(np.median(np.abs(flux - med)))
    threshold = med + 3.0 * max(mad, 1e-12)
    transient_count = int(np.sum(flux > threshold))
else:
    med = mad = threshold = 0.0
    transient_count = 0

def percentiles(key):
    a = np.array([row[key] for row in rows], dtype=np.float64)
    return {
        "p10": round(float(np.percentile(a, 10)), 3),
        "p50": round(float(np.percentile(a, 50)), 3),
        "p90": round(float(np.percentile(a, 90)), 3)
    }

report = {
    "analysis": "MATA non-destructive Mix characterization",
    "source_file": AUDIO.name,
    "sample_rate_hz": sr,
    "channels": channels,
    "frames": frames_total,
    "duration_s": round(frames_total / sr, 6),
    "window_s": 1,
    "fft_size": nfft,
    "stereo_correlation_global": round(float(corr), 6),
    "window_statistics": {
        "rms_L_dbfs": percentiles("rms_L_dbfs"),
        "rms_R_dbfs": percentiles("rms_R_dbfs"),
        "peak_L_dbfs": percentiles("peak_L_dbfs"),
        "peak_R_dbfs": percentiles("peak_R_dbfs"),
        "centroid_L_hz": percentiles("centroid_L_hz"),
        "centroid_R_hz": percentiles("centroid_R_hz"),
        "spectral_flux": {
            "median": round(med, 7),
            "mad": round(mad, 7),
            "event_threshold": round(threshold, 7),
            "events_above_threshold": transient_count
        }
    },
    "windows": rows,
    "interpretation_limit": (
        "Measurements describe the Mix only. They do not establish separation quality, "
        "bleed, vocal identity, reverb preservation, or perceptual preference."
    )
}

with open(JSON_OUT, "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)

with open(CSV_OUT, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=[
        "start_s", "end_s", "rms_L_dbfs", "rms_R_dbfs",
        "peak_L_dbfs", "peak_R_dbfs", "crest_L_db", "crest_R_db",
        "centroid_L_hz", "centroid_R_hz", "flatness_L", "flatness_R",
        "spectral_flux"
    ])
    writer.writeheader()
    for row in rows:
        writer.writerow({k: row[k] for k in writer.fieldnames})

print("MATA FINALIZADO")
print(f"Duración: {frames_total/sr:.3f} s | SR: {sr} Hz | Estéreo")
print(f"Correlación L/R global: {corr:.6f}")
print(f"RMS L p10/p50/p90: {percentiles('rms_L_dbfs')}")
print(f"RMS R p10/p50/p90: {percentiles('rms_R_dbfs')}")
print(f"Eventos de flujo espectral sobre umbral: {transient_count}")
print(f"JSON: {JSON_OUT}")
print(f"CSV:  {CSV_OUT}")
