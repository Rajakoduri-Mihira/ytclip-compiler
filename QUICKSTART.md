# Quick Start Guide

## Setup

1. Run the setup script (one-time only):
```bash
./setup.sh
```

2. Your OpenAI API key is already configured in the `.env` file!

3. Launch the app:
```bash
./run.sh
```

That's it! The app will automatically load your API key and start the GUI.

## Using the App

### Method 1: Playlist URL

1. Go to the "Playlist URL" tab
2. Paste a YouTube playlist URL (or single video URL)
3. Click "Load Videos"
4. Videos will appear in the song list below

### Method 2: AI Song Finder

1. Go to the "AI Song Finder" tab
2. Describe the music you want (e.g., "I want upbeat 80s pop songs")
3. Chat with the AI to refine your search
4. When AI finds songs, they'll be added to the song list

### Configuring Clips

- **Default clip duration**: Set how long each clip should be (applies to all)
- **Custom timing**: Check "Custom" for individual videos to set specific start/end times
- **Fade duration**: Set how long the crossfade between clips should be (0 for no fade)

### Creating Your Compilation

1. Click "Download Clips" to fetch all videos
2. Wait for downloads to complete
3. Click "Compile Final Audio" to create your compilation
4. Choose where to save the final file

## Tips

- The app downloads audio only (best quality available)
- Downloaded files are saved in the `downloads/` folder
- Final compilations are saved wherever you specify
- You can mix videos from both URL and AI methods
- Longer fade durations create smoother transitions

## Troubleshooting

- **"OPENAI_API_KEY not set"**: The key should be in the `.env` file. If you need to update it, edit the `.env` file in the project directory
- **"ffmpeg not found"**: Install ffmpeg with `brew install ffmpeg`
- **Download fails**: Check your internet connection and verify the URL is valid
- **Compilation fails**: Ensure all clips downloaded successfully before compiling
