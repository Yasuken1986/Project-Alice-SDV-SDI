#!/usr/bin/env python3
# -*- coding: utf-8 -*-

r"""
SGM AUDITOR V37.1_TIER_DCP_SYNC_ROBUST
Analizador forense no destructivo con calidad sonora objetiva psicoacústica.
Versión sincronizada con Perfiles_Psicoacusticos_DeepSeek.json (v37.1).

Características y jerarquía de evaluación SGM:
- Jerarquía de 3 Tiers con techos dinámicos:
    * PRESTIGE (Techo: 100 pts): Rips de vinilo por ripeadores élite (Dymokust, Valeron, Bruk67),
      DSD/SACD nativo y transferencias directas de cinta analógica MFSL documentadas.
    * STANDARD (Techo: 90 pts): CDs físicos y digitales de máxima calidad (Japan First Press,
      Black Triangle, DCC Gold, CDs estándar con LOG/CUE completo).
    * DCP / LEVEL_3.5 (Techo: 80 pts): Digital Commercial Provenance (Beatport, Qobuz, Tidal,
      Apple Music) con ISRC y metadata coherente; base documental fija en 45 pts sin bonos físicos.
- Detección multilingüe de soporte vinilo (tolerancia a variantes ruso/inglés: 'vinil', 'винил', 'lp').
- Regla especial de vinilo élite: CUE + Ripeador Élite fija base documental en 85 pts (+15 bono = 100).
- Extracción y contextualización de eras sin penalización directa a la calidad de audio.
- Lectura robusta multi-encoding de logs (UTF-16 LE/BE, UTF-8-sig, Latin-1).
- Plegado universal de acentos (unicodedata NFKD) en todo el matching documental.
- Modo ANALYZER-ONLY / NON-DESTRUCTIVE / PRE-MVSEP estricto.

Cambios v37.1 respecto a v35/v36 (aditivos y correcciones):
- C1: eliminado bloque muerto en _detect_dcp (sin cambio observable).
- C2: _extract_mastering_year activa la rama MASTERING_YEAR de la era (antes inerte).
- C3: _evaluate_consistency reconoce TRANSICION_LOUDNESS (elimina falso INCONSISTENT).
- C4: _metrics_to_era lee umbrales desde el JSON (fuente única con _evaluate_consistency).
- C5: validación de dependencias opcionales al arranque con avisos accionables.
- C6: backoff simple ante HTTP 429/503 de MusicBrainz.
- C7: validación estricta de required_fields del sidecar.
- C8: nuevo save_context_json → <output_dir>/context/<stem>.context.json.
- C9: get_bars con escalado sqrt (mejor visualización de bandas pequeñas).
- C10: cache de sha256 por ruta+size+mtime durante la sesión.
"""

import os
import sys
import json
import hashlib
import time
import csv
import re
import io
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any, Union

# --- Carga obligatoria de módulos ---
try:
    import numpy as np
except ImportError:
    print("ERROR CRÍTICO: NumPy requerido. Instala con: pip install numpy")
    sys.exit(1)

try:
    import soundfile as sf
except ImportError:
    print("ERROR CRÍTICO: SoundFile requerido. Instala con: pip install soundfile")
    sys.exit(1)

try:
    from scipy import signal, stats
except ImportError:
    print("ERROR CRÍTICO: SciPy requerido. Instala con: pip install scipy")
    sys.exit(1)

# --- Módulos opcionales ---
try:
    import pyloudnorm as pyln
    HAS_PYLOUDNORM = True
except ImportError:
    HAS_PYLOUDNORM = False

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

try:
    import mutagen
    HAS_MUTAGEN = True
except ImportError:
    HAS_MUTAGEN = False

# --- Configuración global ---
MB_USER_AGENT = "SGM_Auditor/37.1 (investigacion_audio_forense@sgm.org)"
GENRE_CACHE_FILE = Path(__file__).parent / "sgm_genre_cache.json"
DEFAULT_PROFILE_FILE = Path(__file__).parent / "Perfiles_Psicoacusticos_DeepSeek.json"

VERSION_V32_ORIGINAL = "32.0"
VERSION_EVOLUTION = "37.1.EVO (SGM-SSS-TIER-DCP-ROBUST)"
VERSION_PSYCHO = "37.1_TIER_DCP_SYNC_ROBUST"
ANALYZER_ONLY = True


def _check_optional_dependencies() -> List[str]:
    """
    C5: valida dependencias opcionales al arranque y devuelve lista de avisos
    accionables. No aborta el programa: la degradación es declarada en el
    reporte igual que en v35/v36.
    """
    warnings = []
    if not HAS_PYLOUDNORM:
        warnings.append(
            "pyloudnorm no instalado: loudness_lufs se reportará como "
            "OPTIONAL_DEPENDENCY_MISSING y no entrará al perfil psicoacústico. "
            "Instala con: pip install pyloudnorm"
        )
    if not HAS_MUTAGEN:
        warnings.append(
            "mutagen no instalado: no se leerán tags embebidos (ARTIST, TITLE, "
            "GENRE, ISRC). La identidad y la detección de género caerán a "
            "documentación/ruta. Instala con: pip install mutagen"
        )
    if not HAS_REQUESTS:
        warnings.append(
            "requests no instalado: MusicBrainz no estará disponible como "
            "fallback de género. Instala con: pip install requests"
        )
    return warnings


def _fold_text(value) -> str:
    """Plegado de texto para matching documental: minúsculas sin diacríticos."""
    if value is None:
        return ""
    s = str(value).lower()
    normalized = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


