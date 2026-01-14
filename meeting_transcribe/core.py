"""
Core transcription and enrollment functions.

These are the reusable entry points for UI and summarizer integration.
"""

import os
import sys
import subprocess
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any

from .validation import validate_audio_file, validate_speaker_count, validate_speaker_name
from .schemas import TranscriptionSchema, validate_transcription

# Set up logging
logger = logging.getLogger(__name__)


def _find_main_py() -> Optional[Path]:
    """Find main.py in common locations."""
    script_dir = Path(__file__).parent.parent
    
    possible_paths = [
        script_dir / "data" / "src" / "main.py",
        script_dir / "src" / "main.py",
        script_dir / "main.py",
    ]
    
    # Also check Desktop location (common location)
    desktop_path = Path.home() / "Desktop" / "audio-transcription-diarization"
    if desktop_path.exists():
        possible_paths.extend([
            desktop_path / "data" / "src" / "main.py",
            desktop_path / "src" / "main.py",
            desktop_path / "main.py",
        ])
    
    for path in possible_paths:
        if path.exists():
            return path
    
    return None


def _find_enroll_speaker_py() -> Optional[Path]:
    """Find enroll_speaker.py in common locations."""
    script_dir = Path(__file__).parent.parent
    
    possible_paths = [
        script_dir / "enroll_speaker.py",
    ]
    
    # Also check Desktop location
    desktop_path = Path.home() / "Desktop" / "audio-transcription-diarization"
    if desktop_path.exists():
        possible_paths.append(desktop_path / "enroll_speaker.py")
    
    for path in possible_paths:
        if path.exists():
            return path
    
    return None


def _find_venv_python() -> str:
    """Find Python interpreter from venv, or fall back to system Python."""
    script_dir = Path(__file__).parent.parent
    
    possible_venvs = [
        script_dir / "venv" / "bin" / "python3",
        script_dir / "venv" / "bin" / "python",
    ]
    
    # Also check Desktop location
    desktop_path = Path.home() / "Desktop" / "audio-transcription-diarization"
    if desktop_path.exists():
        possible_venvs.extend([
            desktop_path / "venv" / "bin" / "python3",
            desktop_path / "venv" / "bin" / "python",
        ])
    
    for venv_python in possible_venvs:
        if venv_python.exists():
            return str(venv_python)
    
    # Fallback to system Python
    return sys.executable


def transcribe(
    audio_path: str,
    min_speakers: Optional[int] = None,
    max_speakers: Optional[int] = None,
    output_dir: Optional[str] = None,
    enrolled_speakers_dir: Optional[str] = None,
    model: str = "medium"
) -> str:
    """
    Transcribe an audio file with speaker diarization.
    
    This is the main entry point for transcription. It validates inputs,
    calls the underlying transcription system, and returns the path to
    the output JSON file.
    
    Args:
        audio_path: Path to audio file to transcribe
        min_speakers: Minimum number of speakers (1-10)
        max_speakers: Maximum number of speakers (1-10)
        output_dir: Directory to save output JSON (default: same as audio file)
        enrolled_speakers_dir: Directory with enrolled speakers (default: auto-detect)
        model: Whisper model to use (default: "medium")
        
    Returns:
        Path to output JSON file
        
    Raises:
        ValueError: If validation fails
        RuntimeError: If transcription fails
    """
    logger.info(f"Starting transcription: {audio_path}")
    
    # Try to find the file robustly (handles path encoding issues)
    audio_path_obj = Path(audio_path)
    if not audio_path_obj.exists():
        # Try using find command for files with special characters
        try:
            filename = audio_path_obj.name
            parent = audio_path_obj.parent
            
            result = subprocess.run(
                ['find', str(parent), '-name', filename, '-type', 'f'],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0 and result.stdout.strip():
                found_path = result.stdout.strip().split('\n')[0]
                audio_path_obj = Path(found_path)
                audio_path = str(audio_path_obj)
                logger.info(f"Found file via find: {audio_path}")
        except Exception as e:
            logger.warning(f"Could not use find to locate file: {e}")
    
    # Validate inputs
    is_valid, error = validate_audio_file(audio_path)
    if not is_valid:
        # Provide more detailed error if file doesn't exist
        if not audio_path_obj.exists():
            error += f"\nFull path: {audio_path_obj.resolve()}"
            error += f"\nParent directory exists: {audio_path_obj.parent.exists()}"
            if audio_path_obj.parent.exists():
                try:
                    files = list(audio_path_obj.parent.glob('*'))
                    error += f"\nFiles in parent directory: {[f.name for f in files[:5]]}"
                except Exception:
                    pass
        raise ValueError(error)
    
    is_valid, error = validate_speaker_count(min_speakers, max_speakers)
    if not is_valid:
        raise ValueError(error)
    
    # Find main.py
    main_py = _find_main_py()
    if not main_py:
        raise RuntimeError("Could not find main.py. Please ensure it exists in data/src/main.py, src/main.py, or main.py")
    
    # Build command - use the resolved path
    python_exe = _find_venv_python()
    # Use the resolved path object to ensure proper encoding
    resolved_audio_path = str(audio_path_obj.resolve()) if audio_path_obj.exists() else audio_path
    cmd = [python_exe, str(main_py), "--input", resolved_audio_path, "--model", model]
    
    if min_speakers is not None and max_speakers is not None:
        cmd.extend(["--min-speakers", str(min_speakers), "--max-speakers", str(max_speakers)])
    
    if enrolled_speakers_dir:
        # If main.py supports --enrolled-speakers-dir, add it
        # Otherwise, rely on default location
        pass
    
    cmd.append("--use-enrolled-speakers")
    
    # Determine output path
    if output_dir:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        audio_name = Path(audio_path).stem
        output_file = output_path / f"{audio_name}_transcription.json"
    else:
        audio_path_obj = Path(audio_path)
        output_file = audio_path_obj.parent / f"{audio_path_obj.stem}_transcription.json"
    
    logger.info(f"Running command: {' '.join(cmd)}")
    logger.info(f"Output will be saved to: {output_file}")
    
    # Run transcription with real-time output streaming
    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,  # Merge stderr into stdout
            text=True,
            bufsize=1,  # Line buffered
            universal_newlines=True,
            cwd=str(main_py.parent)
        )
        
        # Stream output in real-time
        stdout_lines = []
        for line in process.stdout:
            line = line.rstrip()
            if line:
                print(line, flush=True)  # Print to console immediately
                stdout_lines.append(line)
                logger.info(f"Transcription: {line}")
        
        # Wait for process to complete
        return_code = process.wait()
        
        if return_code != 0:
            error_msg = f"Transcription failed with exit code {return_code}"
            error_msg += f"\nCommand: {' '.join(cmd)}"
            if stdout_lines:
                error_msg += f"\nOutput: {' '.join(stdout_lines[-10:])}"  # Last 10 lines
            logger.error(error_msg)
            raise RuntimeError(error_msg)
        
        stdout_output = '\n'.join(stdout_lines)
        
        # Check if output file was created (main.py might use different naming)
        # Try common patterns
        possible_outputs = [
            output_file,
            Path(audio_path).parent / f"{Path(audio_path).stem}.json",
            Path(audio_path).parent / "transcription.json",
        ]
        
        for possible_output in possible_outputs:
            if possible_output.exists():
                logger.info(f"Transcription complete: {possible_output}")
                return str(possible_output)
        
        # If no output found, but command succeeded, return expected path
        logger.warning(f"Command succeeded but output file not found. Expected: {output_file}")
        return str(output_file)
        
    except RuntimeError:
        # Re-raise RuntimeError (from our error handling above)
        raise
    except Exception as e:
        error_msg = f"Transcription failed with error: {str(e)}"
        error_msg += f"\nCommand: {' '.join(cmd)}"
        logger.error(error_msg)
        raise RuntimeError(error_msg) from e


