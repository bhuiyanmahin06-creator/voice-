# Bangla transcription pipeline test report

## English rerun

`scripts/real_test.py` was rerun with `backend_options={"vad_filter": True}`.

| Sample | Expected text | Actual text | WER | Time |
|---|---|---|---:|---:|
| TTS WAV | `The quick brown fox jumps over the lazy dog while the train arrives on time.` | `The quick brown fox jumps over the lazy dog while the train arrives on time.` | 0.0 | 14.505 s |
| TTS MP4 | `The quick brown fox jumps over the lazy dog while the train arrives on time.` | `The quick brown fox jumps over the lazy dog while the train arrives on time.` | 0.0 | 1.662 s |
| LibriSpeech human recording | `CONCORD RETURNED TO ITS PLACE AMIDST THE TENTS` | `Concorde returned to its place amidst the tents.` | 0.125 | 1.599 s |

- English total test time: 28.732 s
- English peak process RAM: 346.758 MiB
- English final run errors: none

## Bangla FLEURS test

- Dataset: `google/fleurs`, config `bn_in`, split `test`
- Catalog model ID: `bangla-whisper-large-v3-turbo-ct2`
- Model: `OmiKhan/bangla-asr-whisper-medium-ct2`
- Backend: `faster_whisper`
- Device: `cpu`
- Compute type: `int8`
- Catalog backend options:
  - `vad_filter: true`
  - `vad_parameters.min_silence_duration_ms: 500`
  - `max_length: 880`
  - `condition_on_previous_text: false`
  - `without_timestamps: true`

| Recording | Expected text | Actual text | WER | Time |
|---|---|---|---:|---:|
| `14800211390305971029.wav` | `‌গুরুত্বপূর্ণ সামরিক এবং অসামরিক জোগান বিচ্ছিন্ন করার কৌশলটি সফল হয়েছে, যদিও গত দুই শতকে বিভিন্ন আন্তর্জাতিক চুক্তির মাধ্যমে আরোপিত হওয়া সাধারণভাবে গ্রহণযোগ্য আন্তর্জাতিক নিয়মকে এই অবরোধটি লঙ্ঘন করেছে।` | `গুরুত্বপূর্ণ সামরিক এবং অসামরিক যোগান বিচ্ছিন্ন করার কৌশলটি সফল হয়েছে যদিও গত দুই শতকে বিভিন্ন আন্তর্জাতিক চুক্তির মাধ্যমে আরোপিত হওয়া সাধারণভাবে গ্রহণযোগ্য আন্তর্জাতিক নিয়মকে এই অবরোধটি লঙ্ঘন করেছে।` | 0.065789 | 78.513 s |
| `14984351819814218721.wav` | `‌গুরুত্বপূর্ণ সামরিক এবং অসামরিক জোগান বিচ্ছিন্ন করার কৌশলটি সফল হয়েছে, যদিও গত দুই শতকে বিভিন্ন আন্তর্জাতিক চুক্তির মাধ্যমে আরোপিত হওয়া সাধারণভাবে গ্রহণযোগ্য আন্তর্জাতিক নিয়মকে এই অবরোধটি লঙ্ঘন করেছে।` | `গুরুত্বপূর্ণ সামরিক এবং অসামরিক যোগান বিচ্ছিন্ন করার কৌশলটি সফল হয়েছে যদিও গত দুই শতকে বিভিন্ন আন্তর্জাতিক চুক্তির মাধ্যমে আরোপিত হওয়া সাধারণভাবে গ্রহণযোগ্য আন্তর্জাতিক নিয়মকে এই অবরোধটি লঙ্ঘন করেছে।` | 0.065789 | 31.811 s |
| `16864748738778259386.wav` | `‌গুরুত্বপূর্ণ সামরিক এবং অসামরিক জোগান বিচ্ছিন্ন করার কৌশলটি সফল হয়েছে, যদিও গত দুই শতকে বিভিন্ন আন্তর্জাতিক চুক্তির মাধ্যমে আরোপিত হওয়া সাধারণভাবে গ্রহণযোগ্য আন্তর্জাতিক নিয়মকে এই অবরোধটি লঙ্ঘন করেছে।` | `গুরুত্বপূর্ণ সামরিক এবং অসামরিক যোগান বিচ্ছিন্ন করার কৌশলটি সফল হয়েছে যদিও গত দুই শতকে বিভিন্ন আন্তর্জাতিক চুক্তির মাধ্যমে আরোপিত হওয়া সাধারণভাবে গ্রহণযোগ্য আন্তর্জাতিক নিয়মকে এই অবরোধটি লঙ্ঘন করেছে।` | 0.065789 | 31.667 s |

- Bangla test total time: 142.746 s
- Bangla peak process RAM: 2290.609 MiB
- Bangla final run errors: none

The Bangla test used `ModelManager` with the model selected from the catalog for `bn`, without overriding the catalog model or backend settings.
