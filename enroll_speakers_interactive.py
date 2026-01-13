#!/usr/bin/env python3
"""
Interactive speaker enrollment script with file picker.
Allows drag-and-drop or file selection via GUI.

This script provides a user-friendly interface but uses the reusable
meeting_transcribe.core.enroll() function underneath.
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
    from meeting_transcribe import enroll
    from meeting_transcribe.validation import validate_audio_file, validate_speaker_name
except ImportError:
    # Fallback: try to add parent directory to path
    sys.path.insert(0, str(Path(__file__).parent))
    from meeting_transcribe import enroll
    from meeting_transcribe.validation import validate_audio_file, validate_speaker_name


def enroll_speaker_gui():
    """GUI-based speaker enrollment."""
    if not HAS_TKINTER:
        print("Error: tkinter is not available. Please install it or use the command-line version.")
        print("On macOS: tkinter should be included with Python.")
        return
    
    root = tk.Tk()
    root.withdraw()  # Hide the main window
    
    enrolled = []
    
    print("=" * 60)
    print("Speaker Enrollment - Interactive Mode")
    print("=" * 60)
    print()
    
    # Ask for number of speakers
    num_speakers_str = simpledialog.askstring(
        "Number of Speakers",
        "How many speakers do you want to enroll?",
        initialvalue="3",
        parent=root
    )
    
    if not num_speakers_str:
        print("Cancelled.")
        root.destroy()
        return
    
    try:
        num_speakers = int(num_speakers_str)
        if num_speakers < 1 or num_speakers > 10:
            raise ValueError("Number must be between 1 and 10")
    except ValueError as e:
        messagebox.showerror("Invalid Input", f"Please enter a valid number between 1 and 10.\nError: {e}")
        root.destroy()
        return
    
    print(f"Enrolling {num_speakers} speaker(s)...")
    print()
    
    # Enroll speakers
    for i in range(1, num_speakers + 1):
        print(f"\n--- Enrolling Speaker {i} ---")
        
        # Get speaker name
        speaker_name = simpledialog.askstring(
            f"Speaker {i}",
            f"Enter name for Speaker {i}:",
            parent=root
        )
        
        if not speaker_name:
            print(f"Skipping Speaker {i}...")
            continue
        
        # Validate speaker name
        is_valid, error = validate_speaker_name(speaker_name)
        if not is_valid:
            messagebox.showerror("Invalid Name", error)
            continue
        
        # Get audio file
        print(f"Please select the audio file for {speaker_name}...")
        audio_file = filedialog.askopenfilename(
            title=f"Select audio file for {speaker_name}",
            filetypes=[
                ("Audio files", "*.m4a *.mp3 *.wav *.mp4 *.flac *.aac"),
                ("All files", "*.*")
            ]
        )
        
        if not audio_file:
            print(f"No file selected for {speaker_name}. Skipping...")
            continue
        
        # Validate audio file
        is_valid, error = validate_audio_file(audio_file)
        if not is_valid:
            messagebox.showerror("Invalid File", error)
            continue
        
        print(f"Selected: {audio_file}")
        
        # Enroll using reusable core
        try:
            result = enroll(
                name=speaker_name,
                audio_paths=[audio_file]
            )
            
            if result['success']:
                print(f"✓ Successfully enrolled {speaker_name}")
                enrolled.append(speaker_name)
            else:
                print(f"✗ Failed to enroll {speaker_name}: {result['message']}")
                messagebox.showerror("Enrollment Error", result['message'])
                
        except ValueError as e:
            print(f"✗ Validation error: {e}")
            messagebox.showerror("Validation Error", str(e))
        except RuntimeError as e:
            print(f"✗ Enrollment failed: {e}")
            messagebox.showerror("Enrollment Error", str(e))
        except Exception as e:
            print(f"✗ Unexpected error: {e}")
            messagebox.showerror("Error", f"Unexpected error: {e}")
    
    root.destroy()
    
    print("\n" + "=" * 60)
    print("Enrollment Complete")
    print("=" * 60)
    print(f"Successfully enrolled {len(enrolled)} speaker(s): {', '.join(enrolled) if enrolled else 'None'}")
    print()
    print("Next step: Transcribe your meeting using:")
    print(f"  python3 transcribe_interactive.py --cli")
    print("  or use the interactive transcribe script")


def enroll_speaker_cli():
    """Command-line interactive speaker enrollment."""
    print("=" * 60)
    print("Speaker Enrollment - Interactive Mode")
    print("=" * 60)
    print()
    print("You can drag and drop files into the terminal, or type the path.")
    print("Press Enter after each file path.")
    print()
    
    # Ask for number of speakers
    while True:
        num_speakers_str = input("How many speakers do you want to enroll? [default: 3]: ").strip()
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
    print()
    
    enrolled = []
    
    for i in range(1, num_speakers + 1):
        print(f"\n--- Enrolling Speaker {i} ---")
        
        speaker_name = input(f"Enter name for Speaker {i} (or press Enter to skip): ").strip()
        if not speaker_name:
            print(f"Skipping Speaker {i}...")
            continue
        
        # Validate speaker name
        is_valid, error = validate_speaker_name(speaker_name)
        if not is_valid:
            print(f"Error: {error}")
            continue
        
        print(f"Drag and drop the audio file for {speaker_name} here, or type the path:")
        audio_file = input().strip().strip("'\"")  # Remove quotes if dragged
        
        # Validate audio file
        is_valid, error = validate_audio_file(audio_file)
        if not is_valid:
            print(f"Error: {error}")
            continue
        
        print(f"Selected: {audio_file}")
        
        # Enroll using reusable core
        try:
            result = enroll(
                name=speaker_name,
                audio_paths=[audio_file]
            )
            
            if result['success']:
                print(f"✓ Successfully enrolled {speaker_name}")
                enrolled.append(speaker_name)
            else:
                print(f"✗ Failed to enroll {speaker_name}: {result['message']}")
                
        except ValueError as e:
            print(f"✗ Validation error: {e}")
        except RuntimeError as e:
            print(f"✗ Enrollment failed: {e}")
        except Exception as e:
            print(f"✗ Unexpected error: {e}")
    
    print("\n" + "=" * 60)
    print("Enrollment Complete")
    print("=" * 60)
    print(f"Successfully enrolled {len(enrolled)} speaker(s): {', '.join(enrolled) if enrolled else 'None'}")
    print()
    print("Next step: Transcribe your meeting using:")
    print(f"  python3 transcribe_interactive.py --cli")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--cli":
        enroll_speaker_cli()
    else:
        if HAS_TKINTER:
            enroll_speaker_gui()
        else:
            print("GUI not available, using CLI mode...")
            enroll_speaker_cli()