def enroll(
    name: str,
    audio_paths: List[str],
    out_dir: Optional[str] = None
) -> Dict[str, Any]:
    """
    Enroll one or more speakers.
    
    Args:
        name: Speaker name
        audio_paths: List of audio file paths for this speaker
        out_dir: Directory to save enrollment data (default: enrolled_speakers)
        
    Returns:
        Dictionary with enrollment status:
        {
            'success': bool,
            'speaker_name': str,
            'enrolled_files': List[str],
            'failed_files': List[Dict[str, Any]],
            'message': str
        }
        
    Raises:
        ValueError: If validation fails
        RuntimeError: If enrollment fails
    """
    logger.info(f"Enrolling speaker: {name}")
    
    # Validate speaker name
    is_valid, error = validate_speaker_name(name)
    if not is_valid:
        raise ValueError(error)
    
    # Validate audio files
    for audio_path in audio_paths:
        is_valid, error = validate_audio_file(audio_path)
        if not is_valid:
            raise ValueError(f"Invalid audio file {audio_path}: {error}")
    
    # Find enroll_speaker.py
    enroll_script = _find_enroll_speaker_py()
    if not enroll_script:
        raise RuntimeError("Could not find enroll_speaker.py")
    
    # Determine output directory
    if out_dir:
        enrollment_dir = Path(out_dir)
    else:
        script_dir = Path(__file__).parent.parent
        enrollment_dir = script_dir / "enrolled_speakers"
    
    enrollment_dir.mkdir(parents=True, exist_ok=True)
    
    # Enroll each audio file
    python_exe = _find_venv_python()
    enrolled_files = []
    failed_files = []
    
    for audio_path in audio_paths:
        logger.info(f"Enrolling {name} with audio: {audio_path}")
        
        # Add --replace flag to automatically replace existing enrollments
        # This avoids the interactive prompt that fails in subprocess
        cmd = [python_exe, str(enroll_script), name, audio_path, "--replace"]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True,
                timeout=120,
                cwd=str(enroll_script.parent)
            )
            
            enrolled_files.append(audio_path)
            if result.stdout:
                logger.info(f"Enrollment stdout: {result.stdout}")
            if result.stderr:
                logger.warning(f"Enrollment stderr: {result.stderr}")
                
        except subprocess.TimeoutExpired:
            error_msg = f"Enrollment timed out for {audio_path}"
            logger.error(error_msg)
            failed_files.append({
                'file': audio_path,
                'error': 'timeout'
            })
            
        except subprocess.CalledProcessError as e:
            error_msg = f"Enrollment failed for {audio_path}: exit code {e.returncode}"
            if e.stderr:
                error_msg += f"\nStderr: {e.stderr}"
            logger.error(error_msg)
            failed_files.append({
                'file': audio_path,
                'error': error_msg,
                'exit_code': e.returncode,
                'stderr': e.stderr
            })
    
    # Build result
    success = len(failed_files) == 0
    result = {
        'success': success,
        'speaker_name': name,
        'enrolled_files': enrolled_files,
        'failed_files': failed_files,
        'message': f"Enrolled {len(enrolled_files)} file(s) for {name}" + 
                   (f", {len(failed_files)} failed" if failed_files else "")
    }
    
    if not success:
        raise RuntimeError(f"Enrollment partially failed: {result['message']}")
    
    logger.info(f"Enrollment complete: {result['message']}")
    return result
