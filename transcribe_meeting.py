#!/usr/bin/env python3
"""
Unified Meeting Transcription Script

This script provides a complete workflow:
1. Optionally enroll speakers (for better speaker identification)
2. Transcribe the meeting audio with speaker diarization
3. Generate a JSON transcript file

Usage:
    python3 transcribe_meeting.py
"""

import sys
import os
import logging
from pathlib import Path

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Import core functions
try:
    from meeting_transcribe import transcribe, enroll
    from meeting_transcribe.validation import (
        validate_audio_file, 
        validate_speaker_count,
        validate_speaker_name
    )
except ImportError:
    sys.path.insert(0, str(Path(__file__).parent))
    from meeting_transcribe import transcribe, enroll
    from meeting_transcribe.validation import (
        validate_audio_file,
        validate_speaker_count,
        validate_speaker_name
    )


def find_audio_file_robust(path_str: str) -> Path:
    """
    Robustly find an audio file, handling path encoding issues.
    
    Tries multiple methods to locate the file:
    1. Direct path access
    2. Resolved path
    3. Using find command (for special character issues)
    """
    path = Path(path_str)
    
    # Try direct access
    if path.exists() and path.is_file():
        return path
    
    # Try resolved path
    try:
        resolved = path.resolve()
        if resolved.exists() and resolved.is_file():
            return resolved
    except Exception:
        pass
    
    # Try using find command for files with special characters
    import subprocess
    try:
        # Get the filename
        filename = path.name
        parent = path.parent
        
        # Use find to locate the file
        result = subprocess.run(
            ['find', str(parent), '-name', filename, '-type', 'f'],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.returncode == 0 and result.stdout.strip():
            found_path = Path(result.stdout.strip().split('\n')[0])
            if found_path.exists():
                return found_path
    except Exception:
        pass
    
    # If all else fails, return original path (will fail validation)
    return path


def enroll_speakers_interactive():
    """Interactive speaker enrollment."""
    print("\n" + "=" * 60)
    print("SPEAKER ENROLLMENT (Optional)")
    print("=" * 60)
    print("Enrolling speakers helps improve speaker identification accuracy.")
    print("You can skip this step if you prefer.")
    print()
    
    enroll_choice = input("Do you want to enroll speakers? (y/n) [default: n]: ").strip().lower()
    if enroll_choice not in ['y', 'yes']:
        print("Skipping speaker enrollment.")
        return
    
    # Get number of speakers
    while True:
        num_speakers_str = input("\nHow many speakers do you want to enroll? [default: 3]: ").strip()
        if not num_speakers_str:
            num_speakers = 3
            break
        try:
            num_speakers = int(num_speakers_str)
            if num_speakers < 1 or num_speakers > 10:
                print("Please enter a number between 1 and 10.")
                continue
            break
        except ValueError:
            print("Please enter a valid number.")
    
    print(f"\nEnrolling {num_speakers} speaker(s)...")
    print("For each speaker, you'll need to provide:")
    print("  - Speaker name")
    print("  - Audio file(s) with their voice")
    print()
    
    enrolled = []
    for i in range(num_speakers):
        print(f"\n--- Speaker {i+1} of {num_speakers} ---")
        
        # Get speaker name
        while True:
            speaker_name = input(f"Enter speaker {i+1} name: ").strip()
            is_valid, error = validate_speaker_name(speaker_name)
            if is_valid:
                break
            print(f"Error: {error}")
        
        # Get audio files
        audio_files = []
        print(f"\nEnter audio file(s) for {speaker_name}.")
        print("You can drag and drop files or type paths. Press Enter after each file.")
        print("Press Enter on an empty line when done.")
        
        while True:
            file_path = input(f"  Audio file for {speaker_name} (or Enter to finish): ").strip().strip("'\"")
            if not file_path:
                break
            
            # Try to find the file robustly
            found_path = find_audio_file_robust(file_path)
            is_valid, error = validate_audio_file(str(found_path))
            if is_valid:
                audio_files.append(str(found_path))
                print(f"    ✓ Added: {found_path.name}")
            else:
                print(f"    ✗ Error: {error}")
        
        if not audio_files:
            print(f"  No valid audio files provided for {speaker_name}. Skipping.")
            continue
        
        # Enroll the speaker
        try:
            print(f"\n  Enrolling {speaker_name}...")
            result = enroll(
                name=speaker_name,
                audio_paths=audio_files
            )
            if result['success']:
                enrolled.append(speaker_name)
                print(f"  ✓ Successfully enrolled {speaker_name}")
            else:
                print(f"  ✗ Failed to enroll {speaker_name}: {result['message']}")
        except Exception as e:
            print(f"  ✗ Error enrolling {speaker_name}: {e}")
    
    if enrolled:
        print(f"\n✓ Successfully enrolled {len(enrolled)} speaker(s): {', '.join(enrolled)}")
    else:
        print("\n✗ No speakers were successfully enrolled.")


def transcribe_meeting_interactive():
    """Interactive meeting transcription."""
    print("\n" + "=" * 60)
    print("MEETING TRANSCRIPTION")
    print("=" * 60)
    print()
    
    # Get meeting audio file
    print("Drag and drop the meeting audio file here, or type the path:")
    meeting_file = input().strip().strip("'\"")
    
    # Try to find the file robustly
    found_path = find_audio_file_robust(meeting_file)
    is_valid, error = validate_audio_file(str(found_path))
    if not is_valid:
        print(f"\n✗ Error: {error}")
        print("\nTroubleshooting:")
        print("  - Make sure the file path is correct")
        print("  - Try copying the file to a simpler location (like Desktop)")
        print("  - Check that the file has a supported extension (.m4a, .mp3, .wav, etc.)")
        return None
    
    print(f"✓ Selected: {found_path}")
    
    # Get model
    valid_models = ["tiny", "base", "small", "medium", "large", "large-v2", "large-v3"]
    while True:
        model = input("\nEnter model (tiny/base/small/medium/large/large-v2/large-v3) [default: medium]: ").strip() or "medium"
        if model in valid_models:
            break
        print(f"Invalid model '{model}'. Please choose from: {', '.join(valid_models)}")
    
    # Get speaker counts
    while True:
        min_speakers_str = input("\nMinimum number of speakers (1-10) [default: 3]: ").strip() or "3"
        max_speakers_str = input("Maximum number of speakers (1-10) [default: 3]: ").strip() or "3"
        
        try:
            min_speakers = int(min_speakers_str) if min_speakers_str else None
            max_speakers = int(max_speakers_str) if max_speakers_str else None
        except ValueError:
            print("Speaker counts must be integers. Please try again.")
            continue
        
        is_valid, error = validate_speaker_count(min_speakers, max_speakers)
        if not is_valid:
            print(f"Error: {error}. Please try again.")
            continue
        
        break
    
    # Run transcription
    print(f"\n" + "=" * 60)
    print("Starting transcription...")
    print("=" * 60)
    print(f"File: {found_path}")
    print(f"Model: {model}")
    print(f"Speakers: {min_speakers}-{max_speakers}")
    print()
    print("This may take several minutes. Progress will be shown below:")
    print("-" * 60)
    
    try:
        output_file = transcribe(
            audio_path=str(found_path),
            min_speakers=min_speakers,
            max_speakers=max_speakers,
            model=model
        )
        
        print("\n" + "=" * 60)
        print("✓ TRANSCRIPTION COMPLETE!")
        print("=" * 60)
        print(f"Output saved to: {output_file}")
        print()
        return output_file
        
    except ValueError as e:
        print(f"\n✗ Validation error: {e}")
        return None
    except RuntimeError as e:
        print(f"\n✗ Transcription failed: {e}")
        return None
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return None


def main():
    """Main workflow."""
    print("=" * 60)
    print("MEETING TRANSCRIPTION SYSTEM")
    print("=" * 60)
    print("This script will help you:")
    print("  1. Optionally enroll speakers (for better accuracy)")
    print("  2. Transcribe your meeting with speaker diarization")
    print("  3. Generate a JSON transcript file")
    print()
    
    # Step 1: Optional speaker enrollment
    enroll_speakers_interactive()
    
    # Step 2: Transcribe meeting
    output_file = transcribe_meeting_interactive()
    
    if output_file:
        print("\n" + "=" * 60)
        print("SUCCESS!")
        print("=" * 60)
        print(f"Your transcript is ready at: {output_file}")
        print()
        print("You can:")
        print("  - Open the JSON file to view the transcript")
        print("  - Use fix_speaker_labels.py to correct any speaker labels")
        print("  - Integrate with your UI or summarization service")
        print()
    else:
        print("\n" + "=" * 60)
        print("TRANSCRIPTION FAILED")
        print("=" * 60)
        print("Please check the error messages above and try again.")
        sys.exit(1)


if __name__ == "__main__":
    main()
