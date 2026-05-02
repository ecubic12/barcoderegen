"""
Welsh Valley Voice Cloning & TTS App
Supports zero-shot voice cloning via Coqui XTTS v2.
"""

import os
import uuid
import json
import shutil
import logging
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, UploadFile, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from welsh_config import ACCENT_PROFILES, WELSH_PHRASES, get_accent_profile

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Welsh Valley Voice Cloning", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

AUDIO_DIR = Path("static/audio")
UPLOADS_DIR = Path("uploads")
VOICES_DIR = Path("voices")
VOICES_META = VOICES_DIR / "voices.json"

for d in [AUDIO_DIR, UPLOADS_DIR, VOICES_DIR]:
    d.mkdir(parents=True, exist_ok=True)

if not VOICES_META.exists():
    VOICES_META.write_text(json.dumps([]))

# TTS model (lazy-loaded on first use to avoid slow startup)
_tts_model = None

WELSH_ACCENT_PROMPT = (
    "Speak with a warm Welsh valleys accent — rhondda, merthyr, or aberdare style. "
    "The voice should have the characteristic lilt, elongated vowels, and musical cadence "
    "of the South Wales valleys."
)

PRESET_SPEAKERS = {
    "welsh_valley_default": {
        "description": "Default Welsh Valley synthesis (no cloning sample required)",
        "language": "en",
    }
}


def get_tts():
    global _tts_model
    if _tts_model is None:
        try:
            from TTS.api import TTS
            logger.info("Loading Coqui XTTS v2 model...")
            _tts_model = TTS("tts_models/multilingual/multi-dataset/xtts_v2", gpu=False)
            logger.info("XTTS v2 loaded successfully.")
        except ImportError:
            logger.warning("Coqui TTS not installed; using espeak-ng fallback.")
            _tts_model = "espeak_fallback"
        except Exception as e:
            logger.error(f"Failed to load XTTS v2: {e}. Falling back to espeak-ng.")
            _tts_model = "espeak_fallback"
    return _tts_model


# Language code → espeak-ng voice mapping
ESPEAK_VOICE_MAP = {
    "en":  "en-gb",   # British English — closest to Welsh valleys
    "cy":  "cy",      # Welsh (Cymraeg)
    "fr":  "fr",
    "de":  "de",
    "es":  "es",
    "it":  "it",
    "pt":  "pt",
    "pl":  "pl",
}


def synthesize_espeak_fallback(text: str, output_path: str, lang: str = "en") -> str:
    """Offline TTS via espeak-ng — British English voice, no voice cloning."""
    import subprocess
    voice = ESPEAK_VOICE_MAP.get(lang, "en-gb")
    # espeak-ng outputs WAV; -s 145 is a pleasant speaking rate
    result = subprocess.run(
        ["espeak-ng", "-v", voice, "-s", "145", "-w", output_path, text],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"espeak-ng failed: {result.stderr}")
    return output_path


def synthesize_xtts(
    text: str,
    output_path: str,
    speaker_wav: Optional[str] = None,
    language: str = "en",
) -> str:
    model = get_tts()
    if model == "espeak_fallback":
        return synthesize_espeak_fallback(text, output_path, lang=language)

    if speaker_wav and Path(speaker_wav).exists():
        model.tts_to_file(
            text=text,
            speaker_wav=speaker_wav,
            language=language,
            file_path=output_path,
        )
    else:
        # Use built-in speaker closest to Welsh English
        speakers = model.speakers if hasattr(model, "speakers") else []
        target = next(
            (s for s in speakers if "en" in s.lower()),
            speakers[0] if speakers else None,
        )
        kwargs = {"language": language, "file_path": output_path}
        if target:
            kwargs["speaker"] = target
        model.tts_to_file(text=text, **kwargs)
    return output_path


def load_voices():
    return json.loads(VOICES_META.read_text())


def save_voices(voices):
    VOICES_META.write_text(json.dumps(voices, indent=2))


# ─── Routes ──────────────────────────────────────────────────────────────────

