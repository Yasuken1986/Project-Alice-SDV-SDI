import json
from pathlib import Path
import numpy as np

BASE = Path("/storage/emulated/0/Download/SGM Music/Proyecto MVSEP/Proyecto renovado Nov/Elis - Die Stadt/CodeRabbit_Audios")
SRC = BASE / "MATA_caracterizacion_Elis.json"
DST = BASE / "MATA_RESUMEN_Elis.json"

d = json.loads(SRC.read_text())
w = d["windows"]

def pct(values):
    a = np.asarray(values, dtype=float)
    return {
        "p10": round(float(np.percentile(a, 10)), 4),
        "p25": round(float(np.percentile(a, 25)), 4),
        "p50": round(float(np.percentile(a, 50)), 4),
        "p75": round(float(np.percentile(a, 75)), 4),
        "p90": round(float(np.percentile(a, 90)), 4)
    }

def summarize_fields(rows, fields):
    return {f: pct([r[f] for r in rows]) for f in fields}

# Distribuciones globales
fields = [
    "rms_L_dbfs", "rms_R_dbfs",
    "peak_L_dbfs", "peak_R_dbfs",
    "crest_L_db", "crest_R_db",
    "centroid_L_hz", "centroid_R_hz",
    "flatness_L", "flatness_R",
    "spectral_flux"
]
global_stats = summarize_fields(w, fields)

# Bandas: distribución porcentual de energía por canal/formato
band_stats = {}
for channel in ["L", "R", "M", "S"]:
    keys = list(w[0][f"bands_{channel}_pct"].keys())
    band_stats[channel] = {
        k: pct([r[f"bands_{channel}_pct"][k] for r in w])
        for k in keys
    }

# Evolución temporal en bloques de 15 segundos
segments = []
step = 15
duration = float(d["duration_s"])

for start in np.arange(0, duration, step):
    end = min(float(start + step), duration)
    rows = [r for r in w if r["start_s"] >= start and r["start_s"] < end]
    if not rows:
        continue
    segments.append({
        "start_s": round(float(start), 2),
        "end_s": round(float(end), 2),
        "rms_L_median": round(float(np.median([r["rms_L_dbfs"] for r in rows])), 3),
        "rms_R_median": round(float(np.median([r["rms_R_dbfs"] for r in rows])), 3),
        "centroid_L_median": round(float(np.median([r["centroid_L_hz"] for r in rows])), 2),
        "centroid_R_median": round(float(np.median([r["centroid_R_hz"] for r in rows])), 2),
        "flux_median": round(float(np.median([r["spectral_flux"] for r in rows])), 5),
        "flux_max": round(float(max(r["spectral_flux"] for r in rows)), 5)
    })

# Eventos de mayor flujo espectral (cambio de forma espectral)
events = sorted(w, key=lambda r: r["spectral_flux"], reverse=True)[:20]
events = [{
    "time_s": r["start_s"],
    "spectral_flux": r["spectral_flux"],
    "rms_L_dbfs": r["rms_L_dbfs"],
    "rms_R_dbfs": r["rms_R_dbfs"]
} for r in events]

out = {
    "report": "MATA compact summary",
    "source": d["source_file"],
    "sample_rate_hz": d["sample_rate_hz"],
    "channels": d["channels"],
    "duration_s": d["duration_s"],
    "window_s": d["window_s"],
    "fft_size": d["fft_size"],
    "stereo_correlation_global": d["stereo_correlation_global"],
    "global_statistics": global_stats,
    "band_energy_percent": band_stats,
    "temporal_segments_15s": segments,
    "highest_spectral_flux_events": events,
    "interpretation_limit": d["interpretation_limit"]
}

DST.write_text(json.dumps(out, ensure_ascii=False, indent=2))
print("RESUMEN GENERADO")
print("Archivo:", DST)
print("Ventanas analizadas:", len(w))
print("Segmentos:", len(segments))
print("Eventos destacados:", len(events))
print("Tamaño:", round(DST.stat().st_size / 1024, 2), "KB")
