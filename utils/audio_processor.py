
import os
import shutil
import yt_dlp

from pydub import AudioSegment


# Download directory
DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)


# Check required dependencies
def check_dependencies():

    quickjs_path = shutil.which("qjs")
    ffmpeg_path = shutil.which("ffmpeg")

    if not quickjs_path:
        raise RuntimeError(
            "QuickJS is not installed or not available in PATH."
        )

    if not ffmpeg_path:
        raise RuntimeError(
            "FFmpeg is not installed or not available in PATH."
        )

    return quickjs_path, ffmpeg_path


# Download YouTube audio
def download_youtube_audio(url: str) -> str:

    quickjs_path, ffmpeg_path = check_dependencies()

    output_path = os.path.join(
        DOWNLOAD_DIR,
        "%(id)s.%(ext)s"
    )

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": output_path,

        # Enable QuickJS JavaScript runtime
        "js_runtimes": {
            "quickjs": {
                "path": quickjs_path
            }
        },

        # Use FFmpeg
        "ffmpeg_location": ffmpeg_path,

        # Extract audio as WAV
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "wav",
            }
        ],

        "noplaylist": True,
        "quiet": True,
        "no_warnings": False,

        # Retry settings
        "retries": 5,
        "fragment_retries": 5,
        "extractor_retries": 3,
        "socket_timeout": 30,
    }

    try:

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)

        filename = os.path.join(
            DOWNLOAD_DIR,
            f"{info['id']}.wav"
        )

        if not os.path.exists(filename):
            raise FileNotFoundError(
                f"Downloaded WAV file not found: {filename}"
            )

        return filename

    except Exception as e:

        raise RuntimeError(
            f"YouTube audio download failed: {str(e)}"
        ) from e


# Convert local audio/video file to WAV
def convert_to_wav(input_path: str) -> str:

    if not os.path.exists(input_path):
        raise FileNotFoundError(
            f"Input file not found: {input_path}"
        )

    output_path = (
        os.path.splitext(input_path)[0] + "_converted.wav"
    )

    audio = AudioSegment.from_file(input_path)

    audio = (
        audio
        .set_channels(1)
        .set_frame_rate(16000)
    )

    audio.export(output_path, format="wav")

    return output_path


# Split audio into smaller chunks
def chunk_audio(
    wav_path: str,
    chunk_minutes: int = 10
) -> list:

    if chunk_minutes <= 0:
        raise ValueError(
            "chunk_minutes must be greater than zero."
        )

    if not os.path.exists(wav_path):
        raise FileNotFoundError(
            f"WAV file not found: {wav_path}"
        )

    audio = AudioSegment.from_wav(wav_path)

    chunk_ms = chunk_minutes * 60 * 1000

    chunks = []

    for i, start in enumerate(
        range(0, len(audio), chunk_ms)
    ):

        chunk = audio[start:start + chunk_ms]

        chunk_path = (
            f"{os.path.splitext(wav_path)[0]}_chunk_{i}.wav"
        )

        chunk.export(chunk_path, format="wav")

        chunks.append(chunk_path)

    return chunks


# Main processing function
def process_input(source: str) -> list:

    if source.startswith(("http://", "https://")):

        print("Detected YouTube URL. Downloading audio...")

        wav_path = download_youtube_audio(source)

    else:

        print("Detected local file. Converting to WAV...")

        wav_path = convert_to_wav(source)

    print("Chunking audio...")

    chunks = chunk_audio(wav_path)

    print(
        f"Audio ready — {len(chunks)} chunk(s) created."
    )

    return chunks