# ============================================================
# CLASE PsychoacousticProfiles (SINCRONIZADA V37.1)
# ============================================================
class PsychoacousticProfiles:
    """Carga perfiles psicoacústicos, subgéneros, eras, tiers y reglas de evidencia."""

    def __init__(self, profile_file: Path = DEFAULT_PROFILE_FILE):
        self.profile_file = profile_file
        self.profiles_base = {}
        self.subgeneros = {}
        self.eras = {}
        self.reglas_deteccion_era = {}
        self.quality_scoring_rules = {}
        self.output_requirements = {}
        self.rippers_confiables = []
        self.ripadores_elite = []
        self.ripadores_secundarios = []
        self.ediciones_destacadas = []
        self.artist_genre_overrides = {}
        self.artist_genre_overrides_folded = {}
        self.documentary_sidecar = {}
        self.scoring_tiers = {}
        self.jerarquia_de_evidencia = {}
        self.context_output_contract = {}
        self.mastering_year_extraction = {}
        self.metric_thresholds_for_anomaly = {}
        self.lower_is_better_keys = {"noise_floor_db", "dc_offset_db"}
        self._cargar_perfiles()

    def _cargar_perfiles(self):
        """Carga perfiles desde archivo externo; si falla, recurre a embebidos."""
        try:
            with open(self.profile_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.profiles_base = data.get("perfiles_base", {})
            self.subgeneros = data.get("subgeneros", {})
            self.eras = data.get("eras", {})
            self.reglas_deteccion_era = data.get("reglas_deteccion_era", {})
            self.quality_scoring_rules = data.get("quality_scoring_rules", {})
            self.output_requirements = data.get("output_requirements", {})
            self.rippers_confiables = data.get("ripadores_confiables", [])
            self.ripadores_elite = data.get("ripadores_elite", [])
            self.ripadores_secundarios = data.get("ripadores_secundarios", [])
            self.ediciones_destacadas = data.get("ediciones_destacadas", [])
            self.artist_genre_overrides = data.get("artist_genre_overrides", {})
            self.artist_genre_overrides_folded = {
                _fold_text(k): v for k, v in self.artist_genre_overrides.items()
            }
            self.documentary_sidecar = data.get("documentary_sidecar", {})
            self.scoring_tiers = data.get("scoring_tiers", {})
            self.jerarquia_de_evidencia = data.get("jerarquia_de_evidencia", {})
            # C4: umbrales de anomalía compartidos entre _metrics_to_era y _evaluate_consistency
            self.metric_thresholds_for_anomaly = self.reglas_deteccion_era.get(
                "metric_thresholds_for_anomaly", {}) or {}
            # C2: bloque de extracción de mastering_year
            self.mastering_year_extraction = self.reglas_deteccion_era.get(
                "mastering_year_extraction", {}) or {}
            # C8: contrato del context.json (informativo; el generador vive en SGMAuditor)
            self.context_output_contract = data.get("context_output", {}) or {}

            if not self.profiles_base:
                raise ValueError("No se encontraron perfiles_base en el JSON")
            self._merge_embebidos()
            print(f"[i] Perfiles psicoacústicos cargados desde {self.profile_file}")
            if self.eras:
                print(f"[i] Se detectaron {len(self.eras)} eras de loudness (contextuales).")
            if self.ripadores_elite:
                print(f"[i] Ripeadores élite configurados: {len(self.ripadores_elite)}")
            if self.ripadores_secundarios:
                print(f"[i] Ripeadores secundarios configurados: {len(self.ripadores_secundarios)}")
            if self.scoring_tiers:
                print(f"[i] Tiers de scoring configurados: {list(self.scoring_tiers.keys())}")
            if self.metric_thresholds_for_anomaly:
                print(f"[i] Umbrales de anomalía de era cargados desde JSON (fuente única).")
            if self.mastering_year_extraction:
                enabled = self.mastering_year_extraction.get("enabled", False)
                print(f"[i] Extracción de mastering_year: {'ACTIVA' if enabled else 'INACTIVA'}.")
        except Exception as e:
            print(f"[!] Error al cargar perfiles externos ({e}); usando perfiles embebidos de respaldo")
            self._cargar_embebidos()

    def _merge_embebidos(self):
        """Garantiza la presencia de listas esenciales si el JSON viniera incompleto."""
        emb_rippers = ["bruk67", "Dymokust", "shurik_pronkin", "Valeron", "190162", "bezbazara", "StigLarsson", "Bazar", "Nikon200"]
        emb_secundarios = ["nptoz", "NoOneIsThere", "marmalin", "asdfvl", "Misantrop", "Oleg-Leshiy", "rmb_rmb", "gorser67", "Oleg39", "Beolab1700", "sv-dd"]
        emb_editions = [
            {"nombre": "MFSL", "catalogos": ["UDSACD", "UDCD", "MFSL", "Mobile Fidelity"]},
            {"nombre": "Japan First Press", "catalogos": ["35.8P-11", "25 3P-399", "32XD", "35DP", "CP35-3017"]},
            {"nombre": "Black Triangle", "catalogos": ["32DP", "35DP", "CP35-3017"]},
            {"nombre": "DCC Compact Classics", "catalogos": ["GZS-", "LPZ-", "DCC"]},
            {"nombre": "Audio Fidelity", "catalogos": ["AFZ"]},
            {"nombre": "Analogue Productions", "catalogos": ["CAPP", "CAPA", "CAPJ", "CPRJ"]},
            {"nombre": "JVC XRCD", "catalogos": ["XRCD"]},
            {"nombre": "SHM-SACD", "catalogos": ["SHM-SACD", "SHM-CD"]}
        ]
        if not self.ripadores_elite:
            self.ripadores_elite = emb_rippers
        if not self.ripadores_secundarios:
            self.ripadores_secundarios = emb_secundarios
        if not self.ediciones_destacadas:
            self.ediciones_destacadas = emb_editions
        if not self.rippers_confiables:
            self.rippers_confiables = emb_rippers
        if not self.metric_thresholds_for_anomaly:
            self.metric_thresholds_for_anomaly = {
                "high_dynamic_signature": {"dr14_min": 14.0, "lufs_max": -14.0, "crest_min": 16.0},
                "strong_loudness_signature": {"dr14_max": 8.0, "lufs_min": -10.0, "crest_max": 10.0},
                "transition_signature": {
                    "dr14_min": 9.0, "dr14_max": 16.0,
                    "lufs_min": -18.0, "lufs_max": -10.0,
                    "crest_min": 11.0, "crest_max": 19.0
                }
            }

    def _cargar_embebidos(self):
        """Estructura mínima embebida de respaldo."""
        self.profiles_base = {
            "GENERICO": {
                "metricas": {
                    "loudness_lufs": {"ideal": [-14.0, -8.0], "tolerancia": 3.0},
                    "dr14_avg": {"ideal": [8.0, 14.0], "tolerancia": 3.0},
                    "crest_factor_db": {"ideal": [10.0, 16.0], "tolerancia": 3.5},
                    "spectral_centroid": {"ideal": [2000, 4500], "tolerancia": 700},
                    "energy_2_5k": {"ideal": [15.0, 28.0], "tolerancia": 3.5},
                    "energy_60_150": {"ideal": [5.0, 12.0], "tolerancia": 3.5},
                    "energy_150_400": {"ideal": [8.0, 14.0], "tolerancia": 3.5},
                    "phase_correlation": {"ideal": [0.6, 1.0], "tolerancia": 0.15},
                    "mid_side_ratio_db": {"ideal": [5.0, 12.0], "tolerancia": 3.5},
                    "avg_micro_crest": {"ideal": [3.0, 3.6], "tolerancia": 0.4},
                    "noise_floor_db": {"ideal": [-45.0, -30.0], "tolerancia": 5.0}
                },
                "pesos_componentes": {
                    "integridad": 0.2, "dinamica": 0.2, "respuesta_espectral": 0.2,
                    "imagen_estereo": 0.15, "ruido": 0.15, "loudness": 0.1
                }
            }
        }
        self.subgeneros = {}
        self.eras = {}
        self.reglas_deteccion_era = {}
        self.quality_scoring_rules = {}
        self.output_requirements = {}
        self.ripadores_elite = ["bruk67", "Dymokust", "shurik_pronkin", "Valeron", "190162", "bezbazara", "StigLarsson", "Bazar", "Nikon200"]
        self.ripadores_secundarios = ["nptoz", "NoOneIsThere", "marmalin", "asdfvl", "Misantrop", "Oleg-Leshiy", "rmb_rmb", "gorser67", "Oleg39", "Beolab1700", "sv-dd"]
        self.ediciones_destacadas = [
            {"nombre": "MFSL", "catalogos": ["UDSACD", "UDCD", "MFSL", "Mobile Fidelity"]},
            {"nombre": "Japan First Press", "catalogos": ["35.8P-11", "25 3P-399", "32XD", "35DP", "CP35-3017"]},
            {"nombre": "Black Triangle", "catalogos": ["32DP", "35DP", "CP35-3017"]},
            {"nombre": "DCC Compact Classics", "catalogos": ["GZS-", "LPZ-", "DCC"]},
            {"nombre": "Audio Fidelity", "catalogos": ["AFZ"]},
            {"nombre": "Analogue Productions", "catalogos": ["CAPP", "CAPA", "CAPJ", "CPRJ"]},
            {"nombre": "JVC XRCD", "catalogos": ["XRCD"]},
            {"nombre": "SHM-SACD", "catalogos": ["SHM-SACD", "SHM-CD"]}
        ]
        self.artist_genre_overrides = {}
        self.artist_genre_overrides_folded = {}
        self.documentary_sidecar = {}
        self.scoring_tiers = {
            "standard": {"max_score": 90, "description": "Tope para fuentes digitales estándar."},
            "prestige": {"max_score": 100, "description": "Rango completo para fuentes de élite."}
        }
        self.jerarquia_de_evidencia = {
            "NONE": {"name": "SIN_EVIDENCIA", "base_score": 0},
            "LEVEL_1": {"name": "METADATA_EMBEBIDA", "base_score": 25},
            "LEVEL_2": {"name": "DOCUMENTACION_GENERICA", "base_score": 25},
            "LEVEL_3": {"name": "CUE_PRESENTE", "base_score": 50},
            "LEVEL_3.5": {
                "name": "DIGITAL_COMMERCIAL_PROVENANCE",
                "base_score": 45,
                "restrictions": {"max_documentary_score": 50, "max_final_score": 80}
            },
            "LEVEL_4": {"name": "LOG_CUE_COMPLETO", "base_score": 100}
        }
        self.context_output_contract = {}
        self.mastering_year_extraction = {}
        self.metric_thresholds_for_anomaly = {
            "high_dynamic_signature": {"dr14_min": 14.0, "lufs_max": -14.0, "crest_min": 16.0},
            "strong_loudness_signature": {"dr14_max": 8.0, "lufs_min": -10.0, "crest_max": 10.0},
            "transition_signature": {
                "dr14_min": 9.0, "dr14_max": 16.0,
                "lufs_min": -18.0, "lufs_max": -10.0,
                "crest_min": 11.0, "crest_max": 19.0
            }
        }

    # ------------------------------------------------------------------
    # Normalización y resolución de género
    # ------------------------------------------------------------------
    @staticmethod
    def _normalizar_genero(genre_str: str) -> Optional[str]:
        if not genre_str:
            return None
        s = _fold_text(genre_str).strip()
        if "sinfonico" in s or "symphonic" in s: return "METAL_SINFONICO"
        if "gotico" in s or "gothic" in s: return "METAL_GOTICO"
        if "dance" in s or "pop dance" in s: return "POP_DANCE"
        if "alternativo" in s or "alternative" in s: return "ROCK_ALTERNATIVO"
        if "trance" in s: return "TRANCE"
        if "crossover" in s and ("classi" in s or "electron" in s): return "CLASSICAL_CROSSOVER_ELECTRONIC"
        if "pop" in s: return "POP"
        if "rock" in s: return "ROCK"
        if "metal" in s: return "METAL"
        if "electron" in s or "edm" in s or "techno" in s or "house" in s: return "ELECTRONICA"
        if "classi" in s or "orchestr" in s or "cinemat" in s or "symphony" in s or "opera" in s: return "CLASICA_CINEMATICA"
        if "new wave" in s: return "ROCK"
        return None

    def detectar_genero(self, embedded_tags, doc_evidence, metricas, artist_name_override=None):
        if embedded_tags and isinstance(embedded_tags, dict):
            genre_tag = embedded_tags.get("GENRE") or embedded_tags.get("GROUPING")
            if genre_tag:
                genero_norm = self._normalizar_genero(genre_tag)
                if genero_norm:
                    return {"value": genero_norm, "source": "embedded_tags", "confidence": "HIGH"}

        if doc_evidence and isinstance(doc_evidence, dict):
            for claim in doc_evidence.get("claims", []):
                if claim.get("evidence_type") == "CUE_GENRE":
                    genero_norm = self._normalizar_genero(claim.get("claim", ""))
                    if genero_norm:
                        return {"value": genero_norm, "source": "documentary_evidence", "confidence": "MEDIUM"}

        artist_name = artist_name_override
        if not artist_name and embedded_tags and isinstance(embedded_tags, dict):
            artist_name = embedded_tags.get("ARTIST")
        if not artist_name and doc_evidence and isinstance(doc_evidence, dict):
            for claim in doc_evidence.get("claims", []):
                if claim.get("evidence_type") == "CUE_PERFORMER":
                    artist_name = claim.get("claim", "")
                    break
        if artist_name:
            key = _fold_text(artist_name)
            lookup = self.artist_genre_overrides_folded
            if key in lookup:
                return {"value": lookup[key], "source": "artist_override", "confidence": "HIGH"}

        inferido = self._inferir_genero_por_metricas(metricas)
        if inferido:
            return {"value": inferido, "source": "inference", "confidence": "LOW"}

        return {"value": "GENERICO", "source": "fallback", "confidence": "LOW"}

    def _inferir_genero_por_metricas(self, metricas):
        if not metricas:
            return None
        best_genre = None
        best_score = -1
        second_score = -1
        claves = ["loudness_lufs", "dr14_avg", "crest_factor_db", "spectral_centroid",
                  "energy_2_5k", "energy_60_150", "phase_correlation", "mid_side_ratio_db"]
        for genre, perfil in self.profiles_base.items():
            if genre == "GENERICO":
                continue
            score_total = 0
            cnt = 0
            metricas_perfil = perfil.get("metricas", {})
            for key in claves:
                if key in metricas and key in metricas_perfil:
                    val = metricas[key]
                    ideal = metricas_perfil[key]["ideal"]
                    tol = metricas_perfil[key]["tolerancia"]
                    low, high = ideal
                    if low <= val <= high:
                        sim = 100.0
                    else:
                        dist = low - val if val < low else val - high
                        sim = max(0.0, 100.0 - (dist / tol) * 100.0)
                    score_total += sim
                    cnt += 1
            if cnt > 0:
                avg_score = score_total / cnt
                if avg_score > best_score:
                    second_score = best_score
                    best_score = avg_score
                    best_genre = genre
                elif avg_score > second_score:
                    second_score = avg_score
        if best_score < 50 or (best_score - second_score < 5):
            return None
        return best_genre

    def resolver_perfil(self, genre_value):
        if genre_value in self.subgeneros:
            sub = self.subgeneros[genre_value]
            base_name = sub.get("base", "")
            base_profile = self.profiles_base.get(base_name)
            if base_profile:
                import copy
                merged = copy.deepcopy(base_profile)
                if "metricas" in sub:
                    merged["metricas"] = {**merged["metricas"], **sub["metricas"]}
                if "pesos_componentes" in sub:
                    merged["pesos_componentes"] = sub["pesos_componentes"]
                return merged, genre_value, "subgenero", sub
            else:
                return sub, genre_value, "subgenero", sub
        elif genre_value in self.profiles_base:
            return self.profiles_base[genre_value], genre_value, "base", None
        else:
            return self.profiles_base.get("GENERICO"), "GENERICO", "base", None

    def score_metric(self, key, value, ideal, tolerancia):
        if value is None:
            return None
        low, high = ideal
        if key in self.lower_is_better_keys:
            if value <= high:
                return 100.0
            penalty = (value - high) / tolerancia * 100.0
            return max(0.0, 100.0 - penalty)
        else:
            if low <= value <= high:
                return 100.0
            dist = low - value if value < low else value - high
            penalty = (dist / tolerancia) * 100.0
            return max(0.0, 100.0 - penalty)

    def detectar_compilacion(self, text_fields: Dict[str, str]) -> bool:
        if not self.reglas_deteccion_era:
            return False
        compilation_rules = self.reglas_deteccion_era.get("compilation_detection", {})
        if not compilation_rules.get("enabled", False):
            return False
        keywords = compilation_rules.get("keywords", [])
        search_fields = compilation_rules.get("search_fields", [])
        text_combined = _fold_text(" ".join(
            str(text_fields.get(field, "")) for field in search_fields if field in text_fields
        ))
        return any(_fold_text(kw) in text_combined for kw in keywords)

    def detectar_remaster(self, text_fields: Dict[str, str]) -> bool:
        if not self.reglas_deteccion_era:
            return False
        remaster_rules = self.reglas_deteccion_era.get("remaster_detection", {})
        if not remaster_rules.get("enabled", False):
            return False
        keywords = remaster_rules.get("keywords", [])
        text_combined = _fold_text(" ".join(str(v) for v in text_fields.values()))
        return any(_fold_text(kw) in text_combined for kw in keywords)

    # ------------------------------------------------------------------
    # C2: extracción de mastering_year (activa la rama MASTERING_YEAR)
    # ------------------------------------------------------------------
    def extract_mastering_year(self, sidecar_data: Optional[dict],
                               embedded_tags: Optional[dict],
                               doc_evidence: Optional[dict]) -> Tuple[Optional[int], Optional[str]]:
        """
        Extrae el año de masterización desde sidecar, tags embebidos o claims
        documentales con contexto de master. Devuelve (year, source) o (None, None).

        Orden (según el bloque mastering_year_extraction del JSON):
          1. sidecar.mastering_year (int o str de 4 dígitos)
          2. sidecar.mastering_date (año extraído por regex)
          3. embedded_tags.MASTERING_YEAR
          4. embedded_tags.MASTERINGDATE
          5. claims con 'master'/'mastering'/'remaster' cerca de un año 19xx/20xx
        """
        if not self.mastering_year_extraction.get("enabled", False):
            return None, None

        def _to_year(val) -> Optional[int]:
            if val is None:
                return None
            m = re.search(r'\b(?:19|20)\d{2}\b', str(val))
            if not m:
                return None
            try:
                return int(m.group(0))
            except (ValueError, TypeError):
                return None

        if isinstance(sidecar_data, dict):
            y = _to_year(sidecar_data.get("mastering_year"))
            if y is not None:
                return y, "SIDECAR:mastering_year"
            y = _to_year(sidecar_data.get("mastering_date"))
            if y is not None:
                return y, "SIDECAR:mastering_date"

        if isinstance(embedded_tags, dict):
            y = _to_year(embedded_tags.get("MASTERING_YEAR"))
            if y is not None:
                return y, "EMBEDDED_TAGS:MASTERING_YEAR"
            y = _to_year(embedded_tags.get("MASTERINGDATE"))
            if y is not None:
                return y, "EMBEDDED_TAGS:MASTERINGDATE"

        if isinstance(doc_evidence, dict):
            for claim in doc_evidence.get("claims", []):
                text = str(claim.get("claim", ""))
                text_folded = _fold_text(text)
                if any(k in text_folded for k in ("master", "mastering", "remaster")):
                    y = _to_year(text)
                    if y is not None:
                        return y, "DOC_CLAIMS:mastering_context"
        return None, None

    def detectar_era_contextual(self, release_year: Optional[int],
                                original_track_year: Optional[int],
                                mastering_year: Optional[int],
                                is_compilation: bool,
                                is_remaster: bool,
                                metricas: Dict) -> Dict:
        era_result = {
            "era": "UNKNOWN",
            "source": "UNKNOWN",
            "confidence": "LOW",
            "year_original_track": original_track_year,
            "year_release": release_year,
            "year_remaster": mastering_year if is_remaster else None,
            "compilation_detected": is_compilation,
            "remaster_detected": is_remaster,
            "metric_consistency": "UNKNOWN",
            "reasoning": ""
        }

        if mastering_year is not None:
            era_result.update({
                "era": self._year_to_era(mastering_year),
                "source": "MASTERING_YEAR",
                "confidence": "HIGH",
                "reasoning": f"Usando año de masterización documentado: {mastering_year}"
            })
            return self._evaluate_consistency(era_result, metricas)

        if original_track_year is not None:
            era_result.update({
                "era": self._year_to_era(original_track_year),
                "source": "ORIGINAL_TRACK_YEAR",
                "confidence": "HIGH",
                "reasoning": f"Usando año original de la pista: {original_track_year}"
            })
            return self._evaluate_consistency(era_result, metricas)

        if release_year is not None and not is_compilation and not is_remaster:
            era_result.update({
                "era": self._year_to_era(release_year),
                "source": "RELEASE_YEAR",
                "confidence": "MEDIUM",
                "reasoning": f"Usando año de lanzamiento: {release_year}"
            })
            return self._evaluate_consistency(era_result, metricas)

        if metricas:
            sonic_era = self._metrics_to_era(metricas)
            if sonic_era != "UNKNOWN":
                era_result.update({
                    "era": sonic_era,
                    "source": "AUDIO_METRICS",
                    "confidence": "LOW",
                    "reasoning": "Compilación/remaster sin año original; usando métricas como estimación."
                })
            else:
                era_result["reasoning"] = "Sin año original y métricas ambiguas; era no determinada."
        else:
            era_result["reasoning"] = "Sin datos suficientes para determinar la era."
        return era_result

    def _year_to_era(self, year: int) -> str:
        if not self.eras:
            if year < 1990: return "PRE_LOUDNESS"
            elif year <= 1994: return "TRANSICION_LOUDNESS"
            elif year <= 2005: return "LOUDNESS_WAR"
            else: return "POST_LOUDNESS"
        for era_name, era_data in self.eras.items():
            periodo = era_data.get("periodo_referencia", {})
            desde = periodo.get("desde")
            hasta = periodo.get("hasta")
            if desde is not None and hasta is not None:
                if desde <= year <= hasta: return era_name
            elif hasta is not None and year <= hasta:
                return era_name
            elif desde is not None and year >= desde:
                return era_name
        return "UNKNOWN"

    def _metrics_to_era(self, metricas: Dict) -> str:
        """
        C4: estimación sónica usando los umbrales del JSON
        (metric_thresholds_for_anomaly), consistente con _evaluate_consistency.
        Fallback a valores hardcoded si el JSON no los provee.
        """
        dr = metricas.get("dr14_avg")
        lufs = metricas.get("loudness_lufs")
        crest = metricas.get("crest_factor_db")
        if dr is None or lufs is None or crest is None:
            return "UNKNOWN"

        th = self.metric_thresholds_for_anomaly or {}
        high = th.get("high_dynamic_signature", {})
        loud = th.get("strong_loudness_signature", {})

        dr_hi_min = high.get("dr14_min", 14.0)
        lufs_hi_max = high.get("lufs_max", -14.0)
        crest_hi_min = high.get("crest_min", 16.0)

        dr_lw_max = loud.get("dr14_max", 8.0)
        lufs_lw_min = loud.get("lufs_min", -10.0)
        crest_lw_max = loud.get("crest_max", 10.0)

        if dr > dr_hi_min and lufs < lufs_hi_max and crest > crest_hi_min:
            return "PRE_LOUDNESS"
        elif dr < dr_lw_max and lufs > lufs_lw_min and crest < crest_lw_max:
            return "LOUDNESS_WAR"
        else:
            return "POST_LOUDNESS"

    def _evaluate_consistency(self, era_result: Dict, metricas: Dict) -> Dict:
        """
        Evalúa si las métricas son coherentes con la era declarada.
        C3: reconoce TRANSICION_LOUDNESS y la marca CONSISTENT cuando la
        firma de transición aplica; antes se marcaba INCONSISTENT por defecto.
        """
        if not metricas or era_result["era"] == "UNKNOWN":
            era_result["metric_consistency"] = "UNKNOWN"
            return era_result

        th = self.metric_thresholds_for_anomaly or {}
        high_dyn = th.get("high_dynamic_signature", {})
        strong_loud = th.get("strong_loudness_signature", {})
        transition = th.get("transition_signature", {})

        dr = metricas.get("dr14_avg")
        lufs = metricas.get("loudness_lufs")
        crest = metricas.get("crest_factor_db")
        if dr is None or lufs is None or crest is None:
            era_result["metric_consistency"] = "AMBIGUOUS"
            return era_result

        is_high_dyn = (
            dr >= high_dyn.get("dr14_min", 14)
            and lufs <= high_dyn.get("lufs_max", -14)
            and crest >= high_dyn.get("crest_min", 16)
        )
        is_strong_loud = (
            dr <= strong_loud.get("dr14_max", 8)
            and lufs >= strong_loud.get("lufs_min", -10)
            and crest <= strong_loud.get("crest_max", 10)
        )
        is_transition = (
            transition.get("dr14_min", 9.0) <= dr <= transition.get("dr14_max", 16.0)
            and transition.get("lufs_min", -18.0) <= lufs <= transition.get("lufs_max", -10.0)
            and transition.get("crest_min", 11.0) <= crest <= transition.get("crest_max", 19.0)
        )

        era = era_result["era"]
        consistent = False
        if era == "PRE_LOUDNESS" and is_high_dyn:
            consistent = True
        elif era == "LOUDNESS_WAR" and is_strong_loud:
            consistent = True
        elif era == "TRANSICION_LOUDNESS" and is_transition:
            consistent = True
        elif era == "POST_LOUDNESS" and not (is_high_dyn or is_strong_loud):
            consistent = True

        if consistent:
            era_result["metric_consistency"] = "CONSISTENT"
        else:
            era_result["metric_consistency"] = "INCONSISTENT"
            era_result["reasoning"] += (
                f" (Inconsistencia: era {era} vs métricas DR={dr:.1f}, "
                f"LUFS={lufs:.1f}, Crest={crest:.1f})"
            )
        return era_result

    def compute_quality_estimate(self, metricas, technical_integrity_score, genre_info,
                                 integrity_info, hum_status_50, hum_status_60, true_peak_max,
                                 era_info=None):
        profile_data, profile_name, profile_type, _ = self.resolver_perfil(genre_info["value"])
        metricas_perfil = profile_data.get("metricas", {})

        sub_scores = {}
        for key, spec in metricas_perfil.items():
            if key in metricas and metricas[key] is not None:
                sub_scores[key] = self.score_metric(key, metricas[key], spec["ideal"], spec["tolerancia"])
            else:
                sub_scores[key] = None

        valores = [v for v in sub_scores.values() if v is not None]
        profile_score = float(np.mean(valores)) if valores else 0.0
        quality_score = 0.5 * technical_integrity_score + 0.5 * profile_score

        penalties = []
        fuera_rango = sorted(k for k, v in sub_scores.items() if v is not None and v < 50)
        if fuera_rango:
            penalties.append("Métrica(s) fuera de rango ideal: " + ", ".join(fuera_rango))
        if true_peak_max is not None and true_peak_max > 0.1:
            penalties.append(f"True Peak excesivo: {true_peak_max:.3f} dBTP")
        if hum_status_50.startswith("🔴") or hum_status_60.startswith("🔴"):
            penalties.append("Hum detectado en 50/60 Hz")

        for _ in penalties:
            quality_score -= 5
        quality_score = max(0.0, min(100.0, quality_score))

        components = {
            "signal_integrity": technical_integrity_score,
            "dynamics_and_master": round(self._component_score(sub_scores, ["dr14_avg", "crest_factor_db", "loudness_lufs", "avg_micro_crest"]), 1),
            "noise_and_artifacts": round(self._component_score(sub_scores, ["noise_floor_db"]), 1),
            "spectral_response": round(self._component_score(sub_scores, ["spectral_centroid", "energy_2_5k", "energy_60_150", "energy_150_400"]), 1),
            "stereo_image": round(self._component_score(sub_scores, ["phase_correlation", "mid_side_ratio_db"]), 1),
            "temporal_stability": None
        }

        conf = 80
        if genre_info["source"] in ["musicbrainz", "artist_override"]: conf += 15
        elif genre_info["source"] == "embedded_tags": conf += 10
        elif genre_info["source"] == "documentary_evidence": conf += 5
        elif genre_info["source"] == "inference": conf -= 15
        if profile_type == "subgenero": conf += 5
        if len(valores) < 7: conf -= 10
        conf = max(0, min(100, conf))

        if quality_score >= 90: classification = "EXCELLENT"
        elif quality_score >= 80: classification = "VERY_GOOD"
        elif quality_score >= 70: classification = "GOOD"
        elif quality_score >= 60: classification = "FAIR"
        else: classification = "REVIEW"

        notes = f"Perfil {profile_name}. "
        notes += "Las métricas se ajustan bien al perfil." if profile_score >= 80 else "Algunas métricas se desvían del perfil ideal."
        if era_info and era_info.get("era") != "UNKNOWN":
            notes += f" Contexto histórico: {era_info['era']} (no afecta puntuación)."

        return {
            "score": round(quality_score, 1),
            "confidence_score": conf,
            "classification": classification,
            "method": "GENRE_AWARE_OBJECTIVE_ESTIMATE",
            "genre_detected": genre_info,
            "profile_used": profile_name,
            "profile_source": profile_type,
            "components": components,
            "critical_penalties": penalties,
            "warnings": [],
            "notes": notes,
            "era_context": era_info if era_info else None
        }

    def _component_score(self, sub_scores, keys):
        vals = [sub_scores[k] for k in keys if k in sub_scores and sub_scores[k] is not None]
        return float(np.mean(vals)) if vals else 0.0
 # ============================================================
# CLASE MusicBrainzGenreResolver
# ============================================================
class MusicBrainzGenreResolver:
    """
    Consulta MusicBrainz para obtener el género de una grabación.
    Usa caché local por SHA-256 para evitar peticiones repetidas.
    C6: backoff simple ante HTTP 429/503 (time.sleep(2) y un reintento).
    """
    def __init__(self, cache_file: Path = GENRE_CACHE_FILE):
        self.cache_file = cache_file
        self.cache = {}
        self.load_cache()

    def load_cache(self):
        if self.cache_file.exists():
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    self.cache = json.load(f)
            except Exception:
                self.cache = {}

    def save_cache(self):
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    @staticmethod
    def _safe_get(url: str, params: dict, headers: dict, timeout: int = 10):
        """
        C6: request con un único reintento ante 429/503 y espera cortés de 1 s
        entre intentos (política MusicBrainz 1 req/s).
        Devuelve el objeto response o None.
        """
        if not HAS_REQUESTS:
            return None
        for attempt in (1, 2):
            try:
                resp = requests.get(url, params=params, headers=headers, timeout=timeout)
                if resp.status_code in (429, 503) and attempt == 1:
                    time.sleep(2)
                    continue
                return resp
            except Exception:
                return None
        return None

    def resolve(self, metadata):
        sha = metadata.get('sha256')
        if not sha:
            return None
        if sha in self.cache:
            entry = self.cache[sha]
            if entry and entry.get('value'):
                return {
                    "value": entry['value'],
                    "source": entry.get('source', 'cache'),
                    "confidence": entry.get('confidence', 'HIGH')
                }
            else:
                return None
        if not HAS_REQUESTS:
            return None
        genre_value, genre_source = self.query_musicbrainz(metadata)
        if genre_value:
            result = {
                "value": genre_value,
                "source": genre_source,
                "confidence": "HIGH" if genre_source != "artist" else "MEDIUM"
            }
            self.cache[sha] = result
            self.save_cache()
            return result
        return None

    def query_musicbrainz(self, metadata):
        isrc = metadata.get('isrc')
        artist = metadata.get('artist')
        title = metadata.get('title')
        album = metadata.get('album')
        if not artist or not title:
            return None, None
        if isrc:
            query = f"isrc:{isrc}"
        else:
            artist_q = artist.replace('"', '')
            title_q = title.replace('"', '')
            query = f'artist:"{artist_q}" AND recording:"{title_q}"'
            if album:
                album_q = album.replace('"', '')
                query += f' AND release:"{album_q}"'
        url = "https://musicbrainz.org/ws/2/recording"
        params = {"query": query, "fmt": "json", "limit": 1}
        headers = {"User-Agent": MB_USER_AGENT}
        resp = self._safe_get(url, params, headers)
        if resp is None or resp.status_code != 200:
            return None, None
        try:
            data = resp.json()
        except Exception:
            return None, None
        recordings = data.get("recordings", [])
        if not recordings:
            return None, None
        rec = recordings[0]
        genre = self._first_valid_genre(rec)
        if genre:
            return genre, "recording"
        release_group_id = self._extract_release_group_id(rec)
        if release_group_id:
            genre = self._query_release_group_genre(release_group_id)
            if genre:
                return genre, "release_group"
        artist_mbid = self._extract_artist_id(rec)
        if not artist_mbid:
            artist_mbid = self._search_artist_mbid(artist)
        if artist_mbid:
            genre = self._query_artist_genre(artist_mbid)
            if genre:
                return genre, "artist"
        return None, None

    def _first_valid_genre(self, rec):
        genres = []
        if "genres" in rec:
            genres.extend([g.get("name", "") for g in rec["genres"]])
        if "tags" in rec:
            genres.extend([t.get("name", "") for t in rec["tags"]])
        releases = rec.get("releases", [])
        for rel in releases[:1]:
            if "genres" in rel:
                genres.extend([g.get("name", "") for g in rel["genres"]])
            if "tags" in rel:
                genres.extend([t.get("name", "") for t in rel["tags"]])
        for g in genres:
            norm = PsychoacousticProfiles._normalizar_genero(g)
            if norm:
                return norm
        return None

    def _extract_release_group_id(self, rec):
        releases = rec.get("releases", [])
        if not releases:
            return None
        rel = releases[0]
        rg = rel.get("release-group")
        if isinstance(rg, dict):
            return rg.get("id")
        return None

    def _extract_artist_id(self, rec):
        artists = rec.get("artist-credit", [])
        if not artists:
            return None
        first = artists[0]
        if isinstance(first, dict) and "artist" in first:
            artist = first["artist"]
            if isinstance(artist, dict):
                return artist.get("id")
        return None

    def _search_artist_mbid(self, artist_name):
        url = "https://musicbrainz.org/ws/2/artist"
        params = {"query": f'artist:"{artist_name}"', "fmt": "json", "limit": 1}
        headers = {"User-Agent": MB_USER_AGENT}
        time.sleep(1)  # cortesía: 1 req/s
        resp = self._safe_get(url, params, headers)
        if resp is None or resp.status_code != 200:
            return None
        try:
            data = resp.json()
        except Exception:
            return None
        artists = data.get("artists", [])
        if artists:
            return artists[0].get("id")
        return None

    def _query_artist_genre(self, artist_mbid):
        url = f"https://musicbrainz.org/ws/2/artist/{artist_mbid}"
        params = {"fmt": "json", "inc": "genres+tags"}
        headers = {"User-Agent": MB_USER_AGENT}
        time.sleep(1)
        resp = self._safe_get(url, params, headers)
        if resp is None or resp.status_code != 200:
            return None
        try:
            artist = resp.json()
        except Exception:
            return None
        return self._first_valid_genre(artist)

    def _query_release_group_genre(self, rg_mbid):
        url = f"https://musicbrainz.org/ws/2/release-group/{rg_mbid}"
        params = {"fmt": "json", "inc": "genres+tags"}
        headers = {"User-Agent": MB_USER_AGENT}
        time.sleep(1)
        resp = self._safe_get(url, params, headers)
        if resp is None or resp.status_code != 200:
            return None
        try:
            rg = resp.json()
        except Exception:
            return None
        return self._first_valid_genre(rg)


# ============================================================
# CLASE DocumentEvidenceAnalyzer (ANÁLISIS DOCUMENTAL ROBUSTO)
# ============================================================
class DocumentEvidenceAnalyzer:
    """Lee y extrae información de logs, CUE, NFO, TXT sin modificar archivos."""

    def __init__(self, audio_path):
        self.audio_path = Path(audio_path)
        self.parent = self.audio_path.parent
        self.candidates = {
            "log": [], "cue": [], "txt": [], "nfo": [], "md": [], "other": []
        }
        self.evidence = {
            "status": "NO_DOCUMENTATION_FOUND",
            "files_found": [],
            "files_parsed": [],
            "files_unparsed": [],
            "evidence_level": "NONE",
            "claims": [],
            "log_complete": False,
            "cue_complete": False,
            "scoring_note": ""
        }
        self._scan()

    def _scan(self):
        search_dirs = [self.parent]
        for directory in search_dirs:
            for ext, key in [("*.log", "log"), ("*.logX", "log"), ("*.cue", "cue"),
                             ("*.txt", "txt"), ("*.nfo", "nfo"), ("*.md", "md")]:
                for f in directory.glob(ext):
                    self.candidates[key].append(f)
                    self.evidence["files_found"].append(str(f))

    def parse_all(self):
        for log_file in self.candidates["log"]:
            self._parse_log(log_file)
        for cue_file in self.candidates["cue"]:
            self._parse_cue(cue_file)
        for txt_file in self.candidates["txt"] + self.candidates["nfo"] + self.candidates["md"]:
            self._parse_text(txt_file)
        self._dedupe_claims()
        self._update_status()

    def _dedupe_claims(self):
        """Elimina claims duplicadas exactas conservando corroboraciones entre archivos."""
        vistas = set()
        dedup = []
        for c in self.evidence["claims"]:
            key = (c.get("claim"), c.get("evidence_type"), c.get("source_file"))
            if key not in vistas:
                vistas.add(key)
                dedup.append(c)
        self.evidence["claims"] = dedup

    @staticmethod
    def _read_text_robust(log_path):
        """Lectura multi-encoding de logs (UTF-16 LE/BE, UTF-8-sig, Latin-1)."""
        raw = log_path.read_bytes()
        if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
            return raw.decode("utf-16", errors="replace")
        n_nul = raw.count(b"\x00")
        if n_nul > len(raw) * 0.10:
            def _ascii_score(text):
                if not text:
                    return 0.0
                ok = sum(1 for ch in text if 32 <= ord(ch) < 127 or ch in "\r\n\t")
                return ok / len(text)
            best, best_score = None, -1.0
            for enc in ("utf-16-le", "utf-16-be"):
                text = raw.decode(enc, errors="replace")
                score = _ascii_score(text)
                if score > best_score:
                    best, best_score = text, score
            return best
        for enc in ("utf-8-sig", "latin-1"):
            try:
                return raw.decode(enc)
            except UnicodeDecodeError:
                continue
        return raw.decode("utf-8", errors="replace")

    def _parse_log(self, log_path):
        try:
            content = self._read_text_robust(log_path)
            if log_path.suffix.lower() in ['.log', '.logx']:
                if any(tag in content for tag in ["Exact Audio Copy", "EAC"]):
                    self._extract_eac(content, log_path)
                elif any(tag in content for tag in ["X Lossless Decoder", "XLD"]):
                    self._extract_xld(content, log_path)
                else:
                    self._extract_generic_log(content, log_path)
                self.evidence["files_parsed"].append(str(log_path))
                self.evidence["log_complete"] = self._is_log_complete(content)
            else:
                self.evidence["files_unparsed"].append(str(log_path))
        except Exception:
            self.evidence["files_unparsed"].append(str(log_path))

    def _is_log_complete(self, content):
        required_terms = ["accuraterip", "read offset", "crc", "secure mode", "copy ok", "sin errores"]
        found = 0
        content_low = content.lower()
        for term in required_terms:
            if term in content_low:
                found += 1
        return found >= 3

    def _extract_eac(self, content, source):
        claims = []
        patterns = {
            "EAC version": r"Exact Audio Copy V([\d.]+)",
            "extraction date": r"used drive\s+:.+?(\d{1,2}\.\d{1,2}\.\d{4})",
            "read offset": r"Read offset correction\s+:\s+(-?\d+)",
            "AccurateRip": r"AccurateRip\s+:\s+(.+)",
            "CRC": r"CRC\s+:\s+([A-F0-9]+)",
        }
        for claim, pat in patterns.items():
            m = re.search(pat, content, re.I)
            if m:
                claims.append({"claim": m.group(1).strip(), "source_file": source.name,
                               "evidence_type": "EAC_LOG", "confidence": "HIGH"})
        self.evidence["claims"].extend(claims)

    def _extract_xld(self, content, source):
        claims = []
        patterns = {
            "XLD version": r"XLD ([\d.]+)",
            "extraction date": r"Date:\s*(.+)",
            "read offset": r"Read offset\s*:\s*([+-]?\d+)",
            "AccurateRip": r"AccurateRip\s*:\s*(.+)",
            "CRC": r"CRC32\s*:\s*([A-F0-9]+)",
        }
        for claim, pat in patterns.items():
            m = re.search(pat, content, re.I)
            if m:
                claims.append({"claim": m.group(1).strip(), "source_file": source.name,
                               "evidence_type": "XLD_LOG", "confidence": "HIGH"})
        self.evidence["claims"].extend(claims)

    def _extract_generic_log(self, content, source):
        claims = []
        m = re.search(r'offset\s*[:=]?\s*([+-]?\d+)', content, re.I)
        if m:
            claims.append({"claim": m.group(1), "source_file": source.name,
                           "evidence_type": "READ_OFFSET", "confidence": "MEDIUM"})
        m = re.search(r'CRC\s*[:=]?\s*([A-F0-9]+)', content, re.I)
        if m:
            claims.append({"claim": m.group(1), "source_file": source.name,
                           "evidence_type": "CRC", "confidence": "MEDIUM"})
        m = re.search(r'AccurateRip\s*[:=]?\s*(.+)', content, re.I)
        if m:
            claims.append({"claim": m.group(1).strip(), "source_file": source.name,
                           "evidence_type": "ACCURATERIP", "confidence": "MEDIUM"})
        if not claims:
            claims.append({"claim": "Log de ripeo (sin detalles extraídos)", "source_file": source.name,
                           "evidence_type": "GENERIC_LOG", "confidence": "LOW"})
        self.evidence["claims"].extend(claims)

    def _parse_cue(self, cue_path):
        try:
            content = cue_path.read_text(errors='ignore')
            claims = []
            has_title = False
            has_performer = False
            has_index = False
            for line in content.splitlines():
                line = line.strip()
                if line.startswith("TITLE"):
                    val = line.split('"')[1] if '"' in line else line[6:].strip()
                    claims.append({"claim": val, "source_file": cue_path.name,
                                   "evidence_type": "CUE_TITLE", "confidence": "MEDIUM"})
                    has_title = True
                    catalog_match = re.search(r'\(([^)]*[A-Za-z]+\s?\d[^)]*)\)', line)
                    if catalog_match:
                        catalog_str = catalog_match.group(1).strip()
                        claims.append({"claim": catalog_str, "source_file": cue_path.name,
                                       "evidence_type": "CATALOG_NUMBER", "confidence": "HIGH"})
                elif line.startswith("PERFORMER"):
                    val = line.split('"')[1] if '"' in line else line[9:].strip()
                    claims.append({"claim": val, "source_file": cue_path.name,
                                   "evidence_type": "CUE_PERFORMER", "confidence": "MEDIUM"})
                    has_performer = True
                elif line.startswith("REM GENRE"):
                    claims.append({"claim": line[10:].strip(), "source_file": cue_path.name,
                                   "evidence_type": "CUE_GENRE", "confidence": "LOW"})
                elif line.startswith("REM COMMENT") or line.startswith("REM "):
                    comment = line[4:].strip().strip('"')
                    cat_match = re.search(r'(Jive\s?\S*\d\S*|MCA\s?\S*\d\S*|UDSACD\s?\S*\d\S*|MFSL[-\s]?\S*\d\S*|Polydor\s?\S*\d\S*|25[•·\s]3P-\d+)', comment, re.I)
                    if cat_match:
                        claims.append({"claim": cat_match.group(1).strip().strip(','), "source_file": cue_path.name,
                                       "evidence_type": "CATALOG_NUMBER", "confidence": "HIGH"})
                    claims.append({"claim": comment, "source_file": cue_path.name,
                                   "evidence_type": "RELEASE_INFO", "confidence": "MEDIUM"})
                elif line.startswith("INDEX 01"):
                    has_index = True
            self.evidence["cue_complete"] = has_title and has_performer and has_index
            self.evidence["claims"].extend(claims)
            self.evidence["files_parsed"].append(str(cue_path))
        except Exception:
            self.evidence["files_unparsed"].append(str(cue_path))

    def _parse_text(self, txt_path):
        try:
            content = txt_path.read_text(errors='ignore')
            patterns = [
                (r'(UDSACD\s?\d[\d\-]*)', "CATALOG_NUMBER"),
                (r'(MFSL[-\s]?\d[\d\-]*)', "CATALOG_NUMBER"),
                (r'(SACD[-\s]?\d[\d\-]*)', "CATALOG_NUMBER"),
                (r'(25[•·\s]3P-\d+)', "CATALOG_NUMBER"),
                (r'(35[•·\s]8P-\d+)', "CATALOG_NUMBER"),
                (r'Mobile Fidelity Sound Lab', "RELEASE_LABEL"),
                (r'Ultradisc', "RELEASE_INFO"),
                (r'Technics\s+SL-\d+', "TURNTABLE_INFO"),
                (r'Denon\s+DL-\S+', "CARTRIDGE_INFO")
            ]
            for pat, etype in patterns:
                for m in re.finditer(pat, content, re.I):
                    self.evidence["claims"].append({
                        "claim": m.group(0).strip(),
                        "source_file": txt_path.name,
                        "evidence_type": etype,
                        "confidence": "MEDIUM"
                    })
            self.evidence["files_parsed"].append(str(txt_path))
        except Exception:
            self.evidence["files_unparsed"].append(str(txt_path))

    def _update_status(self):
        if self.evidence["files_parsed"]:
            self.evidence["status"] = "DOCUMENTED"
            has_log = any("EAC_LOG" in c.get("evidence_type","") or "XLD_LOG" in c.get("evidence_type","")
                          or "GENERIC_LOG" in c.get("evidence_type","") for c in self.evidence["claims"])
            has_cue = any("CUE_" in c.get("evidence_type","") for c in self.evidence["claims"])
            if has_log and has_cue:
                if self.evidence.get("log_complete") and self.evidence.get("cue_complete"):
                    self.evidence["evidence_level"] = "LEVEL_4"
                    self.evidence["scoring_note"] = "Documentación completa: log y CUE verificados con AccurateRip/offset/CRC e índice."
                else:
                    self.evidence["evidence_level"] = "LEVEL_3"
                    self.evidence["scoring_note"] = "Documentación parcial: log o CUE incompleto o sin verificación total."
            elif has_cue:
                self.evidence["evidence_level"] = "LEVEL_3"
                self.evidence["scoring_note"] = "CUE presente, sin log óptico de ripeo."
            elif has_log:
                self.evidence["evidence_level"] = "LEVEL_2"
                self.evidence["scoring_note"] = "Log presente pero sin CUE. Evidencia limitada."
            else:
                self.evidence["evidence_level"] = "LEVEL_2"
                self.evidence["scoring_note"] = "Documentación genérica encontrada (sin log/CUE específicos)."
        else:
            self.evidence["status"] = "NO_DOCUMENTATION_FOUND"
            self.evidence["evidence_level"] = "NONE"
            self.evidence["scoring_note"] = "Sin documentación externa. Solo metadatos embebidos disponibles."
# ============================================================
# CLASE PRINCIPAL SGMAuditor (V37.1 SGM-SSS TIER & DCP ROBUST)
# ============================================================
class SGMAuditor:
    """
    Auditor principal no destructivo. Integra análisis DSP físico,
    scoring psicoacústico, jerarquía de 3 Tiers y trazabilidad de eras.
    """

    def __init__(self, target_path, target_tp=-1.0, block_size=None, profile_file=None):
        self.target_path = Path(target_path)
        self.target_tp = target_tp
        self.block_size = block_size if block_size else 1024 * 512
        self.timestamp = datetime.now().strftime('%Y%m%d_%H%M')
        if self.target_path.is_file():
            self.output_dir = self.target_path.parent / f"AUDITORIA_SGM_{self.timestamp}"
        else:
            self.output_dir = self.target_path / f"AUDITORIA_SGM_{self.timestamp}"

        self.manifest = {
            "v32_functions_original": 7,
            "v32_functions_preserved": 7,
            "v32_functions_removed": 0,
            "v32_capabilities_removed": 0,
            "non_destructive_status": {
                "mode": "ANALYZER_ONLY",
                "original_modified": False, "audio_exported": False,
                "gain_applied": False, "mvsep_upload": False,
                "manual_tool": "Wave Editor Pro"
            }
        }
        self.ANALYZER_ONLY = True

        # C10: caché de sha256 por (path, size, mtime) durante la sesión del auditor.
        # Evita recalcular el hash si el mismo archivo se reanaliza (compare/report).
        self._sha256_cache: Dict[Tuple[str, int, float], str] = {}

        if profile_file is None:
            profile_file = Path(__file__).parent / "Perfiles_Psicoacusticos_DeepSeek.json"
        self.psycho = PsychoacousticProfiles(profile_file)
        self.genre_resolver = MusicBrainzGenreResolver(GENRE_CACHE_FILE)

    # ------------------------------------------------------------------
    # Utilidades
    # ------------------------------------------------------------------
    def get_bars(self, percentage, length=20):
        """
        C9: barra con escalado sqrt para mejor visualización de bandas de
        energía con porcentajes pequeños (típicos 5-30 %). Sólo afecta
        presentación TXT; no altera valores numéricos.
        """
        try:
            p = float(percentage)
        except (TypeError, ValueError):
            p = 0.0
        p = max(0.0, min(100.0, p))
        scaled = (p / 100.0) ** 0.5  # sqrt: comprime el rango bajo hacia arriba
        filled = int(scaled * length)
        filled = max(0, min(length, filled))
        return "█" * filled + "░" * (length - filled)

    def get_file_hash(self, file_path):
        """
        C10: sha256 con caché por (path, size, mtime). Si el archivo no ha
        cambiado durante la sesión, se devuelve el hash cacheado. En caso de
        error de lectura, devuelve 'HASH_ERROR' como en v35/v36.
        """
        try:
            st = os.stat(file_path)
            key = (str(Path(file_path).resolve()), int(st.st_size), float(st.st_mtime))
            cached = self._sha256_cache.get(key)
            if cached:
                return cached
        except OSError:
            key = None

        sha256_hash = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            digest = sha256_hash.hexdigest()
            if key is not None:
                self._sha256_cache[key] = digest
            return digest
        except Exception:
            return "HASH_ERROR"

    def validate_input(self, info):
        if not (44100 <= info.samplerate <= 192000):
            return False, f"SAMPLE RATE OUT OF RANGE: {info.samplerate}Hz"
        valid_subtypes = ['PCM_16', 'PCM_24', 'PCM_32', 'FLOAT', 'DSD_DSF', 'DSD_DFF']
        if info.subtype not in valid_subtypes and 'PCM' not in str(info.subtype):
            return False, f"UNSUPPORTED FORMAT: {info.subtype}"
        return True, "OK"

    # ------------------------------------------------------------------
    # Métodos de Análisis DSP de Audio
    # ------------------------------------------------------------------
    def check_hum(self, sig, fs, target_f):
        if sig.ndim > 1:
            sig = np.mean(sig, axis=1)
        nperseg_val = int(min(len(sig), fs * 2))
        f, psd = signal.welch(sig, fs, nperseg=nperseg_val)
        idx = np.argmin(np.abs(f - target_f))
        start_idx = max(0, idx - 10)
        end_idx = min(len(psd), idx + 10)
        local_mean = np.mean(psd[start_idx:end_idx])
        snr = psd[idx] / (local_mean + 1e-12)
        idx2 = np.argmin(np.abs(f - (target_f * 2)))
        snr2 = psd[idx2] / (np.mean(psd[max(0, idx2 - 10):min(len(psd), idx2 + 10)]) + 1e-12)
        if snr > 20 and snr2 > 5:
            return "🔴 HUM CONFIRMADO", float(snr)
        if snr > 10:
            return "🟡 POSIBLE HUM", float(snr)
        return "✓ LIMPIO", float(snr)

    def extract_log_data(self, audio_path):
        evidence = {"source": "UNAVAILABLE", "log_found": False}
        parent = Path(audio_path).parent
        possible_logs = list(parent.glob("*.log")) + list(parent.glob("*.logX")) + list(parent.glob("*.cue"))
        for plog in possible_logs:
            try:
                content = plog.read_text(errors='ignore')
                if any(x in content for x in ["Exact Audio Copy", "EAC", "X Lossless Decoder", "XLD"]):
                    evidence["source"] = "EAC/XLD Certified"
                    evidence["log_found"] = True
                    break
            except Exception:
                continue
        return evidence

    def calculate_loudness(self, data, fs):
        if HAS_PYLOUDNORM:
            try:
                meter = pyln.Meter(fs)
                integrated = meter.integrated_loudness(data)
                return float(integrated)
            except Exception:
                return "APPROXIMATE_ERROR"
        return "OPTIONAL_DEPENDENCY_MISSING"

    def calculate_dr14(self, data, fs):
        dr_values = []
        window_samples = int(3 * fs)
        for ch in range(data.shape[1]):
            ch_data = data[:, ch]
            ch_data_active = ch_data[np.abs(ch_data) > 0.0003]
            if len(ch_data_active) < window_samples:
                dr_values.append(0.0)
                continue
            num_blocks = len(ch_data_active) // window_samples
            blocks = np.reshape(ch_data_active[:num_blocks * window_samples], (num_blocks, window_samples))
            rms_blocks = np.sort(np.sqrt(np.mean(blocks**2, axis=1)))[::-1]
            top_20_count = max(1, int(num_blocks * 0.2))
            rms_top_20 = np.sqrt(np.mean(rms_blocks[:top_20_count]**2))
            sample_peak = np.max(np.abs(ch_data_active))
            dr_val = 20 * np.log10(sample_peak + 1e-12) - 20 * np.log10(rms_top_20 + 1e-12)
            dr_values.append(float(dr_val))
        return dr_values

    def analyze_digital_integrity(self, data, fs):
        results = {}
        num_channels = data.shape[1]
        tp_list = []
        for ch in range(num_channels):
            ch_data = data[:, ch]
            oversampled = signal.resample_poly(ch_data, 4, 1)
            tp_db = float(20 * np.log10(np.max(np.abs(oversampled)) + 1e-12))
            tp_list.append(tp_db)
            sample_peak_db = float(20 * np.log10(np.max(np.abs(ch_data)) + 1e-12))
            is_clipped = np.abs(ch_data) >= 0.999
            runs = np.diff(np.where(np.concatenate(([is_clipped[0]], is_clipped[:-1] != is_clipped[1:], [True])))[0])[::2]
            max_run = int(np.max(runs)) if len(runs) > 0 else 0
            status = "NO_CLIPPING_DETECTADO"
            if tp_db > 0.01:
                status = "TRUE_PEAK_EXCESIVO"
            if max_run >= 3:
                status = "CLIPPING_DETECTADO"
            elif max_run > 0:
                status = "POSIBLE_CLIPPING"
            results[f"ch{ch+1}"] = {
                "sample_peak_db": sample_peak_db,
                "true_peak_db": tp_db,
                "clipping_status": status,
                "consecutive_clipped_samples": max_run,
                "dc_offset_linear": float(np.mean(ch_data)),
                "dc_offset_db": float(20 * np.log10(abs(np.mean(ch_data)) + 1e-12))
            }
        return results, float(max(tp_list))

    def analyze_spectral_stft(self, data, fs):
        sig = np.mean(data, axis=1)
        f, t, Zxx = signal.stft(sig, fs, nperseg=4096, noverlap=4096-1024, window='hann')
        magnitude = np.abs(Zxx)
        avg_spectrum = np.mean(magnitude, axis=1)
        centroid = np.sum(f * avg_spectrum) / (np.sum(avg_spectrum) + 1e-12)
        total_mag = np.sum(avg_spectrum) + 1e-12
        energy_dist = {}
        max_valid_f = 0

        bands = [
            ("20-60Hz", 20, 60),
            ("60-150Hz", 60, 150),
            ("150-400Hz", 150, 400),
            ("400Hz-2kHz", 400, 2000),
            ("2-5kHz", 2000, 5000),
            ("5-12kHz", 5000, 12000),
        ]
        for name, low, high in bands:
            mask = (f >= low) & (f < high)
            perc = (np.sum(avg_spectrum[mask]) / total_mag) * 100
            energy_dist[name] = float(perc)
            if perc > 0.05:
                max_valid_f = high

        nyquist = fs / 2
        if fs <= 48000:
            high_limit = nyquist
            band_name = f"12-{int(high_limit/1000)}kHz"
        else:
            high_limit = 20000
            band_name = "12-20kHz"

        mask = (f >= 12000) & (f < high_limit)
        perc = (np.sum(avg_spectrum[mask]) / total_mag) * 100
        energy_dist[band_name] = float(perc)
        if perc > 0.05:
            max_valid_f = high_limit

        if fs > 48000:
            extra_high = min(48000, nyquist)
            if extra_high > 20000:
                mask_extra = (f >= 20000) & (f < extra_high)
                perc_extra = (np.sum(avg_spectrum[mask_extra]) / total_mag) * 100
                if perc_extra > 0.05:
                    extra_name = f"20-{int(extra_high/1000)}kHz"
                    energy_dist[extra_name] = float(perc_extra)
                    if perc_extra > 0.05:
                        max_valid_f = extra_high

        return {
            "centroid": float(centroid),
            "estimated_lowpass_cutoff": int(max_valid_f),
            "energy_distribution_percent": energy_dist,
            "stft_params": {"fft": 4096, "hop": 1024, "window": "hann"}
        }

    def analyze_transients(self, data, fs):
        win_size = int(0.050 * fs)
        sig = np.abs(data[:, 0])
        num_wins = len(sig) // win_size
        if num_wins < 2:
            return "INSUFFICIENT_DATA"
        wins = np.reshape(sig[:num_wins*win_size], (num_wins, win_size))
        pks = np.max(wins, axis=1)
        rms = np.sqrt(np.mean(wins**2, axis=1))
        crest_factors = pks / (rms + 1e-12)
        avg_crest = np.mean(crest_factors)
        std_crest = np.std(crest_factors)
        status = "INDICADOR_DE_TRANSITORIOS_CONSERVADOS"
        if avg_crest < 3.0:
            status = "POSIBLE_LIMITACION_DE_ATAQUES"
        return {"avg_micro_crest": float(avg_crest),
                "dynamic_stability_std": float(std_crest),
                "transient_status": status}

    def perform_null_test(self, data_ref, data_comp):
        min_len = min(len(data_ref), len(data_comp))
        ref = data_ref[:min_len, 0]
        comp = data_comp[:min_len, 0]
        residue = ref - comp
        residue_rms = np.sqrt(np.mean(residue**2))
        residue_peak = np.max(np.abs(residue))
        status = "MASTER_DISTINTO"
        if residue_peak < 1e-7:
            status = "MISMO_AUDIO_O_CASI_MISMO"
        elif residue_rms < 0.001:
            status = "MISMO_MASTER_CON_GANANCIA_DISTINTA"
        elif residue_rms < 0.01:
            status = "PROBABLE_MISMO_MASTER_CON_EQ_DISTINTA"
        return {"status": status,
                "residue_rms_db": float(20 * np.log10(residue_rms + 1e-12)),
                "residue_peak_db": float(20 * np.log10(residue_peak + 1e-12))}

    def calculate_stereo_dynamics(self, data):
        rms_global = np.sqrt(np.mean(data**2))
        peak_global = np.max(np.abs(data))
        crest_factor = 20 * np.log10(peak_global / (rms_global + 1e-12))
        rms_db = 20 * np.log10(rms_global + 1e-12)
        phase_corr = 0.0
        mid = data[:, 0] if data.shape[1] == 1 else (data[:, 0] + data[:, 1]) / 2
        side = np.zeros_like(mid) if data.shape[1] == 1 else (data[:, 0] - data[:, 1]) / 2
        if data.shape[1] >= 2:
            phase_corr = np.corrcoef(data[:, 0], data[:, 1])[0, 1]
        return {
            "rms_global_db": float(rms_db),
            "crest_factor_db": float(crest_factor),
            "phase_correlation": float(phase_corr),
            "mid_rms_db": float(20 * np.log10(np.sqrt(np.mean(mid**2)) + 1e-12)),
            "side_rms_db": float(20 * np.log10(np.sqrt(np.mean(side**2)) + 1e-12)),
            "mid_side_ratio_db": float(20 * np.log10((np.sqrt(np.mean(mid**2)) + 1e-12) / (np.sqrt(np.mean(side**2)) + 1e-12)))
        }

    def extract_embedded_tags(self, file_path):
        if not HAS_MUTAGEN:
            return {"status": "MUTAGEN_NOT_INSTALLED"}
        try:
            mf = mutagen.File(file_path)
            if mf is None or not hasattr(mf, 'tags') or not mf.tags:
                return {}
            tags = {}
            for key, value in mf.tags.items():
                key_upper = key.upper()
                if isinstance(value, list):
                    if len(value) == 1:
                        tags[key_upper] = str(value[0])
                    else:
                        tags[key_upper] = ", ".join(str(v) for v in value)
                else:
                    tags[key_upper] = str(value)
            return tags
        except Exception:
            return {}

    # ------------------------------------------------------------------
    # Extracción de Artista/Título y Metadatos desde Ruta
    # ------------------------------------------------------------------
    def _extract_artist_title_from_path(self, path):
        p = Path(path)
        filename = p.stem
        match = re.match(r'^(?:\d{1,2}\s*[-.]?\s*)?(.+?)\s+-\s+(.+)$', filename)
        if match:
            artist = match.group(1).strip()
            title = match.group(2).strip()
            artist = re.sub(r'\[[^\]]*\]|\([^)]*\)', '', artist).strip()
            title = re.sub(r'\[[^\]]*\]|\([^)]*\)', '', title).strip()
            return artist, title
        parent_name = p.parent.name
        match_parent = re.match(r'^(?:\d{4}\s*-\s*)?(.+?)\s+-\s+(.+)$', parent_name)
        if match_parent:
            artist = match_parent.group(1).strip()
            title = filename
            return artist, title
        return None, filename

    def _combined_source_parts(self, path, doc_evidence, embedded_tags):
        parts = [("PATH", str(path))]
        if doc_evidence:
            for f in doc_evidence.get("files_found", []):
                parts.append(("DOC_FILE", str(f)))
            for c in doc_evidence.get("claims", []):
                parts.append(("DOC_SOURCE", str(c.get("source_file", ""))))
                parts.append(("DOC_CLAIM:" + str(c.get("source_file", "")), str(c.get("claim", ""))))
        if embedded_tags:
            for k, v in embedded_tags.items():
                if isinstance(v, str):
                    parts.append(("EMBEDDED_TAG:" + str(k), v))
        return parts

    def _combined_source_text(self, path, doc_evidence, embedded_tags):
        parts = self._combined_source_parts(path, doc_evidence, embedded_tags)
        return " ".join(text for _, text in parts).lower()

    def _detect_artist_override_from_text(self, text):
        if not text:
            return None
        text_folded = _fold_text(text)
        for artist, genre in self.psycho.artist_genre_overrides.items():
            if _fold_text(artist) in text_folded:
                return artist
        return None

    def _detect_ripper(self, path, doc_evidence, embedded_tags):
        text = self._combined_source_text(path, doc_evidence, embedded_tags)
        for ripper in self.psycho.ripadores_elite:
            if ripper.lower() in text:
                return ripper
        for ripper in self.psycho.ripadores_secundarios:
            if ripper.lower() in text:
                return ripper
        for ripper in self.psycho.rippers_confiables:
            if ripper.lower() in text:
                return ripper
        return None

    def _detect_edition(self, path, doc_evidence, embedded_tags):
        text = self._combined_source_text(path, doc_evidence, embedded_tags)
        for ed in self.psycho.ediciones_destacadas:
            if isinstance(ed, dict):
                nombre = ed.get("nombre", "")
                catalogos = ed.get("catalogos", [])
                if nombre.lower() in text:
                    return nombre
                for cat in catalogos:
                    if cat.lower() in text:
                        return nombre
            else:
                if ed.lower() in text:
                    return ed
        return None

    def _detect_provenance(self, path, doc_evidence, embedded_tags):
        return {
            "ripper_detailed": self._detect_ripper_detailed(path, doc_evidence, embedded_tags),
            "edition_detailed": self._detect_edition_detailed(path, doc_evidence, embedded_tags)
        }

    def _detect_ripper_detailed(self, path, doc_evidence, embedded_tags):
        parts = self._combined_source_parts(path, doc_evidence, embedded_tags)
        folded_parts = [(label, _fold_text(text)) for label, text in parts]
        text_all = " ".join(t for _, t in folded_parts)
        for attr, categoria in (("ripadores_elite", "ELITE"),
                                 ("ripadores_secundarios", "SECONDARY"),
                                 ("rippers_confiables", "LEGACY")):
            for ripper in (getattr(self.psycho, attr, []) or []):
                r = _fold_text(ripper)
                if r and r in text_all:
                    bases = [label for label, t in folded_parts if r in t]
                    status = "DOCUMENTED" if any(b.startswith("DOC_CLAIM") for b in bases) \
                             else "TEXTUAL_DETECTION"
                    return {"ripper": ripper, "categoria": categoria,
                            "status": status, "detection_basis": bases}
        return {"ripper": None, "categoria": None, "status": "UNKNOWN", "detection_basis": []}

    def _detect_edition_detailed(self, path, doc_evidence, embedded_tags):
        parts = self._combined_source_parts(path, doc_evidence, embedded_tags)
        folded_parts = [(label, _fold_text(text)) for label, text in parts]
        text_all = " ".join(t for _, t in folded_parts)
        doc_text = " ".join(t for label, t in folded_parts if label.startswith("DOC_CLAIM"))
        for ed in self.psycho.ediciones_destacadas:
            if isinstance(ed, dict):
                nombre = ed.get("nombre", "")
                candidatos = [nombre] + list(ed.get("catalogos", [])) + list(ed.get("aliases_comunidad", []))
                for variants in (ed.get("matching_variants", {}) or {}).values():
                    candidatos.extend(variants)
                matched = []
                for cand in candidatos:
                    c = _fold_text(cand)
                    if c and c in text_all:
                        matched.append(cand)
                if matched:
                    corroborated = any(_fold_text(m) in doc_text for m in matched)
                    weak = bool(ed.get("requiere_corroboracion")) and not corroborated
                    status = "DOCUMENTED" if corroborated else "TEXTUAL_DETECTION"
                    return {"edition": nombre, "status": status, "matched": matched,
                            "corroborated": corroborated, "entry": ed, "weak": weak}
            else:
                e = _fold_text(ed)
                if e and e in text_all:
                    return {"edition": ed, "status": "TEXTUAL_DETECTION",
                            "matched": [ed], "corroborated": False,
                            "entry": None, "weak": False}
        return {"edition": None, "status": "UNKNOWN", "matched": [],
                "corroborated": False, "entry": None, "weak": False}

    def _classify_detection(self, detected, text_fields, doc_evidence, kind):
        if not detected:
            return "NONE"
        keywords = []
        try:
            rules = (self.psycho.reglas_deteccion_era or {}).get(kind + "_detection", {})
            keywords = [_fold_text(k) for k in rules.get("keywords", [])]
        except Exception:
            keywords = []
        claims_text = _fold_text(" ".join(
            str(c.get("claim", "")) for c in doc_evidence.get("claims", [])
        ))
        if keywords and any(kw in claims_text for kw in keywords):
            return "DOCUMENTED"
        return "DETECTED"

    def _determine_identity(self, doc_evidence, info, spectrum, tp_max,
                            provenance=None, release_year=None,
                            release_year_source=None):
        identity = {
            "declared": "UNKNOWN",
            "inferred": "UNKNOWN",
            "confirmed": "UNKNOWN",
            "source": "NONE"
        }
        claims = doc_evidence.get("claims", [])
        labels = [c["claim"].strip().strip(',') for c in claims if "RELEASE_LABEL" in c.get("evidence_type", "")]
        catalogs = [c["claim"].strip().strip(',') for c in claims if "CATALOG_NUMBER" in c.get("evidence_type", "")]
        unique_labels = list(dict.fromkeys(labels))
        unique_catalogs = list(dict.fromkeys(catalogs))

        prov = provenance or {}
        rip_info = prov.get("ripper_detailed", {}) or {}
        ed_info = prov.get("edition_detailed", {}) or {}
        ed_entry = ed_info.get("entry") or {}

        identity["label"] = unique_labels[0] if unique_labels else None
        identity["catalog_number"] = unique_catalogs[0] if unique_catalogs else None
        identity["catalog_numbers"] = unique_catalogs
        identity["edition"] = ed_info.get("edition")
        identity["edition_status"] = ed_info.get("status", "UNKNOWN")
        identity["edition_region"] = ed_entry.get("region") if ed_info.get("edition") else None
        identity["edition_sello"] = ed_entry.get("sello") if ed_info.get("edition") else None
        identity["format"] = getattr(info, "subtype", None) if info is not None else None
        identity["release_year"] = release_year
        identity["release_year_status"] = "DECLARED" if release_year else "UNKNOWN"
        if release_year and release_year_source:
            identity["release_year_source"] = release_year_source
        identity["ripper"] = rip_info.get("ripper")
        identity["ripper_status"] = rip_info.get("status", "UNKNOWN")
        identity["evidence_references"] = sorted({
            c.get("source_file", "") for c in claims if c.get("source_file")
        })

        if unique_labels or unique_catalogs:
            identity["declared"] = ", ".join(unique_labels + unique_catalogs)
            identity["source"] = "DOCUMENTATION"
            identity["confirmed"] = "DOCUMENTED_PROVENANCE"
        elif ed_info.get("edition") and ed_info.get("status") == "DOCUMENTED":
            identity["source"] = "DOCUMENTATION"
            identity["confirmed"] = "DOCUMENTED_PROVENANCE"
        elif ed_info.get("edition") or rip_info.get("ripper"):
            identity["source"] = "TEXT_COMBINED"
            identity["confirmed"] = "TEXTUAL_DETECTION"
        else:
            identity["source"] = "UNCONFIRMED"
            identity["confirmed"] = "UNKNOWN"
        identity["inferred"] = ed_info.get("edition") or "UNKNOWN"

        if identity["confirmed"] == "DOCUMENTED_PROVENANCE":
            identity["confidence"] = "HIGH"
        elif identity["confirmed"] == "TEXTUAL_DETECTION":
            identity["confidence"] = "MEDIUM"
        else:
            identity["confidence"] = "LOW"
        return identity

    # ------------------------------------------------------------------
    # Detección de Soporte Vinilo (Multilingüe / RuTracker / SGM)
    # ------------------------------------------------------------------
    def _detect_vinyl(self, path, doc_evidence, embedded_tags, sidecar_data=None) -> bool:
        keywords = ["vinyl", "vinil", "винил", " lp ", "[lp]", "(lp)", "- lp", "_lp_", "turntable", "phono"]
        combined = self._combined_source_text(path, doc_evidence, embedded_tags)
        if sidecar_data:
            combined += " " + json.dumps(sidecar_data).lower()
        combined_folded = _fold_text(combined)
        return any(kw in combined_folded for kw in keywords)

    # ------------------------------------------------------------------
    # Detección de Digital Commercial Provenance (DCP)
    # ------------------------------------------------------------------
    def _detect_dcp(self, embedded_tags: dict, sidecar_data: dict, path=None, doc_evidence=None) -> Tuple[bool, str]:
        """
        C1: v37.1 elimina el bloque duplicado inalcanzable que existía en
        v35/v36. La semántica observable es idéntica: requiere ISRC + un
        metadato secundario + una plataforma oficial detectada en los
        campos configurados (o en el path/sidecar).
        """
        has_isrc = False
        if embedded_tags and embedded_tags.get("ISRC"):
            has_isrc = True
        elif sidecar_data and (sidecar_data.get("ISRC") or sidecar_data.get("metadata", {}).get("ISRC")):
            has_isrc = True

        if not has_isrc:
            return False, ""

        has_secondary = False
        sec_keys = ("UPC", "LABEL", "CATALOGNUMBER", "CATALOG_NUMBER", "ORGANIZATION")
        if embedded_tags and any(embedded_tags.get(k) for k in sec_keys):
            has_secondary = True
        elif sidecar_data and any(sidecar_data.get(k) or sidecar_data.get("metadata", {}).get(k) for k in sec_keys):
            has_secondary = True

        if not has_secondary:
            return False, ""

        dcp_rules = self.psycho.jerarquia_de_evidencia.get("LEVEL_3.5", {})
        platform_keywords = dcp_rules.get("platform_keywords", [
            "beatport", "qobuz", "tidal", "apple music", "apple digital master",
            "amazon music", "amazon hd", "deezer", "bandcamp", "purchased at", "bought from"
        ])
        search_fields = dcp_rules.get("search_fields", [
            "ENCODER", "COMMENTS", "COMMENT", "ENCODED_BY", "ENCODEDBY",
            "PROVIDER", "TOOL", "ALBUM"
        ])

        search_texts = []
        if embedded_tags:
            for field in search_fields:
                val = embedded_tags.get(field)
                if val:
                    search_texts.append(str(val))
        if path:
            search_texts.append(str(path))
        if sidecar_data:
            search_texts.append(json.dumps(sidecar_data))

        text_to_check = _fold_text(" ".join(search_texts))
        for kw in platform_keywords:
            if _fold_text(kw) in text_to_check:
                return True, kw

        return False, ""

    # ------------------------------------------------------------------
    # Detección del Tier Prestige (Máximo 100 Puntos)
    # ------------------------------------------------------------------
    def _detect_prestige_tier(self, info, ripper_bonus: int, edition_name: Optional[str],
                              edition_status: str, is_vinyl: bool, is_dsd: bool) -> Tuple[bool, str]:
        if is_dsd:
            return True, "DSD/SACD nativo transferido de cinta máster."

        if is_vinyl and ripper_bonus >= 15:
            return True, "Ripeo de vinilo de ultra fidelidad por ripeador élite."

        if edition_name == "MFSL" and edition_status == "DOCUMENTED":
            return True, "Edición audiófila MFSL (Mobile Fidelity) documentada."

        return False, ""
    # ------------------------------------------------------------------
    # Cálculo de ranking técnico, documental y Tiers
    # ------------------------------------------------------------------
    def _compute_ranking(self, info, integrity, tp_max, spectrum, dynamics,
                         hum50, hum60, stereo_dyn, doc_ev, identity,
                         embedded_tags=None, path=None, provenance=None, sidecar_data=None):
        tech = 100.0
        if tp_max > 0.1:
            penalty = min(20.0, (tp_max - 0.1) * 50.0)
            tech -= penalty
        if spectrum["estimated_lowpass_cutoff"] < 16000:
            tech -= 30.0
        dr_avg = float(np.mean(dynamics["dr14"])) if dynamics["dr14"] else 0.0
        if dr_avg < 8.0:
            tech -= 15.0
        if hum50.startswith("🔴") or hum60.startswith("🔴"):
            tech -= 10.0
        tech = max(0.0, min(100.0, tech))

        combined_text = self._combined_source_text(path, doc_ev, embedded_tags) if path else ""
        if provenance is None and path:
            provenance = {
                "ripper_detailed": self._detect_ripper_detailed(path, doc_ev, embedded_tags),
                "edition_detailed": self._detect_edition_detailed(path, doc_ev, embedded_tags)
            }
        rip_detailed = (provenance or {}).get("ripper_detailed", {}) or {}
        ed_detailed = (provenance or {}).get("edition_detailed", {}) or {}
        ripper = rip_detailed.get("ripper")
        edition = ed_detailed.get("edition")
        edition_status = ed_detailed.get("status", "UNKNOWN")
        edition_weak = bool(ed_detailed.get("weak"))

        is_vinyl = self._detect_vinyl(path, doc_ev, embedded_tags, sidecar_data)
        is_dsd = False
        if sidecar_data:
            is_dsd = bool(sidecar_data.get("is_dsd") or sidecar_data.get("dsd_detected") or
                          str(sidecar_data.get("source_extension", "")).lower() in [".dsf", ".dff"])
        if path and Path(path).suffix.lower() in [".dsf", ".dff"]:
            is_dsd = True

        is_dcp, dcp_platform = self._detect_dcp(embedded_tags, sidecar_data, path, doc_ev)

        ripper_bonus = 0
        if ripper and not is_dcp:
            ripper_lower = ripper.lower()
            if ripper_lower in [r.lower() for r in self.psycho.ripadores_elite]:
                ripper_bonus = 15
            elif ripper_lower in [r.lower() for r in self.psycho.ripadores_secundarios]:
                ripper_bonus = 5

        edition_bonus = 15 if (edition and not edition_weak and not is_dcp) else 0

        doc_score = 0.0
        base = 0.0
        rationale = "Sin documentación ni metadatos relevantes."

        if is_dcp:
            base = 45.0
            ripper_bonus = 0
            edition_bonus = 0
            doc_score = 45.0
            rationale = f"Digital Commercial Provenance ({dcp_platform}): metadatos ISRC y plataforma verificados. Sin bonos físicos."
        elif doc_ev["status"] == "DOCUMENTED":
            log_complete = doc_ev.get("log_complete", False)
            cue_complete = doc_ev.get("cue_complete", False)
            has_log = any("EAC_LOG" in c.get("evidence_type","") or "XLD_LOG" in c.get("evidence_type","")
                          or "GENERIC_LOG" in c.get("evidence_type","") for c in doc_ev["claims"])
            has_cue = any("CUE_" in c.get("evidence_type","") for c in doc_ev["claims"])
            has_nfo = any(f.lower().endswith(".nfo") or f.lower().endswith(".txt") for f in doc_ev.get("files_found", []))

            if is_dsd:
                base = 100.0
                rationale = "Fuente DSD/SACD nativa de alta resolución verificada."
            elif is_vinyl and (has_cue or has_nfo) and ripper_bonus >= 15:
                base = 85.0
                rationale = f"Ripeo de vinilo analógico verificado con CUE/NFO por ripeador élite {ripper}."
            elif has_log and has_cue and log_complete and cue_complete:
                base = 100.0
                rationale = "Documentación completa: log EAC/XLD fiable y CUE verificado."
            elif is_vinyl and has_cue:
                base = 75.0
                rationale = "Ripeo de vinilo con CUE presente."
            elif has_log or has_cue:
                base = 50.0
                rationale = "Documentación parcial: log o CUE incompleto o sin verificación total."
            else:
                base = 25.0
                rationale = "Documentación genérica encontrada (sin log/CUE específicos)."

            if ripper_bonus >= 15 and edition_bonus > 0:
                base = max(base, 80.0)
                rationale += " Sinergia ripeador legendario + edición destacada: material SGM-SSS."

            doc_score = min(100.0, base + ripper_bonus + edition_bonus)
            if ripper_bonus > 0:
                rationale += f" Bono ripeador: +{ripper_bonus}."
            if edition_bonus > 0:
                rationale += f" Bono edición: +{edition_bonus} ({edition})."
        else:
            relevant_keys = ["ARTIST", "TITLE", "ALBUM", "ISRC", "CATALOGNUMBER", "LABEL", "DATE", "GENRE"]
            if embedded_tags and any(k in embedded_tags for k in relevant_keys):
                base = 25.0
                rationale = "Solo metadatos embebidos consistentes. Sin documentación externa."
            else:
                base = 0.0
                rationale = "Sin documentación ni metadatos relevantes."
            doc_score = base

        # Determinación de Insignias SGM de Honor y Techos
        is_prestige, prestige_reason = self._detect_prestige_tier(
            info, ripper_bonus, edition, edition_status, is_vinyl, is_dsd
        )

        has_real_docs = (doc_ev.get("status") == "DOCUMENTED") and (
            any("EAC_LOG" in c.get("evidence_type","") or "XLD_LOG" in c.get("evidence_type","") for c in doc_ev.get("claims", [])) or
            any("CUE_" in c.get("evidence_type","") for c in doc_ev.get("claims", []))
        )

        final_calculated = tech * 0.8 + doc_score * 0.2

        if is_dcp:
            max_allowed = 80
            final = min(final_calculated, float(max_allowed))
            if final >= 80.0:
                tier_name = "SGM-S"
                tier_reason = f"Santo Grial Digital (SGM-S): Compra oficial {dcp_platform} que alcanzó el techo máximo de 80 pts."
            else:
                tier_name = "DCP"
                tier_reason = f"Digital Commercial Provenance ({dcp_platform}). Puntuación: {final:.1f}/80 pts."
        elif is_prestige:
            max_allowed = 100
            final = min(final_calculated, float(max_allowed))
            if final >= 99.0:
                tier_name = "SGM-SSS"
                tier_reason = f"Santo Grial Supremo (SGM-SSS): {prestige_reason} Calificación máxima de ultra fidelidad."
            else:
                tier_name = "PRESTIGE"
                tier_reason = f"Tier Prestige: {prestige_reason} Puntuación: {final:.1f}/100 pts."
        else:
            if has_real_docs:
                max_allowed = 90
                final = min(final_calculated, float(max_allowed))
                if final >= 90.0:
                    tier_name = "SGM-SS"
                    tier_reason = "Santo Grial en CD (SGM-SS): CD físico certificado con Log/CUE que alcanzó el techo máximo de 90 pts."
                else:
                    tier_name = "STANDARD"
                    tier_reason = f"Tier Standard: CD físico con documentación. Puntuación: {final:.1f}/90 pts."
            else:
                max_allowed = 75
                final = min(final_calculated, float(max_allowed))
                tier_name = "UNVERIFIED"
                tier_reason = "Fuente digital sin documentación externa (Telegram/Web genérica). Techo fijado en 75 pts para preservar jerarquía forense."

        score_capped = final_calculated > float(max_allowed)

        tier_info = {
            "detected_tier": tier_name,
            "tier_reason": tier_reason,
            "max_allowed_score": max_allowed,
            "score_capped": score_capped,
            "final_calculated": round(final_calculated, 2),
            "is_dcp": is_dcp,
            "dcp_platform": dcp_platform if is_dcp else "",
            "is_prestige": is_prestige,
            "is_vinyl": is_vinyl,
            "is_dsd": is_dsd
        }

        components = {
            "technical_score": {
                "score": tech,
                "source": "AUDIO_MEASUREMENT",
                "details": {
                    "true_peak_excesivo": bool(tp_max > 0.1),
                    "lowpass_suspected": bool(spectrum["estimated_lowpass_cutoff"] < 16000),
                    "low_dr": bool(dr_avg < 8.0),
                    "hum_detected": bool(hum50.startswith("🔴") or hum60.startswith("🔴"))
                }
            },
            "documentary_score": {
                "score": doc_score,
                "source": "DOCUMENTARY_EVIDENCE",
                "details": {
                    "status": doc_ev["status"],
                    "evidence_level": doc_ev["evidence_level"],
                    "scoring_note": rationale,
                    "ripper_detected": ripper,
                    "edition_highlight_detected": edition,
                    "bonus_applied": (ripper_bonus + edition_bonus) > 0,
                    "base_score": float(base),
                    "ripper_bonus": ripper_bonus,
                    "edition_bonus": edition_bonus,
                    "sgm_sss_synergy": bool(ripper_bonus >= 15 and edition_bonus > 0),
                    "final_documentary_score": float(doc_score),
                    "ripper_status": rip_detailed.get("status", "UNKNOWN"),
                    "edition_status": ed_detailed.get("status", "UNKNOWN"),
                    "edition_weak_match": edition_weak,
                    "edition_matched_strings": ed_detailed.get("matched", []),
                    "ripper_detection_basis": rip_detailed.get("detection_basis", [])
                }
            },
            "tier": tier_info
        }

        return tech, doc_score, final, components

    # ------------------------------------------------------------------
    # analyze_file (V37.1: mastering_year, sidecar validation, context.json)
    # ------------------------------------------------------------------
    def analyze_file(self, path, is_comparison=False, ref_data=None):
        filename = Path(path).name
        try:
            info = sf.info(path)
            valid, msg = self.validate_input(info)
            if not valid:
                return {"filename": filename, "status": "FAILED", "reason": msg}

            data, fs = sf.read(path, dtype='float32')
            if data.ndim == 1:
                data = data.reshape(-1, 1)

            # --- Mediciones de audio DSP ---
            integrity, tp_max = self.analyze_digital_integrity(data, fs)
            spectrum = self.analyze_spectral_stft(data, fs)
            dynamics = {
                "dr14": self.calculate_dr14(data, fs),
                "loudness_lufs": self.calculate_loudness(data, fs),
                "transients": self.analyze_transients(data, fs)
            }
            hum_status_50, hum_snr_50 = self.check_hum(data, fs, 50)
            hum_status_60, hum_snr_60 = self.check_hum(data, fs, 60)
            stereo_dyn = self.calculate_stereo_dynamics(data)

            flat_mono = np.mean(data, axis=1) if data.shape[1] > 1 else data[:, 0]
            noise_floor_db = float(20 * np.log10(np.percentile(np.abs(flat_mono), 5) + 1e-12))

            comp_res = {}
            if is_comparison and ref_data is not None:
                comp_res = self.perform_null_test(ref_data, data)

            # --- Análisis Documental y Metadatos ---
            doc_analyzer = DocumentEvidenceAnalyzer(path)
            doc_analyzer.parse_all()
            documentary_evidence = doc_analyzer.evidence

            embedded_tags = self.extract_embedded_tags(path)

            # --- Parsear sidecar JSON si existe (C7: validación estricta) ---
            sidecar_data = None
            sidecar_path = Path(path).with_suffix('.json')
            sidecar_info = {"path": str(sidecar_path), "status": "NOT_FOUND",
                            "valid": False, "error": None, "fields_used": [],
                            "missing_required_fields": []}
            required_fields = []
            try:
                required_fields = list(self.psycho.documentary_sidecar.get("required_fields", []) or [])
            except Exception:
                required_fields = []

            if sidecar_path.exists():
                sidecar_info["status"] = "FOUND_INVALID"
                try:
                    with open(sidecar_path, 'r', encoding='utf-8') as f:
                        sidecar_data = json.load(f)
                    missing = [k for k in required_fields if not sidecar_data.get(k)]
                    if missing:
                        sidecar_info["missing_required_fields"] = missing
                        sidecar_info["error"] = (
                            "required_fields ausentes: " + ", ".join(missing)
                        )
                        # No bloquea el análisis; el sidecar se conserva para lectura
                        # contextual y se marca como inválido en el reporte.
                        sidecar_info["valid"] = False
                    else:
                        sidecar_info["status"] = "FOUND_VALID"
                        sidecar_info["valid"] = True
                except Exception as e:
                    sidecar_data = None
                    sidecar_info["error"] = str(e)

            # --- Extracción de Años ---
            year_candidates = []
            release_year = None
            release_year_source = None
            original_track_year = None
            mastering_year = None
            mastering_year_source = None

            # 1) Desde sidecar
            if sidecar_data:
                date_norm = None
                date_key = None
                for _key in ("date_normalized", "date"):
                    _val = sidecar_data.get(_key)
                    if _val is not None and len(str(_val)) >= 4:
                        date_norm = str(_val)
                        date_key = _key
                        break
                if date_norm and date_key:
                    try:
                        y = int(date_norm[:4])
                        year_candidates.append((y, f"SIDECAR:{date_key}"))
                    except (ValueError, TypeError):
                        pass
                    sidecar_info["fields_used"].append(date_key)
                if not year_candidates:
                    copyright_str = sidecar_data.get("metadata", {}).get("copyright", "")
                    if copyright_str:
                        try:
                            y = int(re.findall(r'\b(?:19|20)\d{2}\b', str(copyright_str))[0])
                            year_candidates.append((y, "SIDECAR:copyright"))
                        except (IndexError, ValueError, TypeError):
                            pass
                        sidecar_info["fields_used"].append("metadata.copyright")

            # 2) Desde tags embebidos
            if embedded_tags:
                year_str = embedded_tags.get("DATE") or embedded_tags.get("YEAR")
                if year_str:
                    try:
                        y = int(re.findall(r'\b(?:19|20)\d{2}\b', str(year_str))[0])
                        year_candidates.append((y, "EMBEDDED_TAGS:DATE/YEAR"))
                    except (IndexError, ValueError, TypeError):
                        pass

            # 3) Desde documentación
            doc_text = " ".join([str(c.get("claim", "")) for c in documentary_evidence.get("claims", [])])
            years_doc = re.findall(r'\b(?:19|20)\d{2}\b', doc_text)
            if years_doc:
                year_candidates.append((int(years_doc[0]), "DOC_CLAIMS"))

            if year_candidates:
                release_year, release_year_source = year_candidates[0]

            # 4) Año original desde ruta
            if release_year and release_year > 2000:
                path_str = str(path)
                years_in_path = re.findall(r'\b(?:19|20)\d{2}\b', path_str)
                if years_in_path:
                    oldest_year = min([int(y) for y in years_in_path])
                    if oldest_year < release_year:
                        original_track_year = oldest_year

            # 5) C2: mastering_year (activa la rama MASTERING_YEAR)
            mastering_year, mastering_year_source = self.psycho.extract_mastering_year(
                sidecar_data, embedded_tags, documentary_evidence
            )
            if mastering_year is not None:
                year_candidates.append((mastering_year, mastering_year_source or "MASTERING_YEAR"))

            year_discrepancies = []
            if len({y for y, _ in year_candidates}) > 1:
                year_discrepancies = [{"valor": y, "fuente": src} for y, src in year_candidates]

            # --- Procedencia e Identidad ---
            provenance = self._detect_provenance(path, documentary_evidence, embedded_tags) if path else {}

            identity = self._determine_identity(
                documentary_evidence, info, spectrum, tp_max,
                provenance=provenance,
                release_year=release_year,
                release_year_source=release_year_source
            )

            # --- Cálculo de Ranking Técnico, Documental y Tiers ---
            technical_score, doc_score, final_score, score_components = self._compute_ranking(
                info, integrity, tp_max, spectrum, dynamics, hum_status_50, hum_status_60,
                stereo_dyn, documentary_evidence, identity, embedded_tags, path,
                provenance=provenance,
                sidecar_data=sidecar_data
            )

            tier_info = score_components.get("tier", {})

            suggested_gain = 0.0
            if tp_max > self.target_tp:
                suggested_gain = self.target_tp - tp_max

            # --- Métricas para Perfil Psicoacústico ---
            dr_avg = float(np.mean(dynamics["dr14"])) if dynamics["dr14"] else 0.0
            metricas_psico = {
                "loudness_lufs": float(dynamics["loudness_lufs"]) if isinstance(dynamics["loudness_lufs"], float) else None,
                "dr14_avg": dr_avg,
                "crest_factor_db": stereo_dyn["crest_factor_db"],
                "spectral_centroid": spectrum["centroid"],
                "energy_2_5k": spectrum["energy_distribution_percent"].get("2-5kHz", 0),
                "energy_60_150": spectrum["energy_distribution_percent"].get("60-150Hz", 0),
                "energy_150_400": spectrum["energy_distribution_percent"].get("150-400Hz", 0),
                "phase_correlation": stereo_dyn["phase_correlation"],
                "mid_side_ratio_db": stereo_dyn["mid_side_ratio_db"],
                "avg_micro_crest": dynamics["transients"]["avg_micro_crest"] if isinstance(dynamics["transients"], dict) else None,
                "noise_floor_db": noise_floor_db
            }

            # --- Detección Contextual de Compilación y Remaster ---
            text_fields = {
                "ALBUM": embedded_tags.get("ALBUM", "") if embedded_tags else "",
                "TITLE": embedded_tags.get("TITLE", "") if embedded_tags else "",
                "PATH": str(path),
                "FOLDER": str(Path(path).parent.name),
                "FILENAME": filename,
                "COMMENT": embedded_tags.get("COMMENT", "") if embedded_tags else ""
            }
            for c in documentary_evidence.get("claims", []):
                if c.get("evidence_type") == "CUE_TITLE":
                    text_fields["CUE_TITLE"] = c.get("claim", "")

            text_fields["DOC_CLAIMS"] = " ".join(
                str(c.get("claim", "")) for c in documentary_evidence.get("claims", []))

            is_compilation = self.psycho.detectar_compilacion(text_fields)
            is_remaster = self.psycho.detectar_remaster(text_fields)
            remaster_inferred_by_years = False
            if release_year and original_track_year and original_track_year < release_year:
                is_remaster = True
                remaster_inferred_by_years = True

            compilation_status = self._classify_detection(
                is_compilation, text_fields, documentary_evidence, "compilation")
            remaster_status = ("INFERRED" if remaster_inferred_by_years else
                               self._classify_detection(
                                   is_remaster, text_fields, documentary_evidence, "remaster"))

            # --- Detección de Era ---
            era_context = self.psycho.detectar_era_contextual(
                release_year=release_year,
                original_track_year=original_track_year,
                mastering_year=mastering_year,
                is_compilation=is_compilation,
                is_remaster=is_remaster,
                metricas=metricas_psico
            )

            # --- Resolución de Género (Tags Locales > MusicBrainz) ---
            artist_from_path, title_from_path = self._extract_artist_title_from_path(path)
            md_sha = self.get_file_hash(path)

            # 1. Prioridad Máxima: Tags Embebidos del archivo y CUE
            genre_info = self.psycho.detectar_genero(
                embedded_tags, documentary_evidence, metricas_psico,
                artist_name_override=artist_from_path
            )

            # 2. Prioridad Secundaria: MusicBrainz (solo si local dio fallback/inferencia)
            if genre_info.get("source") in ("fallback", "inference"):
                metadata_mb = {
                    "sha256": md_sha,
                    "isrc": embedded_tags.get("ISRC") if embedded_tags else None,
                    "artist": (embedded_tags.get("ARTIST") if embedded_tags else None) or artist_from_path,
                    "title": (embedded_tags.get("TITLE") if embedded_tags else None) or title_from_path,
                    "album": (embedded_tags.get("ALBUM") if embedded_tags else None)
                }
                if sidecar_data and isinstance(sidecar_data, dict):
                    md_meta = sidecar_data.get("metadata", {}) or {}
                    metadata_mb["isrc"] = metadata_mb["isrc"] or md_meta.get("ISRC")
                    metadata_mb["artist"] = metadata_mb["artist"] or md_meta.get("artist")
                    metadata_mb["title"] = metadata_mb["title"] or md_meta.get("title")
                    metadata_mb["album"] = metadata_mb["album"] or md_meta.get("album")
                mb_genre = self.genre_resolver.resolve(metadata_mb)
                if mb_genre:
                    genre_info = mb_genre

            # 3. Prioridad Terciaria: Override por texto combinado
            if genre_info.get("source") in ("fallback", "inference"):
                combined_text = self._combined_source_text(path, documentary_evidence, embedded_tags)
                if sidecar_data:
                    combined_text += " " + json.dumps(sidecar_data).lower()
                artist_detected = self._detect_artist_override_from_text(combined_text)
                if artist_detected:
                    genre_info = {"value": self.psycho.artist_genre_overrides[artist_detected],
                                  "source": "artist_override",
                                  "confidence": "HIGH",
                                  "override_origin": "combined_text"}

            # --- Cálculo de Quality Estimate ---
            quality_estimate = self.psycho.compute_quality_estimate(
                metricas_psico,
                technical_integrity_score=technical_score,
                genre_info=genre_info,
                integrity_info=integrity,
                hum_status_50=hum_status_50,
                hum_status_60=hum_status_60,
                true_peak_max=tp_max,
                era_info=era_context
            )

            sgm_sss_details = score_components.get("documentary_score", {}).get("details", {})
            sgm_sss_signal = {
                "activated": bool(sgm_sss_details.get("sgm_sss_synergy")),
                "ripper": (provenance or {}).get("ripper_detailed", {}).get("ripper"),
                "edition": (provenance or {}).get("edition_detailed", {}).get("edition"),
                "nota": "Señal documental SGM-SSS. No altera el score técnico ni garantiza autenticidad absoluta."
            }

            # --- Construcción del Reporte Completo ---
            full_report = {
                "metadata": {
                    "filename": filename,
                    "path": str(Path(path).absolute()),
                    "sr": fs,
                    "bits": info.subtype,
                    "duration": info.duration,
                    "channels": info.channels,
                    "sha256": md_sha,
                    "evidence": documentary_evidence["status"]
                },
                "integrity": integrity,
                "true_peak_max": tp_max,
                "sample_peak_max": float(20 * np.log10(np.max(np.abs(data)) + 1e-12)),
                "spectrum": spectrum,
                "dynamics": dynamics,
                "hum_analysis": {
                    "50Hz": {"status": hum_status_50, "snr": hum_snr_50},
                    "60Hz": {"status": hum_status_60, "snr": hum_snr_60}
                },
                "stereo_dynamics": stereo_dyn,
                "noise_floor_db": noise_floor_db,
                "comparison": comp_res,
                "documentary_evidence": documentary_evidence,
                "identity": identity,
                "embedded_tags": embedded_tags,
                "sidecar_metadata": sidecar_data if sidecar_data else {},
                "sidecar_info": sidecar_info,
                "gain_recommendation": {
                    "target_true_peak_dbTP": self.target_tp,
                    "measured_true_peak_dbTP": tp_max,
                    "suggested_gain_db": suggested_gain,
                    "applied": False,
                    "applied_by_script": False,
                    "original_modified": False,
                    "audio_exported": False,
                    "mvsep_upload": False,
                    "manual_tool": "Wave Editor Pro"
                },
                "ranking": {
                    "technical_score": technical_score,
                    "documentary_score": doc_score,
                    "final_score": final_score,
                    "components": score_components,
                    "tier_info": tier_info
                },
                "quality_estimate": quality_estimate,
                "historical_context": {
                    "release_year": release_year,
                    "release_year_source": release_year_source,
                    "year_candidates": [{"valor": y, "fuente": src} for y, src in year_candidates],
                    "year_discrepancies": year_discrepancies,
                    "original_track_year": original_track_year,
                    "mastering_year": mastering_year,
                    "mastering_year_source": mastering_year_source,
                    "compilation_status": compilation_status,
                    "remaster_status": remaster_status,
                    "release_type": "REISSUE_REMASTER" if is_remaster else ("COMPILATION" if is_compilation else "UNKNOWN"),
                    "is_compilation": is_compilation,
                    "is_remaster": is_remaster,
                    "release_era": self.psycho._year_to_era(release_year) if release_year else None,
                    "original_track_era": self.psycho._year_to_era(original_track_year) if original_track_year else None,
                    "sonic_era": era_context["era"] if era_context else None,
                    "sonic_character": self._classify_sonic_character(metricas_psico),
                    "historical_consistency": era_context.get("metric_consistency", "UNKNOWN") if era_context else "UNKNOWN",
                    "era_source": era_context.get("source", "UNKNOWN") if era_context else "UNKNOWN",
                    "confidence": 0.0
                },
                "era_detected": era_context,
                "provenance": {
                    "ripper": {
                        "value": (provenance or {}).get("ripper_detailed", {}).get("ripper"),
                        "categoria": (provenance or {}).get("ripper_detailed", {}).get("categoria"),
                        "status": (provenance or {}).get("ripper_detailed", {}).get("status", "UNKNOWN"),
                        "detection_basis": (provenance or {}).get("ripper_detailed", {}).get("detection_basis", []),
                        "nota": "Detección textual/documental; no equivale a procedencia confirmada."
                    },
                    "edition": {
                        "value": (provenance or {}).get("edition_detailed", {}).get("edition"),
                        "status": (provenance or {}).get("edition_detailed", {}).get("status", "UNKNOWN"),
                        "corroborated": (provenance or {}).get("edition_detailed", {}).get("corroborated", False),
                        "matched_strings": (provenance or {}).get("edition_detailed", {}).get("matched", []),
                        "weak_match": (provenance or {}).get("edition_detailed", {}).get("weak", False)
                    }
                },
                "sgm_sss_signal": sgm_sss_signal,
                "warnings": [],
                "errors": [],
                "limitations": [
                    "DR14 implementado como CUSTOM_APPROXIMATION (bloques de 3 s, top 20% RMS): no es un medidor oficial certificado.",
                    "noise_floor_db es una estimación estadística (percentil 5 de la magnitud).",
                    "True Peak calculado por sobremuestreo 4x polifásico.",
                    "Las detecciones documentales (ripper/edición/compilación/remaster) son probabilísticas y contextuales.",
                    "La era detectada es contexto histórico y por diseño no penaliza la puntuación técnica.",
                    "En v37.1 la rama MASTERING_YEAR está activa y puede alimentar la era si mastering_year es extraíble."
                ],
                "methodology": {
                    "dr_method": "CUSTOM_APPROXIMATION (window 3s, top 20% RMS, 0.0003 threshold)",
                    "lufs_method": "BS.1770-4 via pyloudnorm" if HAS_PYLOUDNORM else "BS.1770-4 approximation",
                    "true_peak_method": "4x oversampling polyphase",
                    "stft_params": "FFT 4096, hop 1024, Hann window"
                },
                "software_versions": {
                    "evolution": VERSION_EVOLUTION,
                    "v32_base": VERSION_V32_ORIGINAL,
                    "psycho_module": VERSION_PSYCHO
                },
                "non_destructive_status": self.manifest["non_destructive_status"]
            }

            self.save_reports(filename, full_report)

            # C8: context.json reducido (contrato context_output del JSON)
            try:
                self.save_context_json(filename, full_report)
            except Exception as e:
                print(f"[!] No se pudo generar context.json para {filename}: {e}")

            return full_report

        except Exception as e:
            return {"filename": filename, "status": "ERROR", "msg": str(e)}

    # ------------------------------------------------------------------
    # Clasificación del Carácter Sónico
    # ------------------------------------------------------------------
    def _classify_sonic_character(self, metricas):
        dr = metricas.get("dr14_avg")
        lufs = metricas.get("loudness_lufs")
        crest = metricas.get("crest_factor_db")
        if dr is None or lufs is None or crest is None:
            return "AMBIGUOUS"
        if dr > 12 and lufs < -14 and crest > 14:
            return "HIGH_DYNAMIC_RANGE"
        elif dr < 10 and lufs > -10 and crest < 12:
            return "DENSE_MASTER"
        else:
            return "MODERATE_DYNAMIC_RANGE"

    # ------------------------------------------------------------------
    # save_reports: genera TXT, CSV y JSON completos con trazabilidad de Tier
    # ------------------------------------------------------------------
    def save_reports(self, filename, report):
        base_name = Path(filename).stem
        self.output_dir.mkdir(exist_ok=True, parents=True)

        # --- Guardar JSON completo ---
        try:
            with open(self.output_dir / f"{base_name}.json", 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"[!] Error al guardar JSON: {e}")
            return

        md = report.get('metadata', {})
        integ = report.get('integrity', {})
        spec = report.get('spectrum', {})
        dyn = report.get('dynamics', {})
        hum = report.get('hum_analysis', {})
        stereo = report.get('stereo_dynamics', {})
        rank = report.get('ranking', {})
        tier_info = rank.get('tier_info', {})
        gain = report.get('gain_recommendation', {})
        doc_ev = report.get('documentary_evidence', {})
        identity = report.get('identity', {})
        embedded = report.get('embedded_tags', {})
        sidecar = report.get('sidecar_metadata', {})
        quality = report.get('quality_estimate', {})
        era_info = report.get('era_detected', {})
        hist_ctx = report.get('historical_context', {})

        dr14_vals = dyn.get('dr14', [0]) or [0]
        dr14_avg = float(np.mean(dr14_vals)) if dr14_vals else 0.0
        mins, secs = divmod(md.get('duration', 0), 60)
        duration_str = f"{int(mins)}:{secs:06.3f}"

        hum50 = hum.get('50Hz', {})
        hum60 = hum.get('60Hz', {})

        # --- Guardar TXT ---
        try:
            lines = []
            lines.append("═" * 70)
            lines.append(f"  ANÁLISIS FORENSE SGM {VERSION_EVOLUTION}")
            lines.append(f"  Archivo : {md.get('filename', 'Desconocido')}")
            lines.append(f"  Fecha   : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            lines.append("═" * 70)
            lines.append("")

            lines.append("[A] METADATOS")
            lines.append("-" * 70)
            lines.append(f"  Sample Rate  : {md.get('sr', 'N/D')} Hz")
            lines.append(f"  Bit Depth    : {md.get('bits', 'N/D')}")
            lines.append(f"  Canales      : {md.get('channels', 'N/D')}")
            lines.append(f"  Duración     : {duration_str}")
            lines.append(f"  SHA-256      : {md.get('sha256', 'N/D')}")
            lines.append("")

            if embedded and not isinstance(embedded.get('status', None), str):
                lines.append("[A2] METADATOS EMBEBIDOS (Vorbis / ID3)")
                lines.append("-" * 70)
                for k, v in embedded.items():
                    lines.append(f"  {k:15s}: {v}")
                lines.append("")

            if sidecar:
                lines.append(f"[A2B] METADATOS LATERALES (SIDECAR JSON) - estado: {report.get('sidecar_info', {}).get('status', 'N/D')}")
                lines.append("-" * 70)
                for k, v in sidecar.items():
                    if isinstance(v, dict):
                        lines.append(f"  {k}:")
                        for kk, vv in v.items():
                            lines.append(f"    {kk}: {vv}")
                    else:
                        lines.append(f"  {k}: {v}")
                lines.append("")

            lines.append("[A3] CONTEXTO HISTÓRICO (ERA) [INFERENCIA CONTEXTUAL]")
            lines.append("-" * 70)
            lines.append(f"  Año de lanzamiento : {hist_ctx.get('release_year', 'N/D')}")
            lines.append(f"  Año original pista : {hist_ctx.get('original_track_year', 'N/D')}")
            lines.append(f"  Año de master      : {hist_ctx.get('mastering_year') if hist_ctx.get('mastering_year') is not None else 'N/D'}")
            lines.append(f"  Fuente año master  : {hist_ctx.get('mastering_year_source', 'N/D')}")
            lines.append(f"  Tipo de release    : {hist_ctx.get('release_type', 'UNKNOWN')}")
            lines.append(f"  Es compilación     : {'Sí' if hist_ctx.get('is_compilation') else 'No'}")
            lines.append(f"  Es remaster        : {'Sí' if hist_ctx.get('is_remaster') else 'No'}")
            lines.append(f"  Estado compilación : {hist_ctx.get('compilation_status', 'N/D')}")
            lines.append(f"  Estado remaster    : {hist_ctx.get('remaster_status', 'N/D')}")
            lines.append(f"  Fuente año release : {hist_ctx.get('release_year_source', 'N/D')}")
            if hist_ctx.get('year_discrepancies'):
                lines.append("  Discrepancia de años entre fuentes:")
                for d in hist_ctx.get('year_discrepancies', []):
                    lines.append(f"     - {d.get('valor')} ({d.get('fuente')})")
            lines.append(f"  Era lanzamiento    : {hist_ctx.get('release_era', 'UNKNOWN')}")
            lines.append(f"  Era pista original : {hist_ctx.get('original_track_era', 'UNKNOWN')}")
            lines.append(f"  Era sónica         : {hist_ctx.get('sonic_era', 'UNKNOWN')}")
            lines.append(f"  Carácter sónico    : {hist_ctx.get('sonic_character', 'UNKNOWN')}")
            lines.append(f"  Consistencia hist. : {hist_ctx.get('historical_consistency', 'UNKNOWN')}")
            lines.append("")

            lines.append("[B1] DC OFFSET")
            lines.append("-" * 70)
            for ch_name, ch_data in integ.items():
                dc_db = ch_data.get('dc_offset_db', 0)
                status_dc = "✓ OK" if dc_db < -80 else "⚠ ALTO"
                lines.append(f"  {ch_name}  →  {dc_db:.2f} dB  │  {status_dc}")
            lines.append("")

            lines.append("[B2] CLIPPING & TRUE PEAK")
            lines.append("-" * 70)
            for ch_name, ch_data in integ.items():
                clip_count = ch_data.get('consecutive_clipped_samples', 0)
                tp_db = ch_data.get('true_peak_db', 0)
                status_clip = "ninguno" if clip_count == 0 else f"{clip_count} muestras"
                lines.append(f"  {ch_name}  →  {clip_count:7d} muestras clip │ TP: {tp_db:7.3f} dBTP │ {status_clip}")
            lines.append(f"  True Peak Máx: {report.get('true_peak_max', 0):.3f} dBTP")
            lines.append("")

            lines.append("[C] DYNAMIC RANGE (DR14 & Loudness)")
            lines.append("-" * 70)
            for i, val in enumerate(dr14_vals):
                lines.append(f"  Canal {i+1}  →  DR{val:.2f}")
            dr_label = "EXCELENTE" if dr14_avg >= 14 else "BUENO" if dr14_avg >= 10 else "BAJO"
            lines.append(f"  DR Global →  DR{dr14_avg:.0f}  │  {dr_label}")
            loud_val = dyn.get('loudness_lufs', 'N/D')
            loud_str = f"{loud_val:.2f} LUFS" if isinstance(loud_val, float) else str(loud_val)
            lines.append(f"  Loudness  : {loud_str}")
            trans = dyn.get('transients', {})
            if isinstance(trans, dict):
                lines.append(f"  Micro Crest Factor: {trans.get('avg_micro_crest', 0):.2f} (σ={trans.get('dynamic_stability_std', 0):.2f}) → {trans.get('transient_status', 'N/D')}")
            else:
                lines.append(f"  Micro Dinámica: {trans}")
            lines.append("")

            lines.append("[D] NOISE FLOOR & HUM")
            lines.append("-" * 70)
            lines.append(f"  Noise Level : {report.get('noise_floor_db', 0):.2f} dBFS (estimación P5)")
            lines.append(f"  Hum 50Hz    : {hum50.get('status', 'N/D')} (SNR: {hum50.get('snr', 0):.2f})")
            lines.append(f"  Hum 60Hz    : {hum60.get('status', 'N/D')} (SNR: {hum60.get('snr', 0):.2f})")
            lines.append("")

            lines.append("[E] DISTRIBUCIÓN DE ENERGÍA")
            lines.append("-" * 70)
            energy = spec.get('energy_distribution_percent', {})
            base_order = ["20-60Hz", "60-150Hz", "150-400Hz", "400Hz-2kHz", "2-5kHz", "5-12kHz"]
            for key in energy:
                if key not in base_order:
                    base_order.append(key)
            for band in base_order:
                if band in energy:
                    val = energy[band]
                    bar = self.get_bars(val, 20)
                    lines.append(f"  {band:12s}: {val:5.2f}%  {bar}")
            lines.append("")
            lines.append(f"  Centroide espectral: {spec.get('centroid', 0):.0f} Hz")
            lines.append(f"  Corte estimado     : {spec.get('estimated_lowpass_cutoff', 0)} Hz")
            lines.append("")

            lines.append("[F] ESTÉREO & DINÁMICA GLOBAL")
            lines.append("-" * 70)
            lines.append(f"  RMS Global   : {stereo.get('rms_global_db', 0):.2f} dBFS")
            lines.append(f"  Crest Factor : {stereo.get('crest_factor_db', 0):.2f} dB")
            lines.append(f"  Phase Corr   : {stereo.get('phase_correlation', 0):.2f}")
            lines.append(f"  Mid RMS      : {stereo.get('mid_rms_db', 0):.2f} dBFS")
            lines.append(f"  Side RMS     : {stereo.get('side_rms_db', 0):.2f} dBFS")
            lines.append(f"  Mid/Side Ratio: {stereo.get('mid_side_ratio_db', 0):.2f} dB")
            lines.append("")

            lines.append("[G] EVIDENCIA DOCUMENTAL")
            lines.append("-" * 70)
            lines.append(f"  Estado       : {doc_ev.get('status', 'NO_DOCUMENTATION_FOUND')}")
            lines.append(f"  Nivel        : {doc_ev.get('evidence_level', 'NONE')}")
            lines.append(f"  Archivos encontrados: {len(doc_ev.get('files_found', []))}")
            claims = doc_ev.get('claims', [])
            if claims:
                lines.append("  Afirmaciones extraídas:")
                for claim in claims[:10]:
                    lines.append(f"    - [{claim.get('evidence_type', 'N/D')}] {claim.get('claim', '')} (confianza: {claim.get('confidence', '')})")
            else:
                lines.append("  (Sin afirmaciones extraídas)")
            lines.append("")

            lines.append("[H] IDENTIDAD DE EDICIÓN")
            lines.append("-" * 70)
            lines.append(f"  Declarada  : {identity.get('declared', 'UNKNOWN')}")
            lines.append(f"  Inferida   : {identity.get('inferred', 'UNKNOWN')}")
            lines.append(f"  Confirmada : {identity.get('confirmed', 'UNKNOWN')}")
            lines.append(f"  Fuente     : {identity.get('source', 'NONE')}")
            lines.append(f"  Confianza  : {identity.get('confidence', 'N/D')}")
            if identity.get('edition'):
                lines.append(f"  Edición det.   : {identity.get('edition')} ({identity.get('edition_status', 'N/D')})")
            if identity.get('ripper'):
                lines.append(f"  Ripeador det.  : {identity.get('ripper')} ({identity.get('ripper_status', 'N/D')})")
            if identity.get('catalog_number'):
                lines.append(f"  Catálogo       : {identity.get('catalog_number')}")
            if identity.get('release_year'):
                lines.append(f"  Año release    : {identity.get('release_year')} ({identity.get('release_year_source', 'N/D')})")
            if identity.get('evidence_references'):
                lines.append(f"  Referencias    : {', '.join(identity.get('evidence_references', []))}")
            lines.append("")

            lines.append("[I] RANKING Y PROCEDENCIA DEL SCORE")
            lines.append("-" * 70)
            tech_score = rank.get('technical_score', 0)
            doc_score = rank.get('documentary_score', 0)
            final_score = rank.get('final_score', 0)
            lines.append(f"  Puntuación Técnica    : {tech_score:.1f}/100 (80% del peso)")
            lines.append(f"  Puntuación Documental : {doc_score:.1f}/100 (20% del peso)")
            lines.append(f"  Puntuación Final      : {final_score:.1f}/100")
            components = rank.get('components', {})
            tech_comp = components.get('technical_score', {})
            if tech_comp:
                det = tech_comp.get('details', {})
                lines.append("  Detalles técnicos:")
                lines.append(f"    True Peak >0.1      : {'Sí (-penalización)' if det.get('true_peak_excesivo') else 'No'}")
                lines.append(f"    Low-pass <16kHz     : {'Sí (-30)' if det.get('lowpass_suspected') else 'No'}")
                lines.append(f"    DR promedio <8      : {'Sí (-15)' if det.get('low_dr') else 'No'}")
                lines.append(f"    Hum detectado       : {'Sí (-10)' if det.get('hum_detected') else 'No'}")
            doc_comp = components.get('documentary_score', {})
            if doc_comp:
                det = doc_comp.get('details', {})
                lines.append(f"  Detalles documentales:")
                lines.append(f"    Estado              : {det.get('status', 'N/D')}")
                lines.append(f"    Nivel evidencia     : {det.get('evidence_level', 'N/D')}")
                rationale = det.get('scoring_note', '')
                if rationale:
                    lines.append(f"    Justificación       : {rationale}")
                ripper = det.get('ripper_detected')
                edition = det.get('edition_highlight_detected')
                if ripper:
                    lines.append(f"    Ripeador detectado  : {ripper} (Estado: {det.get('ripper_status', 'N/D')})")
                if edition:
                    lines.append(f"    Edición destacada   : {edition} (Estado: {det.get('edition_status', 'N/D')})")
                lines.append(f"    Base documental     : {det.get('base_score', 'N/D')}")
                lines.append(f"    Bono ripeador       : +{det.get('ripper_bonus', 0)}")
                lines.append(f"    Bono edición        : +{det.get('edition_bonus', 0)}")
                lines.append(f"    Sinergia SGM-SSS    : {'Sí' if det.get('sgm_sss_synergy') else 'No'}")
            lines.append("")

            if tier_info:
                lines.append("[I3] CLASIFICACIÓN DE TIER Y TECHO DE CALIFICACIÓN (SGM ENGINE)")
                lines.append("-" * 70)
                lines.append(f"  Tier Asignado       : {str(tier_info.get('detected_tier', 'STANDARD')).upper()}")
                lines.append(f"  Techo Máximo (Cap)  : {tier_info.get('max_allowed_score', 90)} pts")
                lines.append(f"  Puntaje Calculado   : {tier_info.get('final_calculated', final_score):.2f} pts")
                lines.append(f"  Recortado por Techo : {'SÍ (Limitado por reglas de Tier)' if tier_info.get('score_capped') else 'NO'}")
                lines.append(f"  Justificación Tier  : {tier_info.get('tier_reason', 'N/D')}")
                if tier_info.get('is_dcp'):
                    lines.append(f"  Plataforma Digital  : {tier_info.get('dcp_platform', 'Oficial')}")
                lines.append("")

            sgm_sig = report.get('sgm_sss_signal', {})
            if sgm_sig.get('activated'):
                lines.append("[I2] SEÑAL SGM-SSS [DOCUMENTACIÓN]")
                lines.append("-" * 70)
                lines.append("  Activada           : Sí")
                lines.append(f"  Ripeador élite     : {sgm_sig.get('ripper', 'N/D')}")
                lines.append(f"  Edición destacada  : {sgm_sig.get('edition', 'N/D')}")
                lines.append("  Alcance            : Relevancia documental; no altera el score técnico.")
                lines.append("")

            lines.append("[J] GANANCIA Y ESTADO NO DESTRUCTIVO")
            lines.append("-" * 70)
            lines.append(f"  Target True Peak      : {gain.get('target_true_peak_dbTP', -1.0):.1f} dBTP")
            lines.append(f"  Medido                : {gain.get('measured_true_peak_dbTP', 0):.3f} dBTP")
            suggested = gain.get('suggested_gain_db', 0.0)
            lines.append(f"  Ganancia sugerida     : {suggested:.2f} dB (informativa)")
            lines.append("  Aplicada por script   : NO (ANALYZER_ONLY)")
            lines.append(f"  Manual recomendado    : {gain.get('manual_tool', 'Wave Editor Pro')}")
            lines.append("")

            if quality:
                lines.append("[K] CALIDAD SONORA OBJETIVA ESTIMADA (PSICOACÚSTICA)")
                lines.append("-" * 70)
                lines.append(f"  Score Global      : {quality.get('score', 0):.1f}/100")
                lines.append(f"  Confianza         : {quality.get('confidence_score', 0):.1f}/100")
                lines.append(f"  Clasificación     : {quality.get('classification', 'N/D')}")
                genre_det = quality.get('genre_detected', {})
                lines.append(f"  Género detectado  : {genre_det.get('value', 'N/D')} (fuente: {genre_det.get('source', 'N/D')}, confianza: {genre_det.get('confidence', 'N/D')})")
                lines.append(f"  Perfil usado      : {quality.get('profile_used', 'N/D')} ({quality.get('profile_source', 'N/D')})")
                if era_info:
                    lines.append(f"  Contexto histórico: {era_info.get('era', 'UNKNOWN')} (fuente: {era_info.get('source', 'N/D')}, confianza: {era_info.get('confidence', 'N/D')})")
                comps = quality.get('components', {})
                lines.append("  Componentes:")
                lines.append(f"    Integridad de señal       : {comps.get('signal_integrity', 'N/D')}")
                lines.append(f"    Dinámica y master         : {comps.get('dynamics_and_master', 'N/D')}")
                lines.append(f"    Ruido y artefactos        : {comps.get('noise_and_artifacts', 'N/D')}")
                lines.append(f"    Respuesta espectral       : {comps.get('spectral_response', 'N/D')}")
                lines.append(f"    Imagen estéreo            : {comps.get('stereo_image', 'N/D')}")
                _ts = comps.get('temporal_stability')
                lines.append(f"    Estabilidad temporal      : {_ts if _ts is not None else 'N/D'}")
                penalties = quality.get('critical_penalties', [])
                if penalties:
                    lines.append("  Penalizaciones críticas:")
                    for pen in penalties:
                        lines.append(f"    - {pen}")
                else:
                    lines.append("  Penalizaciones críticas: (ninguna)")
                notes = quality.get('notes', '')
                if notes:
                    lines.append(f"  Notas: {notes}")
                lines.append("")

            lines.append("═" * 70)
            lines.append("  SGM ENGINEERING ORDERS (PRE-MVSEP)")
            lines.append("═" * 70)
            if suggested < 0:
                lines.append(f"  → GANANCIA: Reducir {abs(suggested):.2f} dB en {gain.get('manual_tool', 'Wave Editor Pro')}")
            else:
                lines.append("  → GANANCIA: ✅ ÓPTIMA. No se requiere ajuste.")
            lines.append("═" * 70)

            with open(self.output_dir / f"{base_name}.txt", 'w', encoding='utf-8') as f:
                f.write('\n'.join(lines))
        except Exception as e:
            print(f"[!] Error al generar TXT para {base_name}: {e}")

        # --- Guardar CSV ---
        try:
            with open(self.output_dir / f"{base_name}.csv", 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["Métrica", "Valor"])
                writer.writerow(["Archivo", md.get('filename', '')])
                writer.writerow(["SHA-256", md.get('sha256', '')])
                writer.writerow(["Sample Rate", md.get('sr', '')])
                writer.writerow(["Formato", md.get('bits', '')])
                writer.writerow(["Evidencia documental", doc_ev.get('status', '')])
                writer.writerow(["Nivel documental", doc_ev.get('evidence_level', '')])
                writer.writerow(["Justificación", rank.get('components', {}).get('documentary_score', {}).get('details', {}).get('scoring_note', '')])
                writer.writerow(["Ripeador detectado", rank.get('components', {}).get('documentary_score', {}).get('details', {}).get('ripper_detected', '')])
                writer.writerow(["Edición destacada", rank.get('components', {}).get('documentary_score', {}).get('details', {}).get('edition_highlight_detected', '')])
                ddet = rank.get('components', {}).get('documentary_score', {}).get('details', {})
                writer.writerow(["Base documental", ddet.get('base_score', '')])
                writer.writerow(["Bono ripeador", ddet.get('ripper_bonus', 0)])
                writer.writerow(["Bono edición", ddet.get('edition_bonus', 0)])
                writer.writerow(["Sinergia SGM-SSS", 'Sí' if ddet.get('sgm_sss_synergy') else 'No'])
                writer.writerow(["Estado ripper", ddet.get('ripper_status', '')])
                writer.writerow(["Estado edición", ddet.get('edition_status', '')])
                writer.writerow(["Tier Asignado", tier_info.get('detected_tier', 'STANDARD')])
                writer.writerow(["Techo Máximo Tier (pts)", tier_info.get('max_allowed_score', 90)])
                writer.writerow(["Puntaje Calculado", tier_info.get('final_calculated', final_score)])
                writer.writerow(["Puntaje Limitado por Techo", 'Sí' if tier_info.get('score_capped') else 'No'])
                writer.writerow(["Razón de Tier", tier_info.get('tier_reason', '')])
                writer.writerow(["Año lanzamiento", hist_ctx.get('release_year', '')])
                writer.writerow(["Año original pista", hist_ctx.get('original_track_year', '')])
                writer.writerow(["Año master", hist_ctx.get('mastering_year', '')])
                writer.writerow(["Fuente año master", hist_ctx.get('mastering_year_source', '')])
                writer.writerow(["Compilación", 'Sí' if hist_ctx.get('is_compilation') else 'No'])
                writer.writerow(["Remaster", 'Sí' if hist_ctx.get('is_remaster') else 'No'])
                writer.writerow(["Fuente año release", hist_ctx.get('release_year_source', '')])
                writer.writerow(["Quality Estimate", quality.get('score', '')])
                writer.writerow(["Confianza Est.", quality.get('confidence_score', '')])
                writer.writerow(["Perfil usado", quality.get('profile_used', '')])
                writer.writerow(["Género detectado", quality.get('genre_detected', {}).get('value', '')])
                writer.writerow(["Contexto histórico", era_info.get('era', 'UNKNOWN') if era_info else ''])
                for ch_name in integ:
                    ch_data = integ[ch_name]
                    writer.writerow([f"True Peak {ch_name} (dBTP)", f"{ch_data.get('true_peak_db', 0):.3f}"])
                    writer.writerow([f"DC Offset {ch_name} (dB)", f"{ch_data.get('dc_offset_db', 0):.2f}"])
                writer.writerow(["True Peak Máximo (dBTP)", f"{report.get('true_peak_max', 0):.3f}"])
                writer.writerow(["Centroide espectral (Hz)", f"{spec.get('centroid', 0):.1f}"])
                writer.writerow(["Corte estimado (Hz)", spec.get('estimated_lowpass_cutoff', 0)])
                writer.writerow(["DR14 canal(es)", ', '.join([f'{v:.2f}' for v in dr14_vals])])
                writer.writerow(["DR14 promedio (dB)", f"{dr14_avg:.2f}"])
                writer.writerow(["Loudness integrada (LUFS)", dyn.get('loudness_lufs', '')])
                writer.writerow(["RMS global (dBFS)", f"{stereo.get('rms_global_db', 0):.2f}"])
                writer.writerow(["Crest Factor (dB)", f"{stereo.get('crest_factor_db', 0):.2f}"])
                writer.writerow(["Phase Correlation", f"{stereo.get('phase_correlation', 0):.2f}"])
                writer.writerow(["Mid RMS (dBFS)", f"{stereo.get('mid_rms_db', 0):.2f}"])
                writer.writerow(["Side RMS (dBFS)", f"{stereo.get('side_rms_db', 0):.2f}"])
                writer.writerow(["Hum 50Hz", hum50.get('status', '')])
                writer.writerow(["Hum 60Hz", hum60.get('status', '')])
                writer.writerow(["Score Técnico", tech_score])
                writer.writerow(["Score Documental", doc_score])
                writer.writerow(["Score Final", final_score])
                writer.writerow(["Ganancia sugerida (dB)", gain.get('suggested_gain_db', '')])
        except Exception as e:
            print(f"[!] Error al generar CSV para {base_name}: {e}")

    # ------------------------------------------------------------------
    # C8: save_context_json — reporte compacto para selección MVSEP
    # ------------------------------------------------------------------
    def _build_context_dict(self, report: dict, base_name: str) -> dict:
        """
        Construye el diccionario reducido según el contrato context_output
        del JSON. Compatible 1:1 con el formato que genera inf_pre_mvsep.py.
        """
        md = report.get("metadata", {}) or {}
        spec = report.get("spectrum", {}) or {}
        dyn = report.get("dynamics", {}) or {}
        stereo = report.get("stereo_dynamics", {}) or {}
        hist = report.get("historical_context", {}) or {}
        qe = report.get("quality_estimate", {}) or {}
        integrity = report.get("integrity", {}) or {}
        gain_rec = report.get("gain_recommendation", {}) or {}
        embedded = report.get("embedded_tags", {}) or {}
        era_ctx = qe.get("era_context", {}) or report.get("era_detected", {}) or {}

        dr14 = dyn.get("dr14", []) or []
        dr14_avg = sum(dr14) / len(dr14) if dr14 else None

        transients = dyn.get("transients", {}) if isinstance(dyn.get("transients"), dict) else {}

        # DC offset: peor caso entre canales
        ch1_dc = (integrity.get("ch1", {}) or {}).get("dc_offset_db")
        ch2_dc = (integrity.get("ch2", {}) or {}).get("dc_offset_db")
        worst_dc = None
        if ch1_dc is not None and ch2_dc is not None:
            worst_dc = round(max(ch1_dc, ch2_dc), 2)
        elif ch1_dc is not None:
            worst_dc = round(ch1_dc, 2)

        clip_status = (integrity.get("ch1", {}) or {}).get("clipping_status", "UNKNOWN")

        # track_identity con la misma cascada que inf_pre_mvsep
        artist = (embedded.get("ARTIST") or "").strip() if isinstance(embedded, dict) else ""
        title = (embedded.get("TITLE") or md.get("filename", "")).strip() if isinstance(embedded, dict) else md.get("filename", "")
        genre = (embedded.get("GENRE") or "").strip() if isinstance(embedded, dict) else ""
        if not genre:
            genre = (qe.get("genre_detected", {}) or {}).get("value", "") or ""
        if not genre:
            for claim in (report.get("documentary_evidence", {}) or {}).get("claims", []):
                if claim.get("evidence_type") == "CUE_GENRE":
                    genre = claim.get("claim", "")
                    break
        genre = (genre or "").strip()

        def _round_or_none(v, ndigits=2):
            if isinstance(v, (int, float)):
                return round(v, ndigits)
            return None

        return {
            "audio_context": {
                "filename": md.get("filename", base_name),
                "sample_rate": md.get("sr"),
                "bit_depth": md.get("bits", "UNKNOWN"),
                "channels": md.get("channels"),
                "duration_sec": round(md.get("duration", 0.0), 2)
            },
            "track_identity": {
                "artist": artist,
                "title": title,
                "genre": genre
            },
            "signal_integrity": {
                "sample_peak_max_db": _round_or_none(report.get("sample_peak_max")),
                "true_peak_max_db": _round_or_none(report.get("true_peak_max")),
                "clipping_status": clip_status,
                "dc_offset_db": worst_dc
            },
            "spectral": {
                "centroid_hz": round(spec.get("centroid", 0.0), 2),
                "energy_distribution_percent": {
                    k: round(v, 2)
                    for k, v in (spec.get("energy_distribution_percent", {}) or {}).items()
                }
            },
            "dynamics": {
                "dr14_avg_db": round(dr14_avg, 2) if dr14_avg is not None else None,
                "loudness_lufs": _round_or_none(dyn.get("loudness_lufs")),
                "crest_factor_db": round(stereo.get("crest_factor_db", 0.0), 2),
                "avg_micro_crest": round(transients.get("avg_micro_crest", 0.0), 2),
                "dynamic_stability_std": round(transients.get("dynamic_stability_std", 0.0), 2),
                "transient_status": transients.get("transient_status", "UNKNOWN")
            },
            "stereo": {
                "phase_correlation": round(stereo.get("phase_correlation", 0.0), 3),
                "mid_side_ratio_db": round(stereo.get("mid_side_ratio_db", 0.0), 2),
                "mid_rms_db": _round_or_none(stereo.get("mid_rms_db")),
                "side_rms_db": _round_or_none(stereo.get("side_rms_db"))
            },
            "gain_staging": {
                "target_true_peak_dbTP": gain_rec.get("target_true_peak_dbTP"),
                "suggested_gain_db": gain_rec.get("suggested_gain_db"),
                "applied": gain_rec.get("applied", False)
            },
            "noise_floor_db": _round_or_none(report.get("noise_floor_db")),
            "sonic_character": hist.get("sonic_character", "UNKNOWN"),
            "era_context": era_ctx.get("era", "UNKNOWN")
        }

    def save_context_json(self, filename: str, report: dict) -> Optional[Path]:
        """
        C8: genera <output_dir>/context/<stem>.context.json. Devuelve la ruta
        escrita, o None si falló. Un fallo aquí NO aborta el análisis; el
        error se propaga al llamador (analyze_file) que lo registra como warning.
        """
        base_name = Path(filename).stem
        ctx_dir = self.output_dir / "context"
        ctx_dir.mkdir(parents=True, exist_ok=True)
        out_path = ctx_dir / f"{base_name}.context.json"
        context = self._build_context_dict(report, base_name)
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(context, f, indent=2, ensure_ascii=False)
        return out_path

    # ------------------------------------------------------------------
    # Procesamiento por Lotes y Catálogo
    # ------------------------------------------------------------------
    def process_all(self, recursive=False):
        if recursive:
            files_flac = list(self.target_path.glob('**/*.flac'))
            files_wav = list(self.target_path.glob('**/*.wav'))
            files_dsf = list(self.target_path.glob('**/*.dsf'))
            files = sorted(files_flac + files_wav + files_dsf, key=lambda x: x.name)
        else:
            files = sorted([f for f in self.target_path.glob('*') if f.suffix.lower() in ['.flac', '.wav', '.dsf']])

        if not files:
            print("[-] No hay archivos de audio (WAV/FLAC/DSF) válidos en la ruta especificada.")
            return

        print(f"[*] Se encontraron {len(files)} archivos para auditar:")
        for f in files:
            print(f"    {f.name}")

        self.output_dir.mkdir(exist_ok=True, parents=True)
        summary_data = []
        for f in files:
            res = self.analyze_file(f)
            if "ranking" in res:
                v = res['ranking']['final_score']
                tier = res['ranking'].get('tier_info', {}).get('detected_tier', 'STANDARD')
                summary_data.append([f.name, f"{v:.1f}", tier])
                print(f"[{v:5.1f} pts | {tier:10s}] {f.name}")
        if summary_data:
            with open(self.output_dir / "FOLDER_SUMMARY.csv", 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["Archivo", "Score Final", "Tier"])
                writer.writerows(summary_data)

    def process_catalog(self):
        subdirs_with_audio = []
        for subdir in sorted(self.target_path.iterdir()):
            if subdir.is_dir():
                audio_files = list(subdir.glob('*.flac')) + list(subdir.glob('*.wav')) + list(subdir.glob('*.dsf'))
                if audio_files:
                    subdirs_with_audio.append(subdir)

        if not subdirs_with_audio:
            print("[-] No se encontraron subcarpetas con archivos de audio.")
            return

        print(f"[*] Se procesarán {len(subdirs_with_audio)} carpetas de álbumes:")
        for idx, subdir in enumerate(subdirs_with_audio, 1):
            print(f"  {idx}. {subdir.name}")

        for idx, subdir in enumerate(subdirs_with_audio, 1):
            print(f"\n=== Procesando carpeta {idx}/{len(subdirs_with_audio)}: {subdir.name} ===")
            auditor = SGMAuditor(subdir, target_tp=self.target_tp, block_size=self.block_size)
            auditor.process_all(recursive=False)


# ============================================================
# FUNCIÓN PRINCIPAL (main) CON ARGPARSE
# ============================================================
def main():
    import argparse
    parser = argparse.ArgumentParser(description="SGM AUDITOR V37.1 (SGM-SSS TIER & DCP ROBUST)")
    parser.add_argument("mode", choices=['audit', 'compare', 'report'], help="Modo de operación")
    parser.add_argument("path", help="Ruta al archivo o carpeta a auditar")
    parser.add_argument("--target-tp", type=float, default=-1.0, help="True Peak objetivo en dBTP (defecto: -1.0)")
    parser.add_argument("--reference", help="Archivo de referencia para modo compare")
    parser.add_argument("--block-size", type=int, help="Tamaño de bloque para procesamiento por tramos")
    parser.add_argument("--recursive", action="store_true", help="Buscar recursivamente en subcarpetas")
    parser.add_argument("--profile-file", help="Ruta al archivo JSON de perfiles psicoacústicos")
    parser.add_argument("--no-context", action="store_true",
                        help="Desactiva la generación del reporte compacto context/<stem>.context.json")
    args = parser.parse_args()

    # C5: chequeo de dependencias opcionales con avisos accionables
    dep_warnings = _check_optional_dependencies()
    if dep_warnings:
        print("[!] Avisos de dependencias opcionales:")
        for w in dep_warnings:
            print(f"    - {w}")
        print("")

    path_obj = Path(args.path)
    if not path_obj.exists():
        print(f"ERROR: La ruta especificada '{args.path}' no existe.")
        sys.exit(1)

    profile_file = Path(args.profile_file) if args.profile_file else None

    def _run_audit(path_target: Path):
        auditor = SGMAuditor(path_target, target_tp=args.target_tp,
                             block_size=args.block_size, profile_file=profile_file)
        if args.no_context:
            # Sobrescribimos el generador para que sea no-op en esta sesión.
            auditor.save_context_json = lambda *a, **k: None
        return auditor

    if args.mode == 'audit':
        if path_obj.is_file():
            auditor = _run_audit(path_obj)
            auditor.analyze_file(path_obj)
        elif path_obj.is_dir():
            subdirs = [d for d in path_obj.iterdir() if d.is_dir()]
            audio_files = list(path_obj.glob('*.flac')) + list(path_obj.glob('*.wav')) + list(path_obj.glob('*.dsf'))
            if subdirs and not audio_files:
                auditor = _run_audit(path_obj)
                auditor.process_catalog()
            else:
                auditor = _run_audit(path_obj)
                auditor.process_all(recursive=args.recursive)

    elif args.mode == 'compare':
        if not args.reference:
            print("ERROR: El modo compare requiere el parámetro --reference <archivo>")
            sys.exit(1)
        ref_path, comp_path = Path(args.reference), Path(args.path)
        if not ref_path.is_file() or not comp_path.is_file():
            print("ERROR: Uno o ambos archivos de comparación no fueron encontrados.")
            sys.exit(1)
        try:
            ref_info_cmp = sf.info(ref_path)
            comp_info_cmp = sf.info(comp_path)
        except Exception as e:
            print(f"ERROR: No se pudo leer la información de los archivos: {e}")
            sys.exit(1)
        if ref_info_cmp.samplerate != comp_info_cmp.samplerate:
            print(f"ERROR COMPARE: Sample rates incompatibles "
                  f"({ref_info_cmp.samplerate} Hz vs {comp_info_cmp.samplerate} Hz). "
                  f"El null test no es matemáticamente válido con frecuencias de muestreo distintas.")
            sys.exit(1)
        if ref_info_cmp.channels != comp_info_cmp.channels:
            print(f"AVISO COMPARE: Canales distintos "
                  f"({ref_info_cmp.channels} vs {comp_info_cmp.channels}); "
                  f"la comparación se realizará sobre el canal izquierdo.")
        if ref_info_cmp.frames != comp_info_cmp.frames:
            print(f"AVISO COMPARE: Duraciones distintas "
                  f"({ref_info_cmp.frames} vs {comp_info_cmp.frames} muestras); "
                  f"se comparará el tramo común coincidente.")
        ref_data, _ = sf.read(ref_path, dtype='float32')
        if ref_data.ndim == 1:
            ref_data = ref_data.reshape(-1, 1)
        auditor = _run_audit(comp_path)
        auditor.analyze_file(comp_path, is_comparison=True, ref_data=ref_data)

    elif args.mode == 'report':
        if path_obj.is_dir():
            subdirs = [d for d in path_obj.iterdir() if d.is_dir()]
            audio_files = list(path_obj.glob('*.flac')) + list(path_obj.glob('*.wav')) + list(path_obj.glob('*.dsf'))
            if subdirs and not audio_files:
                auditor = _run_audit(path_obj)
                auditor.process_catalog()
            else:
                auditor = _run_audit(path_obj)
                auditor.process_all(recursive=args.recursive)
        else:
            print("ERROR: El modo report requiere como objetivo una carpeta.")
            sys.exit(1)

    print(f"\n[✓] Auditoría SGM finalizada con éxito.")


if __name__ == "__main__":
    main()
