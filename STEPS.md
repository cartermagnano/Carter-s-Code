# Steps to Enroll Speakers and Transcribe a Meeting

## Prerequisites
- Speaker initialization audio files (one per speaker - you'll specify how many)
- 1 meeting audio file to transcribe
- Python environment set up with required dependencies

## 🎯 Easy Way: Interactive Mode with Drag-and-Drop

### Option A: GUI Mode (Recommended - File Picker)

**Step 1: Enroll All Speakers**
```bash
python3 enroll_speakers_interactive.py
```
- A file picker window will open
- Enter the number of speakers you want to enroll
- Enter each speaker's name when prompted
- Click "Open" to select each speaker's audio file
- Repeat for all speakers

**Step 4: Transcribe the Meeting**
```bash
python3 transcribe_interactive.py
```
- A file picker window will open
- Select your meeting audio file
- Enter model and speaker count when prompted

### Option B: CLI Mode (Drag-and-Drop in Terminal)

**Step 1: Enroll All Speakers**
```bash
python3 enroll_speakers_interactive.py --cli
```
- Enter the number of speakers you want to enroll
- Enter each speaker's name
- **Drag and drop** the audio file into the terminal, or type the path
- Repeat for all speakers

**Step 4: Transcribe the Meeting**
```bash
python3 transcribe_interactive.py --cli
```
- **Drag and drop** the meeting audio file into the terminal, or type the path
- Enter model and speaker count when prompted

---

## 📝 Manual Way: Command Line

### Step 1: Determine Number of Speakers

First, decide how many speakers you need to enroll.

### Step 2: Enroll Speaker 1

```bash
./enroll_speakers.sh "Speaker1_Name" /path/to/speaker1_init.m4a
```

Replace:
- `Speaker1_Name` with the actual name (e.g., "Carter", "Theo", "Alice")
- `/path/to/speaker1_init.m4a` with the actual path to the first speaker's initialization audio file

**Example:**
```bash
./enroll_speakers.sh "Carter" ~/Documents/carter_init.m4a
```

### Step 3: Enroll Speaker 2

```bash
./enroll_speakers.sh "Speaker2_Name" /path/to/speaker2_init.m4a
```

**Example:**
```bash
./enroll_speakers.sh "Theo" ~/Documents/theo_init.m4a
```

### Step 4: Enroll Speaker 3 (and additional speakers as needed)

```bash
./enroll_speakers.sh "Speaker3_Name" /path/to/speaker3_init.m4a
```

**Example:**
```bash
./enroll_speakers.sh "Alice" ~/Documents/alice_init.m4a
```

### Step 5: Transcribe the Meeting

Once all speakers are enrolled, transcribe your meeting:

```bash
./transcribe.sh /path/to/meeting.m4a medium 3 3
```

Replace:
- `/path/to/meeting.m4a` with the actual path to your meeting audio file
- `medium` with your preferred model (options: tiny, base, small, medium, large, large-v2, large-v3)
- `N N` sets min and max speakers (replace N with the number of speakers you enrolled)

**Example (for 3 speakers):**
```bash
./transcribe.sh ~/Documents/meeting_2024.m4a medium 3 3
```

**Example (for 5 speakers):**
```bash
./transcribe.sh ~/Documents/meeting_2024.m4a medium 5 5
```

## Notes

- The `transcribe.sh` script automatically uses enrolled speakers via the `--use-enrolled-speakers` flag
- Make sure your audio files are in supported formats: `.m4a`, `.mp3`, `.wav`, `.mp4`, `.flac`, `.aac`
- If the enrollment script doesn't work, check the help output:
  ```bash
  python main.py --help
  ```
  (or `python data/src/main.py --help` or `python src/main.py --help`)

## Troubleshooting

If `enroll_speakers.sh` doesn't work, you may need to manually run the enrollment command. Check your `main.py` help to see the correct syntax:

```bash
python main.py --help
```

Then use the appropriate command pattern for your setup.
