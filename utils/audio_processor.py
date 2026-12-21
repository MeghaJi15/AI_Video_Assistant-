
import os
import shutil
import subprocess
import glob
import yt_dlp


# Download directory
DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)


# Check dependencies
def check_dependencies(require_js_runtime=False):

    ffmpeg_path = shutil.which("ffmpeg")

    if not ffmpeg_path:
        raise RuntimeError(
            "FFmpeg is not installed or not available in PATH."
        )

    quickjs_path = None

    if require_js_runtime:
        quickjs_path = shutil.which("qjs")

        if not quickjs_path:
            raise RuntimeError(
                "QuickJS (qjs) is not installed or not available in PATH. "
                "Check your packages.txt configuration."
            )

    return quickjs_path, ffmpeg_path


# Download YouTube audio
def download_youtube_audio(url: str) -> str:

    quickjs_path, ffmpeg_path = check_dependencies(
        require_js_runtime=True
    )

    output_path = os.path.join(
        DOWNLOAD_DIR,
        "%(id)s.%(ext)s"
    )

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": output_path,

        # JavaScript runtime for YouTube extraction
        "js_runtimes": {
            "quickjs": {
                "path": quickjs_path
            }
        },

        # FFmpeg configuration
        "ffmpeg_location": ffmpeg_path,

        # Extract audio as WAV
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "wav",
                "preferredquality": "192",
            }
        ],

        "noplaylist": True,
        "quiet": False,
        "no_warnings": False,

        # Retry settings
        "retries": 5,
        "fragment_retries": 5,
        "extractor_retries": 3,
        "file_access_retries": 3,
        "socket_timeout": 30,

        # Avoid reusing incomplete downloads
        "continuedl": True,
        "overwrites": True,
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


# Convert local audio/video file to WAV using FFmpeg
def convert_to_wav(input_path: str) -> str:

    if not os.path.exists(input_path):
        raise FileNotFoundError(
            f"Input file not found: {input_path}"
        )

    _, ffmpeg_path = check_dependencies()

    output_path = (
        os.path.splitext(input_path)[0] + "_converted.wav"
    )

    command = [
        ffmpeg_path,
        "-y",
        "-i", input_path,
        "-vn",
        "-ac", "1",
        "-ar", "16000",
        "-c:a", "pcm_s16le",
        output_path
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
            f"Audio conversion failed: {e.stderr}"
        ) from e

    return output_path


# Split audio into smaller chunks using FFmpeg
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

    _, ffmpeg_path = check_dependencies()

    chunk_seconds = chunk_minutes * 60

    base_path = os.path.splitext(wav_path)[0]

    output_pattern = (
        f"{base_path}_chunk_%03d.wav"
    )

    # Remove previous chunks for this audio file
    for old_file in glob.glob(
        f"{base_path}_chunk_*.wav"
    ):
        os.remove(old_file)

    command = [
        ffmpeg_path,
        "-y",
        "-i", wav_path,
        "-f", "segment",
        "-segment_time", str(chunk_seconds),
        "-reset_timestamps", "1",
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
            f"Audio chunking failed: {e.stderr}"
        ) from e

    chunks = sorted(
        glob.glob(f"{base_path}_chunk_*.wav")
    )

    if not chunks:
        raise RuntimeError(
            "No audio chunks were generated."
        )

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
