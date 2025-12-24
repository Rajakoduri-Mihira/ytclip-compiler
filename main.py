#!/usr/bin/env python3
"""
YouTube Clip Compiler - Main Application
"""
import sys
import os
from dotenv import load_dotenv
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from gui.main_window import MainWindow


def main():
    # Load environment variables from .env file
    load_dotenv()

    # Create downloads and output directories
    os.makedirs("downloads", exist_ok=True)
    os.makedirs("output", exist_ok=True)

    app = QApplication(sys.argv)
    app.setApplicationName("YouTube Clip Compiler")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
