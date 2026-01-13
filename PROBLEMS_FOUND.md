# Code Review: Problems Found

## 1. Unsafe Shell Usage

### transcribe.sh
- **Line 100**: Uses `eval $CMD` - dangerous, allows command injection
- **Line 82**: Builds command as string with quotes, but eval still risky
- **Missing**: `set -euo pipefail` for strict error handling
- **Lines 42-66**: Searches `~/Documents` with `find` - should fail fast instead of guessing paths
- **Lines 32-40**: Tries to auto-add extensions - should validate explicitly

### enroll_speakers.sh
- **Lines 58, 61, 64**: Discards stderr with `2>/dev/null` - hides errors
- **Lines 58, 61, 64**: Multiple command attempts without proper error handling
- **Missing**: `set -euo pipefail` for strict error handling
- **Missing**: Input validation for speaker name and audio file

## 2. Interactive-Only Behavior (No Reusable Core)

### transcribe_interactive.py
- **Lines 113-134, 167-188**: Calls `transcribe.sh` via subprocess - not reusable
- **Lines 19-42**: Hardcoded path searching logic
- **No reusable function**: All logic is in interactive functions

### enroll_speakers_interactive.py
- **Lines 184-213, 280-304**: Calls `enroll_speaker.py` via subprocess - not reusable
- **Lines 18-42, 43-62, 64-102**: Hardcoded path searching logic
- **No reusable function**: All logic is in interactive functions

## 3. Missing Input Validation

### transcribe.sh
- **Lines 19-20**: No validation that MIN_SPEAKERS/MAX_SPEAKERS are integers
- **No validation**: 1 <= min <= max <= 10
- **Lines 32-40**: Auto-adds extensions instead of validating
- **Lines 42-66**: Searches for files instead of failing with clear error

### transcribe_interactive.py
- **Lines 158-159**: No validation that min_speakers/max_speakers are integers
- **Line 146**: Checks `os.path.exists()` but no extension validation
- **No validation**: 1 <= min <= max <= 10

### enroll_speakers_interactive.py
- **Lines 139-146**: Validates num_speakers is int and >= 1, but no upper limit
- **Line 273**: Checks `os.path.exists()` but no extension validation
- **No validation**: Audio file format

## 4. Unstable Output Schema

### fix_speaker_labels.py
- **Lines 31-41**: Updates `segments[].speaker` and `all_speakers` but:
  - Doesn't update top-level `speakers` list if present
  - Doesn't validate schema before/after
  - No schema version tracking
- **No schema definition**: No documented output format

### Missing Schema Elements:
- No `schema_version` field
- No `recording` metadata (duration, file path, etc.)
- No consistent `overlap` flag structure
- No `words` array structure defined

## 5. Poor Error Handling

### transcribe.sh
- **Line 100**: `eval` failure doesn't show the actual command that failed
- **No stderr capture**: Errors from Python script may be lost

### transcribe_interactive.py
- **Line 131**: `print(f"Error during transcription: {e}")` - too generic
- **Line 185**: Same issue - doesn't show stderr or command
- **No structured logging**: Uses print statements

### enroll_speakers_interactive.py
- **Lines 199-207**: Shows stderr but doesn't log structured error info
- **No structured logging**: Uses print statements
- **Lines 296-300**: Shows errors but not in structured format

### enroll_speakers.sh
- **Lines 58, 61, 64**: Discards stderr - critical errors hidden
- **No error messages**: Just tries different patterns silently

## 6. Path Guessing Behavior

### transcribe.sh
- **Lines 42-66**: Searches `~/Documents` for files - should fail fast
- **Lines 30-40**: Tries to auto-add extensions - should validate explicitly

### transcribe_interactive.py
- **Lines 19-42**: Searches multiple locations for main.py
- **Lines 113-121, 167-175**: Searches Desktop folder

### enroll_speakers_interactive.py
- **Lines 18-42, 43-62, 64-102**: Extensive path searching logic

## Summary

**Critical Issues:**
1. `eval` in transcribe.sh (security risk)
2. Discarded stderr in enroll_speakers.sh (hides errors)
3. No reusable Python functions (can't integrate with UI/summarizer)
4. Missing input validation (speaker counts, file formats)
5. No stable output schema (breaks downstream integration)

**Medium Issues:**
6. Path guessing instead of failing fast
7. No structured logging
8. Generic error messages

**Low Issues:**
9. Missing schema versioning
10. Inconsistent error handling patterns
