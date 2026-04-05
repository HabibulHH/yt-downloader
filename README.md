# YT Audio Downloader

A modern desktop application to download YouTube audio and optionally transcribe it to text using OpenAI Whisper.

## Features

- Download audio from any YouTube URL
- Multiple format support: **MP3**, **WAV**, **M4A**
- Quality options: **128k**, **192k**, **320k**
- Auto-transcription using OpenAI Whisper (speech-to-text)
- Custom output directory
- Real-time progress bar with gradient animation
- Modern dark-themed glossy UI

## Prerequisites

- **Python 3.10+**
- **FFmpeg** (required by yt-dlp for audio conversion)

### Install FFmpeg

```bash
# macOS
brew install ffmpeg

# Ubuntu / Debian
sudo apt install ffmpeg

# Windows (via Chocolatey)
choco install ffmpeg
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/your-username/ytdownloader.git
cd ytdownloader
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate        # macOS / Linux
# venv\Scripts\activate         # Windows
```

### 3. Install dependencies

```bash
pip install yt-dlp openai-whisper
```

### 4. Run the app

```bash
python app.py
```

The GUI window will launch. Paste a YouTube URL, select format/quality, and click **Download**.

## Usage

1. Paste a YouTube video URL into the input field
2. Select audio format (mp3 / wav / m4a)
3. Select quality (128k / 192k / 320k)
4. Enable or disable **Transcribe audio to text file**
5. Optionally change the output directory via **Browse**
6. Click **Download**
7. Downloaded files are saved in the `downloads/` folder by default

---

## System Design

### Architecture Overview

```
┌─────────────────────────────────────────────────────┐
│                    GUI Layer (Tkinter)               │
│  ┌───────────┐ ┌────────────┐ ┌──────────────────┐  │
│  │ URL Input │ │  Options   │ │  Progress/Status │  │
│  └─────┬─────┘ └─────┬──────┘ └────────▲─────────┘  │
│        │              │                 │            │
│        ▼              ▼                 │            │
│  ┌─────────────────────────────────┐    │            │
│  │       Event Handler             │    │            │
│  │   (_start_download)             │    │            │
│  └──────────────┬──────────────────┘    │            │
│                 │                       │            │
├─────────────────┼───────────────────────┼────────────┤
│   Background    │    Thread             │  Callbacks │
│                 ▼                       │            │
│  ┌──────────────────────────────┐       │            │
│  │      Download Engine         │       │            │
│  │        (yt-dlp)              ├───────┘            │
│  │  - extract_info()            │  progress_hook()   │
│  │  - download + convert        │                    │
│  └──────────────┬───────────────┘                    │
│                 │                                    │
│                 ▼                                    │
│  ┌──────────────────────────────┐                    │
│  │   Transcription Engine       │                    │
│  │     (OpenAI Whisper)         │                    │
│  │  - load_model("base")       │                    │
│  │  - transcribe() → .txt      │                    │
│  └──────────────────────────────┘                    │
│                                                      │
└─────────────────────────────────────────────────────┘
                      │
                      ▼
              ┌───────────────┐
              │  File System  │
              │  downloads/   │
              │  ├── audio.mp3│
              │  └── audio.txt│
              └───────────────┘
```

### Components

| Component | Technology | Responsibility |
|---|---|---|
| **GUI Layer** | Tkinter + ttk | User input, options, progress display |
| **Download Engine** | yt-dlp | Fetch best audio from YouTube, convert via FFmpeg |
| **Transcription Engine** | OpenAI Whisper | Speech-to-text on downloaded audio |
| **Threading** | Python `threading` | Run download/transcription off the main thread |

### Data Flow

```
User enters URL
       │
       ▼
 _start_download()          ← Main thread (GUI)
       │
       ▼
 threading.Thread(_download) ← Background thread
       │
       ├──► yt-dlp.extract_info(url)
       │       │
       │       ├── Downloads best audio stream
       │       ├── FFmpeg converts to selected format
       │       └── progress_hook() ──► root.after() ──► UI update
       │
       ├──► [Optional] whisper.transcribe()
       │       │
       │       └── Saves .txt alongside audio file
       │
       └──► _on_success() / _on_error()  ──► UI update
```

### Key Design Decisions

1. **Threading for responsiveness** - Downloads and transcription run on a daemon thread so the GUI never freezes. UI updates are dispatched back to the main thread via `root.after()`.

2. **yt-dlp over pytube** - yt-dlp is actively maintained, handles more edge cases (age-restricted, geo-blocked), and has built-in FFmpeg post-processing.

3. **Whisper "base" model** - Balances accuracy and speed. The model (~140MB) downloads on first run and is cached locally.

4. **Progress hook pattern** - yt-dlp calls the `progress_hook` callback with download stats. The hook calculates percentage and safely schedules a GUI update on the main thread.

5. **File detection by recency** - After download, the app finds the output file by looking for the most recently modified file matching the chosen format extension.

### Project Structure

```
ytdownloader/
├── app.py              # Main application (single-file)
├── requirements.txt    # Python dependencies
├── downloads/          # Default output directory
├── .gitignore
└── README.md
```

## License

MIT
