"""End-to-end English transcription test using the application's real pipeline."""

from __future__ import annotations

import dataclasses
import json
import resource
import subprocess
import sys
import tempfile
import time
import traceback
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


EXPECTED_TEXT = (
    "The quick brown fox jumps over the lazy dog while the train arrives on time."
)
LIBRISPEECH_ROWS_URL = (
    "https://datasets-server.huggingface.co/rows?"
    "dataset=openslr%2Flibrispeech_asr&config=clean&split=test&offset=0&length=1"
)


def normalize(text: str) -> list[str]:
    return "".join(ch.lower() if ch.isalnum() else " " for ch in text).split()


def word_error_rate(expected: str, actual: str) -> float:
    reference = normalize(expected)
    hypothesis = normalize(actual)
    matrix = [[0] * (len(hypothesis) + 1) for _ in range(len(reference) + 1)]
    for row in range(len(reference) + 1):
        matrix[row][0] = row
    for column in range(len(hypothesis) + 1):
        matrix[0][column] = column
    for row in range(1, len(reference) + 1):
        for column in range(1, len(hypothesis) + 1):
            substitution = matrix[row - 1][column - 1]
            if reference[row - 1] != hypothesis[column - 1]:
                substitution += 1
            matrix[row][column] = min(
                matrix[row - 1][column] + 1,
                matrix[row][column - 1] + 1,
                substitution,
            )
    return matrix[-1][-1] / len(reference) if reference else 0.0


def run_tts(output: Path) -> None:
    subprocess.run(
        [
            "espeak-ng",
            "-v",
            "en-us",
            "-s",
            "155",
            "-w",
            str(output),
            EXPECTED_TEXT,
        ],
        check=True,
        capture_output=True,
        text=True,
    )


def make_mp4(wav_path: Path, mp4_path: Path) -> None:
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(wav_path),
            "-c:a",
            "aac",
            "-b:a",
            "96k",
            str(mp4_path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )


def make_wav(source: Path, wav_path: Path) -> None:
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(source),
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "pcm_s16le",
            str(wav_path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )


def fetch_human_sample(output: Path) -> str:
    with urllib.request.urlopen(LIBRISPEECH_ROWS_URL, timeout=30) as response:
        row = json.load(response)["rows"][0]["row"]
    audio_url = row["audio"][0]["src"]
    urllib.request.urlretrieve(audio_url, output)
    return str(row["text"]).strip()


def transcribe(manager, wav_path: Path) -> tuple[str, float, dict]:
    started = time.perf_counter()
    with manager.using_model(
        "en",
        lambda _progress, message: print(f"MODEL: {message}", flush=True),
        model_id="real-test-base-en",
    ) as session:
        segments, info = session.transcribe(str(wav_path), language="en")
        text = " ".join(segment.text.strip() for segment in segments).strip()
    elapsed = time.perf_counter() - started
    return text, elapsed, {
        "language": info.language,
        "language_probability": info.language_probability,
    }


def main() -> int:
    results = {
        "python": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "model": "Systran/faster-whisper-base.en",
        "expected_text": EXPECTED_TEXT,
        "samples": [],
        "errors": [],
    }
    started = time.perf_counter()
    manager = None

    try:
        from core.audio_processor import converted_audio
        from core.model_manager import ModelManager

        manager = ModelManager()
        base = next(
            spec
            for spec in manager.registry.list_models("en")
            if spec.backend == "faster_whisper"
        )
        spec = dataclasses.replace(
            base,
            id="real-test-base-en",
            display_name="Systran Faster Whisper Base English",
            repo_id="Systran/faster-whisper-base.en",
            revision=None,
            local_dir="real-test-base.en",
            backend_options={"vad_filter": False},
        )
        manager.registry.get_for_language = lambda *_args, **_kwargs: spec

        backend = manager.backends.get(spec.backend)
        backend.validate_model = lambda directory, _spec: (
            (Path(directory) / "model.bin").is_file()
            and (Path(directory) / "config.json").is_file()
            and (Path(directory) / "tokenizer.json").is_file()
        )

        with tempfile.TemporaryDirectory(prefix="btp-real-test-") as folder:
            folder_path = Path(folder)
            source_wav = folder_path / "tts.wav"
            source_mp4 = folder_path / "tts.mp4"
            human_flac = folder_path / "librispeech-human.flac"
            human_wav = folder_path / "librispeech-human.wav"
            run_tts(source_wav)
            make_mp4(source_wav, source_mp4)
            human_expected = fetch_human_sample(human_flac)
            make_wav(human_flac, human_wav)

            samples = (
                ("tts-wav", source_wav, EXPECTED_TEXT),
                ("tts-mp4", source_mp4, EXPECTED_TEXT),
                ("librispeech-human", human_wav, human_expected),
            )
            for name, source, expected in samples:
                try:
                    with converted_audio(source) as wav_path:
                        actual, elapsed, info = transcribe(manager, wav_path)
                    results["samples"].append(
                        {
                            "name": name,
                            "expected": expected,
                            "actual": actual,
                            "word_error_rate": word_error_rate(expected, actual),
                            "time_seconds": elapsed,
                            "duration_seconds": subprocess.run(
                                [
                                    "ffprobe",
                                    "-v",
                                    "error",
                                    "-show_entries",
                                    "format=duration",
                                    "-of",
                                    "default=noprint_wrappers=1:nokey=1",
                                    str(source),
                                ],
                                capture_output=True,
                                text=True,
                                check=True,
                            ).stdout.strip(),
                            "transcription_info": info,
                        }
                    )
                except BaseException as exc:
                    results["errors"].append(
                        {"sample": name, "type": type(exc).__name__, "message": str(exc),
                         "traceback": traceback.format_exc()}
                    )

        results["elapsed_seconds"] = time.perf_counter() - started
        results["peak_ram_mib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
        print(json.dumps(results, indent=2, ensure_ascii=False))
        return 0 if results["samples"] and not results["errors"] else 1
    except BaseException as exc:
        results["errors"].append(
            {"sample": "setup", "type": type(exc).__name__, "message": str(exc),
             "traceback": traceback.format_exc()}
        )
        results["elapsed_seconds"] = time.perf_counter() - started
        results["peak_ram_mib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
        print(json.dumps(results, indent=2, ensure_ascii=False))
        return 1
    finally:
        if manager is not None:
            manager.unload()


if __name__ == "__main__":
    raise SystemExit(main())
