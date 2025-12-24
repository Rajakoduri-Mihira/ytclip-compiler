# YouTube Clip Compiler

A Mac GUI application for creating music compilations from YouTube videos.

## Features

- Input YouTube playlist URLs or use AI chat to find songs
- Specify clip lengths (global or per-video)
- Download clips using yt-dlp
- Combine clips with crossfade transitions using ffmpeg
- Export final compilation

## Prerequisites

- Python 3.8+
- ffmpeg installed on your system
- OpenAI API key

## Installation

1. Create a virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set your OpenAI API key:
```bash
export OPENAI_API_KEY='your-api-key-here'
```

## Usage

Run the application:
```bash
python main.py
```

## How to Use

1. **URL Mode**: Paste a YouTube playlist URL to load all videos
2. **AI Chat Mode**: Describe the music you want and let AI find songs for you
3. Set default clip duration and customize individual clips if needed
4. Click "Download Clips" to fetch the videos
5. Configure fade duration if desired
6. Click "Compile" to create your final audio file
