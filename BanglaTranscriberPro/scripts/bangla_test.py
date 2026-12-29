"""Test the catalog's Bangla model against FLEURS bn_in recordings."""

from __future__ import annotations

import json
import resource
import subprocess
import sys
import time
import traceback
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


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


def read_expected(tsv_path: Path) -> dict[str, str]:
    expected: dict[str, str] = {}
    with tsv_path.open(encoding="utf-8") as stream:
        for line in stream:
            fields = line.rstrip("\n").split("\t")
            if len(fields) >= 3:
                expected[fields[1]] = fields[2].strip()
    return expected


def main() -> int:
    if len(sys.argv) != 3:
        print(f"Usage: {sys.argv[0]} <fleurs-test.tsv> <recording-directory>", file=sys.stderr)
        return 2

    tsv_path = Path(sys.argv[1]).resolve()
    recording_dir = Path(sys.argv[2]).resolve()
    expected_by_file = read_expected(tsv_path)
    started = time.perf_counter()
    results = {
        "python": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "model": "OmiKhan/bangla-asr-whisper-medium-ct2",
        "catalog_model_id": "bangla-whisper-large-v3-turbo-ct2",
        "dataset": "google/fleurs bn_in test",
        "samples": [],
        "errors": [],
    }
    manager = None

    try:
        from core.audio_processor import converted_audio
        from core.model_manager import ModelManager

        manager = ModelManager()
        spec = manager.registry.get_for_language("bn")
        results["catalog_model_id"] = spec.id
        results["model"] = spec.repo_id
        results["backend_options"] = spec.backend_options
        results["initial_prompt"] = spec.initial_prompt
        results["device"] = spec.device
        results["compute_type"] = spec.compute_type

        wav_files = sorted(recording_dir.glob("*.wav"))
        if not wav_files:
            raise RuntimeError(f"No WAV recordings found in {recording_dir}")

        for wav_path in wav_files:
            try:
                expected = expected_by_file[wav_path.name]
                sample_started = time.perf_counter()
                with converted_audio(wav_path) as converted:
                    with manager.using_model(
                        "bn",
                        lambda _progress, message: print(f"MODEL: {message}", flush=True),
                        model_id=spec.id,
                    ) as session:
                        segments, info = session.transcribe(str(converted), language="bn")
                        actual = " ".join(segment.text.strip() for segment in segments).strip()
                elapsed = time.perf_counter() - sample_started
                duration = subprocess.run(
                    [
                        "ffprobe",
                        "-v",
                        "error",
                        "-show_entries",
                        "format=duration",
                        "-of",
                        "default=noprint_wrappers=1:nokey=1",
                        str(wav_path),
                    ],
                    capture_output=True,
                    text=True,
                    check=True,
                ).stdout.strip()
                results["samples"].append(
                    {
                        "name": wav_path.name,
                        "expected": expected,
                        "actual": actual,
                        "word_error_rate": word_error_rate(expected, actual),
                        "time_seconds": elapsed,
                        "duration_seconds": duration,
                        "transcription_info": {
                            "language": info.language,
                            "language_probability": info.language_probability,
                        },
                    }
                )
            except BaseException as exc:
                results["errors"].append(
                    {
                        "sample": wav_path.name,
                        "type": type(exc).__name__,
                        "message": str(exc),
                        "traceback": traceback.format_exc(),
                    }
                )

        results["elapsed_seconds"] = time.perf_counter() - started
        results["peak_ram_mib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
        print(json.dumps(results, indent=2, ensure_ascii=False))
        return 0 if results["samples"] and not results["errors"] else 1
    except BaseException as exc:
        results["errors"].append(
            {
                "sample": "setup",
                "type": type(exc).__name__,
                "message": str(exc),
                "traceback": traceback.format_exc(),
            }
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
