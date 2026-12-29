# English transcription pipeline test report

## Scope

- Python: 3.11.18
- FFmpeg: 6.1.1
- Text-to-speech: eSpeak NG 1.51.1
- Model: `Systran/faster-whisper-base.en`
- Test script: `scripts/real_test.py`
- Only the small English model was tested. No Bangla or large model was downloaded.
- Application code was not changed.
- No audio or model files were committed.

## Results

| Sample | Expected text | Actual text | WER | Time |
|---|---|---|---:|---:|
| TTS WAV | `The quick brown fox jumps over the lazy dog while the train arrives on time.` | `The quick brown fox jumps over the lazy dog while the train arrives on time.` | 0.0 | 3.133 s |
| TTS MP4 | `The quick brown fox jumps over the lazy dog while the train arrives on time.` | `The quick brown fox jumps over the lazy dog while the train arrives on time.` | 0.0 | 2.741 s |
| LibriSpeech human recording | `CONCORD RETURNED TO ITS PLACE AMIDST THE TENTS` | `Concorde returned to its place amidst the tents.` | 0.125 | 1.669 s |

- Human recording duration: 3.505 s
- TTS WAV duration: 5.124 s
- TTS MP4 duration: 5.124 s
- Total test time: 9.474 s
- Peak process RAM: 336.039 MiB
- Final run errors: none

The human sample came from the public OpenSLR LibriSpeech test split through the Hugging Face datasets server.

## Validation workaround

The repository has no `preprocessor_config.json`, so the test locally overrides the faster-whisper backend validator, matching the pattern in `core/smoke_test.py`. The test-only validator checks:

- `model.bin`
- `config.json`
- `tokenizer.json`

## Intermediate failures encountered and resolved

The initial script execution failed because the script directory was not on `sys.path`:

```text
ModuleNotFoundError: No module named 'core'
```

The test was corrected to add the repository root to `sys.path`.

The public LibriSpeech source was initially supplied as FLAC, which the application's supported-file validation rejects:

```text
core.audio_processor.AudioProcessingError: Unsupported file type '.flac'. Supported: .m4a, .mkv, .mov, .mp3, .mp4, .ogg, .wav
```

The test harness converts the public FLAC sample to WAV with FFmpeg before passing it through the application's own `converted_audio` pipeline.

## Final status

The final test completed with all three samples transcribed and no final-run errors.
