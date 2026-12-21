
import os
import shutil
import subprocess
import glob
import yt_dlp


DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)


def check_dependencies():
    ffmpeg_path = shutil.which("ffmpeg")

    if not ffmpeg_path:
        raise RuntimeError(
            "FFmpeg is not installed or not available in PATH."
        )

    return ffmpeg_path


def download_youtube_audio(url: str) -> str:
    ffmpeg_path = check_dependencies()
    quickjs_path = shutil.which("qjs")

    output_path = os.path.join(
        DOWNLOAD_DIR,
        "%(id)s.%(ext)s"
    )

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": output_path,
        "ffmpeg_location": ffmpeg_path,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "wav",
            }
        ],
        "noplaylist": True,
        "quiet": False,
        "no_warnings": False,
        "retries": 3,
        "fragment_retries": 3,
        "extractor_retries": 2,
        "socket_timeout": 30,
        "overwrites": True,
    }

    # Use QuickJS only if it is installed.
    if quickjs_path:
        ydl_opts["js_runtimes"] = {
            "quickjs": {
                "path": quickjs_path
            }
        }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

            video_id = info["id"]
            filename = os.path.join(
                DOWNLOAD_DIR,
                f"{video_id}.wav"
            )

            # Remove an old WAV so it cannot be mistaken
            # for a successful new download.
            if os.path.exists(filename):
                os.remove(filename)

            ydl.download([url])

        if not os.path.exists(filename):
            raise FileNotFoundError(
                f"Downloaded WAV file not found: {filename}"
            )

        return filename

    except Exception as e:
        error_message = str(e)

        if "403" in error_message or "Forbidden" in error_message:
            raise RuntimeError(
                "YouTube blocked the download request from the "
                "Streamlit Cloud server (HTTP 403). "
                "Try uploading the audio/video file directly instead."
            ) from e

        raise RuntimeError(
            f"YouTube audio download failed: {error_message}"
        ) from e


def convert_to_wav(input_path: str) -> str:
    if not os.path.exists(input_path):
        raise FileNotFoundError(
            f"Input file not found: {input_path}"
        )

    ffmpeg_path = check_dependencies()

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

    ffmpeg_path = check_dependencies()
    chunk_seconds = chunk_minutes * 60

    base_path = os.path.splitext(wav_path)[0]
    output_pattern = f"{base_path}_chunk_%03d.wav"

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


def process_input(source: str) -> list:
    if source.startswith(("http://", "https://")):
        print("Detected YouTube URL. Downloading audio...")
        wav_path = download_youtube_audio(source)
    else:
        print("Detected uploaded/local file. Converting to WAV...")
        wav_path = convert_to_wav(source)

    print("Chunking audio...")
    chunks = chunk_audio(wav_path)

    print(
        f"Audio ready — {len(chunks)} chunk(s) created."
    )

    return chunks
