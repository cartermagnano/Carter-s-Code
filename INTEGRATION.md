# Integration Guide

This document describes how to integrate the meeting transcription system with UI applications and summarization services.

## Table of Contents

- [Python API (Recommended)](#python-api-recommended)
- [Command Line Interface](#command-line-interface)
- [Output Schema](#output-schema)
- [Error Handling](#error-handling)

## Python API (Recommended)

The `meeting_transcribe` module provides reusable functions that can be called from any Python application.

### Installation

The module is part of this repository. Import it directly:

```python
from meeting_transcribe import transcribe, enroll
from meeting_transcribe.validation import validate_audio_file, validate_speaker_count
```

### Transcription

```python
from meeting_transcribe import transcribe

# Basic transcription
output_file = transcribe(
    audio_path="/path/to/meeting.m4a",
    min_speakers=3,
    max_speakers=3,
    model="medium"
)

# With custom output directory
output_file = transcribe(
    audio_path="/path/to/meeting.m4a",
    min_speakers=3,
    max_speakers=3,
    output_dir="/path/to/output",
    model="medium"
)

# Auto-detect speaker count (less accurate)
output_file = transcribe(
    audio_path="/path/to/meeting.m4a",
    model="medium"
)
```

**Parameters:**
- `audio_path` (str, required): Path to audio file
- `min_speakers` (int, optional): Minimum number of speakers (1-10)
- `max_speakers` (int, optional): Maximum number of speakers (1-10)
- `output_dir` (str, optional): Directory to save output JSON (default: same as audio file)
- `enrolled_speakers_dir` (str, optional): Directory with enrolled speakers
- `model` (str, default: "medium"): Whisper model to use

**Returns:**
- `str`: Path to output JSON file

**Raises:**
- `ValueError`: If validation fails
- `RuntimeError`: If transcription fails

### Speaker Enrollment

```python
from meeting_transcribe import enroll

# Enroll a single speaker with one audio file
result = enroll(
    name="Alice",
    audio_paths=["/path/to/alice_init.m4a"]
)

# Enroll a speaker with multiple audio files (for better accuracy)
result = enroll(
    name="Bob",
    audio_paths=[
        "/path/to/bob_init1.m4a",
        "/path/to/bob_init2.m4a"
    ],
    out_dir="/path/to/enrollments"
)

print(f"Success: {result['success']}")
print(f"Enrolled files: {result['enrolled_files']}")
```

**Parameters:**
- `name` (str, required): Speaker name (alphanumeric, hyphens, underscores only)
- `audio_paths` (List[str], required): List of audio file paths
- `out_dir` (str, optional): Directory to save enrollment data

**Returns:**
- `Dict[str, Any]`: Dictionary with enrollment status:
  ```python
  {
      'success': bool,
      'speaker_name': str,
      'enrolled_files': List[str],
      'failed_files': List[Dict[str, Any]],
      'message': str
  }
  ```

**Raises:**
- `ValueError`: If validation fails
- `RuntimeError`: If enrollment fails

### Input Validation

```python
from meeting_transcribe.validation import (
    validate_audio_file,
    validate_speaker_count,
    validate_speaker_name
)

# Validate audio file
is_valid, error = validate_audio_file("/path/to/audio.m4a")
if not is_valid:
    print(f"Error: {error}")

# Validate speaker counts
is_valid, error = validate_speaker_count(3, 3)
if not is_valid:
    print(f"Error: {error}")

# Validate speaker name
is_valid, error = validate_speaker_name("Alice")
if not is_valid:
    print(f"Error: {error}")
```

## Command Line Interface

### Transcription

```bash
# Using the shell script (wraps main.py)
./transcribe.sh /path/to/meeting.m4a medium 3 3

# Using interactive script
python3 transcribe_interactive.py --cli
```

### Speaker Enrollment

```bash
# Using the shell script
./enroll_speakers.sh "Alice" /path/to/alice_init.m4a

# Using interactive script
python3 enroll_speakers_interactive.py --cli
```

### Fix Speaker Labels

```bash
python3 fix_speaker_labels.py transcription.json \
    --map SPEAKER_00 Alice \
    --map SPEAKER_01 Bob \
    --output corrected.json
```

## Output Schema

All transcription outputs follow a consistent JSON schema:

```json
{
  "schema_version": "1.0.0",
  "recording": {
    "file_path": "/path/to/audio.m4a",
    "duration_seconds": 3600.0,
    "sample_rate": 44100,
    "channels": 2,
    "format": "m4a"
  },
  "speakers": ["SPEAKER_00", "SPEAKER_01", "SPEAKER_02"],
  "segments": [
    {
      "start": 0.0,
      "end": 5.2,
      "speaker": "SPEAKER_00",
      "text": "Hello, welcome to the meeting.",
      "overlapping": false,
      "all_speakers": ["SPEAKER_00"],
      "confidence": 0.95,
      "words": [
        {
          "word": "Hello",
          "start": 0.0,
          "end": 0.5,
          "confidence": 0.98
        }
      ]
    }
  ],
  "overlaps": [
    {
      "start": 10.0,
      "end": 12.5,
      "speakers": ["SPEAKER_00", "SPEAKER_01"],
      "num_speakers": 2,
      "duration": 2.5
    }
  ],
  "overlap_count": 1
}
```

### Schema Fields

- `schema_version` (str): Schema version for compatibility checking
- `recording` (object, optional): Metadata about the source recording
- `speakers` (array): List of unique speaker IDs in the transcription
- `segments` (array): List of transcription segments
  - `start` (float): Start time in seconds
  - `end` (float): End time in seconds
  - `speaker` (str): Speaker ID for this segment
  - `text` (str): Transcribed text
  - `overlapping` (bool): Whether multiple speakers were active
  - `all_speakers` (array, optional): All speakers active during this segment
  - `confidence` (float, optional): Confidence score (0.0-1.0)
  - `words` (array, optional): Word-level timestamps
- `overlaps` (array, optional): List of overlapping speech periods
- `overlap_count` (int): Number of overlapping periods

## Error Handling

All functions use structured logging and raise exceptions with clear error messages.

### Logging

The module uses Python's `logging` module. Configure it in your application:

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

### Exception Types

- `ValueError`: Invalid input parameters
  - Example: Invalid file path, unsupported extension, invalid speaker count
- `RuntimeError`: Execution failures
  - Example: Transcription failed, enrollment failed, subprocess errors

### Example Error Handling

```python
from meeting_transcribe import transcribe
import logging

logging.basicConfig(level=logging.INFO)

try:
    output_file = transcribe(
        audio_path="/path/to/meeting.m4a",
        min_speakers=3,
        max_speakers=3
    )
    print(f"Success: {output_file}")
except ValueError as e:
    print(f"Validation error: {e}")
except RuntimeError as e:
    print(f"Transcription failed: {e}")
    # Error message includes command, stdout, and stderr
```

## Integration Examples

### UI Integration

```python
# In your UI backend (Flask/FastAPI/Django)
from meeting_transcribe import transcribe
from flask import Flask, request, jsonify

app = Flask(__name__)

@app.route('/api/transcribe', methods=['POST'])
def api_transcribe():
    data = request.json
    try:
        output_file = transcribe(
            audio_path=data['audio_path'],
            min_speakers=data.get('min_speakers'),
            max_speakers=data.get('max_speakers'),
            model=data.get('model', 'medium')
        )
        
        # Load and return transcription
        import json
        with open(output_file, 'r') as f:
            transcription = json.load(f)
        
        return jsonify({
            'success': True,
            'transcription': transcription
        })
    except (ValueError, RuntimeError) as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400
```

### Summarization Service Integration

```python
# In your summarization service
from meeting_transcribe import transcribe
import json

def summarize_meeting(audio_path: str, min_speakers: int, max_speakers: int):
    # Transcribe
    output_file = transcribe(
        audio_path=audio_path,
        min_speakers=min_speakers,
        max_speakers=max_speakers
    )
    
    # Load transcription
    with open(output_file, 'r') as f:
        transcription = json.load(f)
    
    # Extract text by speaker
    speaker_texts = {}
    for segment in transcription['segments']:
        speaker = segment['speaker']
        if speaker not in speaker_texts:
            speaker_texts[speaker] = []
        speaker_texts[speaker].append(segment['text'])
    
    # Generate summaries
    summaries = {}
    for speaker, texts in speaker_texts.items():
        full_text = ' '.join(texts)
        # Call your summarization model here
        summaries[speaker] = summarize(full_text)
    
    return summaries
```

## Testing

Run the test suite:

```bash
# Install pytest if not already installed
pip install pytest

# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_validation.py -v
pytest tests/test_fix_speaker_labels.py -v
```

## Supported Audio Formats

- `.m4a` (MPEG-4 Audio)
- `.mp3` (MPEG Audio Layer 3)
- `.wav` (Waveform Audio)
- `.mp4` (MPEG-4 Video/Audio)
- `.flac` (Free Lossless Audio Codec)
- `.aac` (Advanced Audio Coding)

## Notes

- Speaker counts must be between 1 and 10
- Providing `min_speakers` and `max_speakers` significantly improves accuracy (20-40% better)
- Enrolled speakers improve speaker label accuracy
- All file paths must be absolute or relative to the current working directory
- The system does not search for files - paths must be exact
