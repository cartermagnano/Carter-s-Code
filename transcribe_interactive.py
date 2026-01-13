#!/usr/bin/env python3
"""
Interactive transcription script with file picker.
Allows drag-and-drop or file selection via GUI.

This script provides a user-friendly interface but uses the reusable
meeting_transcribe.core.transcribe() function underneath.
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

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, simpledialog
    HAS_TKINTER = True
except ImportError:
    HAS_TKINTER = False

# Import reusable core
try:
    from meeting_transcribe import transcribe
    from meeting_transcribe.validation import validate_audio_file, validate_speaker_count
except ImportError:
    # Fallback: try to add parent directory to path
    sys.path.insert(0, str(Path(__file__).parent))
    from meeting_transcribe import transcribe
    from meeting_transcribe.validation import validate_audio_file, validate_speaker_count


def transcribe_gui():
    """GUI-based transcription."""
    if not HAS_TKINTER:
        print("Error: tkinter is not available. Using CLI mode...")
        transcribe_cli()
        return
    
    root = tk.Tk()
    root.withdraw()  # Hide the main window
    
    print("=" * 60)
    print("Meeting Transcription - Interactive Mode")
    print("=" * 60)
    print()
    
    # Get meeting audio file
    print("Please select the meeting audio file...")
    meeting_file = filedialog.askopenfilename(
        title="Select meeting audio file to transcribe",
        filetypes=[
            ("Audio files", "*.m4a *.mp3 *.wav *.mp4 *.flac *.aac"),
            ("All files", "*.*")
        ]
    )
    
    if not meeting_file:
        print("No file selected. Exiting...")
        root.destroy()
        return
    
    print(f"Selected: {meeting_file}")
    
    # Validate file
    is_valid, error = validate_audio_file(meeting_file)
    if not is_valid:
        messagebox.showerror("Invalid File", error)
        root.destroy()
        return
    
    # Get model (optional)
    valid_models = ["tiny", "base", "small", "medium", "large", "large-v2", "large-v3"]
    while True:
        model = simpledialog.askstring(
            "Model Selection",
            "Enter model (tiny/base/small/medium/large/large-v2/large-v3):\n(Leave empty for 'medium')",
            initialvalue="medium",
            parent=root
        ) or "medium"
        if model in valid_models:
            break
        messagebox.showerror("Invalid Model", f"Please choose from: {', '.join(valid_models)}")
    
    # Get speaker count
    min_speakers_str = simpledialog.askstring(
        "Speaker Count",
        "Minimum number of speakers (1-10):",
        initialvalue="3",
        parent=root
    ) or "3"
    
    max_speakers_str = simpledialog.askstring(
        "Speaker Count",
        "Maximum number of speakers (1-10):",
        initialvalue="3",
        parent=root
    ) or "3"
    
    # Validate speaker counts
    try:
        min_speakers = int(min_speakers_str) if min_speakers_str else None
        max_speakers = int(max_speakers_str) if max_speakers_str else None
    except ValueError:
        messagebox.showerror("Invalid Input", "Speaker counts must be integers")
        root.destroy()
        return
    
    is_valid, error = validate_speaker_count(min_speakers, max_speakers)
    if not is_valid:
        messagebox.showerror("Invalid Input", error)
        root.destroy()
        return
    
    root.destroy()
    
    # Run transcription using reusable core
    print(f"\nStarting transcription...")
    print(f"File: {meeting_file}")
    print(f"Model: {model}")
    print(f"Speakers: {min_speakers}-{max_speakers}")
    print()
    
    try:
        output_file = transcribe(
            audio_path=meeting_file,
            min_speakers=min_speakers,
            max_speakers=max_speakers,
            model=model
        )
        print(f"\n✓ Transcription complete!")
        print(f"✓ Output saved to: {output_file}")
    except ValueError as e:
        print(f"\n✗ Validation error: {e}")
        messagebox.showerror("Validation Error", str(e))
    except RuntimeError as e:
        print(f"\n✗ Transcription failed: {e}")
        messagebox.showerror("Transcription Error", str(e))
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        messagebox.showerror("Error", f"Unexpected error: {e}")


def transcribe_cli():
    """Command-line interactive transcription."""
    print("=" * 60)
    print("Meeting Transcription - Interactive Mode")
    print("=" * 60)
    print()
    print("Drag and drop the meeting audio file here, or type the path:")
    
    meeting_file = input().strip().strip("'\"")
    
    # Validate file
    is_valid, error = validate_audio_file(meeting_file)
    if not is_valid:
        print(f"Error: {error}")
        return
    
    print(f"Selected: {meeting_file}")
    
    # Get model
    valid_models = ["tiny", "base", "small", "medium", "large", "large-v2", "large-v3"]
    while True:
        model = input("Enter model (tiny/base/small/medium/large/large-v2/large-v3) [default: medium]: ").strip() or "medium"
        if model in valid_models:
            break
        print(f"Invalid model '{model}'. Please choose from: {', '.join(valid_models)}")
    
    # Get speaker counts
    while True:
        min_speakers_str = input("Minimum number of speakers (1-10) [default: 3]: ").strip() or "3"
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
    
    print(f"\nStarting transcription...")
    print(f"File: {meeting_file}")
    print(f"Model: {model}")
    print(f"Speakers: {min_speakers}-{max_speakers}")
    print()
    
    try:
        output_file = transcribe(
            audio_path=meeting_file,
            min_speakers=min_speakers,
            max_speakers=max_speakers,
            model=model
        )
        print(f"\n✓ Transcription complete!")
        print(f"✓ Output saved to: {output_file}")
    except ValueError as e:
        print(f"\n✗ Validation error: {e}")
    except RuntimeError as e:
        print(f"\n✗ Transcription failed: {e}")
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--cli":
        transcribe_cli()
    else:
        if HAS_TKINTER:
            transcribe_gui()
        else:
            transcribe_cli()
