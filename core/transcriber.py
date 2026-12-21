
import whisper
import os
import requests
import shutil
import subprocess
import tempfile
import glob


# Sarvam's sync STT-translate API accepts audio up to 30 seconds.
# We split audio into 25-second pieces for safety.
SARVAM_PIECE_SECONDS = 25

WHISPER_MODEL = os.getenv("WHISPER_MODEL", "small")

SARVAM_API_KEY = os.getenv("SARVAM_API_KEY")
SARVAM_STT_TRANSLATE_URL = "https://api.sarvam.ai/speech-to-text-translate"
SARVAM_MODEL = os.getenv("SARVAM_STT_MODEL", "saaras:v2.5")

_model = None


def load_model():
    global _model

    if _model is None:
        print(f"Loading Whisper model: {WHISPER_MODEL} ...")
        _model = whisper.load_model(WHISPER_MODEL)
        print("Whisper model loaded.")

    return _model


def transcribe_chunk_whisper(chunk_path: str) -> str:
    model = load_model()
    result = model.transcribe(chunk_path, task="transcribe")
    return result["text"]


def split_audio_for_sarvam(chunk_path: str, output_dir: str) -> list:
    """
    Split audio into 25-second WAV files using FFmpeg.
    This replaces Pydub and works without Python's audioop module.
    """

    ffmpeg_path = shutil.which("ffmpeg")

    if not ffmpeg_path:
        raise RuntimeError(
            "FFmpeg is not installed. Add ffmpeg to packages.txt "
            "and redeploy your Streamlit app."
        )

    output_pattern = os.path.join(output_dir, "piece_%03d.wav")

    command = [
        ffmpeg_path,
        "-y",
        "-i", chunk_path,
        "-map", "0:a:0",
        "-f", "segment",
        "-segment_time", str(SARVAM_PIECE_SECONDS),
        "-reset_timestamps", "1",
        "-ac", "1",
        "-ar", "16000",
        "-c:a", "pcm_s16le",
        output_pattern
    ]

    try:
        subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True
        )
    except subprocess.CalledProcessError as e:
        raise RuntimeError(
            f"FFmpeg audio splitting failed: {e.stderr}"
        )

    pieces = sorted(glob.glob(os.path.join(output_dir, "piece_*.wav")))

    if not pieces:
        raise RuntimeError("FFmpeg could not create audio pieces.")

    return pieces


def _send_to_sarvam(piece_path: str) -> str:
    """Send one WAV file (maximum 25 seconds) to Sarvam."""

    if not SARVAM_API_KEY:
        raise RuntimeError("SARVAM_API_KEY is not set in environment / .env")

    headers = {
        "api-subscription-key": SARVAM_API_KEY
    }

    with open(piece_path, "rb") as f:
        files = {
            "file": (os.path.basename(piece_path), f, "audio/wav")
        }

        data = {
            "model": SARVAM_MODEL,
            "with_diarization": "false"
        }

        response = requests.post(
            SARVAM_STT_TRANSLATE_URL,
            headers=headers,
            files=files,
            data=data,
            timeout=120
        )

    if not response.ok:
        print(f"\nSarvam returned {response.status_code}")
        print(f"Response body: {response.text}\n")
        response.raise_for_status()

    return response.json().get("transcript", "")


def transcribe_chunk_sarvam(chunk_path: str) -> str:
    """
    Split a chunk into 25-second pieces using FFmpeg,
    send each piece to Sarvam, and combine the transcripts.
    """

    if not SARVAM_API_KEY:
        raise RuntimeError("SARVAM_API_KEY is not set in environment / .env")

    full_text = ""

    # Temporary directory is automatically deleted after processing.
    with tempfile.TemporaryDirectory(prefix="sarvam_audio_") as temp_dir:

        pieces = split_audio_for_sarvam(chunk_path, temp_dir)

        total_pieces = len(pieces)

        for i, piece_path in enumerate(pieces):

            print(f"  → Sarvam piece {i + 1}/{total_pieces} ...")

            transcript = _send_to_sarvam(piece_path)

            if transcript:
                full_text += transcript + " "

    return full_text.strip()


def transcribe_chunk(chunk_path: str, language: str = "english") -> str:
    """
    Route one chunk to Whisper or Sarvam depending on language.

    english  → Whisper
    hinglish → Sarvam (translates to English while transcribing)
    """

    if language.lower() == "hinglish":
        return transcribe_chunk_sarvam(chunk_path)

    return transcribe_chunk_whisper(chunk_path)


def transcribe_all(chunks: list, language: str = "english") -> str:

    full_transcript = ""

    engine = "Sarvam AI" if language.lower() == "hinglish" else "Whisper"

    print(f"Using {engine} for transcription.")

    for i, chunk in enumerate(chunks):

        print(f"Transcribing chunk {i + 1}/{len(chunks)}...")

        text = transcribe_chunk(chunk, language=language)

        full_transcript += text + " "

    print("Transcription complete.")

    return full_transcript.strip()