@app.get("/")
async def index():
    return FileResponse("static/index.html")


@app.get("/api/voices")
async def list_voices():
    voices = load_voices()
    presets = [
        {"id": k, "name": v["description"], "is_preset": True, "has_sample": False}
        for k, v in PRESET_SPEAKERS.items()
    ]
    cloned = [
        {
            "id": v["id"],
            "name": v["name"],
            "is_preset": False,
            "has_sample": True,
            "created_at": v.get("created_at", ""),
        }
        for v in voices
    ]
    return {"voices": presets + cloned}


@app.post("/api/upload-voice")
async def upload_voice(
    name: str = Form(...),
    file: UploadFile = File(...),
):
    if not file.content_type.startswith("audio/"):
        raise HTTPException(400, "File must be an audio file (wav, mp3, etc.)")

    voice_id = str(uuid.uuid4())
    suffix = Path(file.filename).suffix or ".wav"
    sample_path = VOICES_DIR / f"{voice_id}{suffix}"

    with sample_path.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    voices = load_voices()
    voices.append(
        {
            "id": voice_id,
            "name": name,
            "sample_path": str(sample_path),
            "created_at": __import__("datetime").datetime.utcnow().isoformat(),
        }
    )
    save_voices(voices)
    return {"voice_id": voice_id, "name": name, "message": "Voice sample uploaded successfully"}


@app.delete("/api/voices/{voice_id}")
async def delete_voice(voice_id: str):
    voices = load_voices()
    voice = next((v for v in voices if v["id"] == voice_id), None)
    if not voice:
        raise HTTPException(404, "Voice not found")

    sample = Path(voice["sample_path"])
    if sample.exists():
        sample.unlink()

    save_voices([v for v in voices if v["id"] != voice_id])
    return {"message": "Voice deleted"}


@app.get("/api/accent-profiles")
async def accent_profiles():
    return {
        "profiles": [
            {"id": k, "name": v.name, "region": v.region, "description": v.description,
             "example_phrases": v.example_phrases}
            for k, v in ACCENT_PROFILES.items()
        ]
    }


@app.get("/api/welsh-phrases")
async def welsh_phrases():
    return {"phrases": [{"cy": cy, "en": en} for cy, en in WELSH_PHRASES]}


class SynthesizeRequest(BaseModel):
    text: str
    voice_id: Optional[str] = None
    language: str = "en"
    speed: float = 1.0
    accent_region: str = "rhondda"


@app.post("/api/synthesize")
async def synthesize(req: SynthesizeRequest):
    if not req.text.strip():
        raise HTTPException(400, "Text cannot be empty")
    if len(req.text) > 1000:
        raise HTTPException(400, "Text must be 1000 characters or fewer")

    speaker_wav = None
    if req.voice_id and req.voice_id != "welsh_valley_default":
        voices = load_voices()
        voice = next((v for v in voices if v["id"] == req.voice_id), None)
        if not voice:
            raise HTTPException(404, "Voice not found")
        speaker_wav = voice["sample_path"]

    output_filename = f"{uuid.uuid4()}.wav"
    output_path = str(AUDIO_DIR / output_filename)

    profile = get_accent_profile(req.accent_region)

    try:
        synthesize_xtts(
            text=req.text,
            output_path=output_path,
            speaker_wav=speaker_wav,
            language=req.language,
        )
    except Exception as e:
        logger.error(f"Synthesis failed: {e}")
        raise HTTPException(500, f"Synthesis failed: {str(e)}")

    return {
        "audio_url": f"/static/audio/{output_filename}",
        "filename": output_filename,
    }


@app.get("/static/audio/{filename}")
async def serve_audio(filename: str):
    path = AUDIO_DIR / filename
    if not path.exists():
        raise HTTPException(404, "Audio file not found")
    return FileResponse(str(path), media_type="audio/wav")


@app.get("/api/health")
async def health():
    return {"status": "ok", "model": "xtts_v2"}


app.mount("/static", StaticFiles(directory="static"), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
