#!/bin/bash

# YouTube Clip Compiler - Startup Script

cd "$(dirname "$0")"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Virtual environment not found. Please run ./setup.sh first"
    exit 1
fi

# Activate virtual environment and run the app
source venv/bin/activate
python main.py
