"""Tab for loading videos from YouTube playlist URL"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QTextEdit
)
from PyQt6.QtCore import pyqtSignal, QThread
from core.youtube_loader import YouTubeLoader


class LoaderThread(QThread):
    """Background thread for loading playlist"""
    videos_loaded = pyqtSignal(list)
    error_occurred = pyqtSignal(str)

    def __init__(self, url):
        super().__init__()
        self.url = url
        self.loader = YouTubeLoader()

    def run(self):
        try:
            videos = self.loader.load_from_url(self.url)
            self.videos_loaded.emit(videos)
        except Exception as e:
            self.error_occurred.emit(str(e))


class URLTab(QWidget):
    videos_loaded = pyqtSignal(list)

    def __init__(self):
        super().__init__()
        self.loader_thread = None
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(15)

        # Instructions
        instructions = QLabel(
            "Enter a YouTube playlist URL or a single video URL.\n"
            "The app will extract all videos from the playlist."
        )
        instructions.setWordWrap(True)
        layout.addWidget(instructions)

        # URL input
        url_layout = QHBoxLayout()
        url_label = QLabel("URL:")
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("https://www.youtube.com/playlist?list=...")
        self.url_input.returnPressed.connect(self.load_playlist)

        self.load_btn = QPushButton("Load Videos")
        self.load_btn.clicked.connect(self.load_playlist)

        url_layout.addWidget(url_label)
        url_layout.addWidget(self.url_input)
        url_layout.addWidget(self.load_btn)
        layout.addLayout(url_layout)

        # Status/output area
        self.output_area = QTextEdit()
        self.output_area.setReadOnly(True)
        self.output_area.setPlaceholderText("Video information will appear here...")
        self.output_area.setMaximumHeight(120)
        self.output_area.setMinimumHeight(80)
        layout.addWidget(self.output_area)

    def load_playlist(self):
        """Load videos from the provided URL"""
        url = self.url_input.text().strip()
        if not url:
            self.output_area.setText("Please enter a URL")
            return

        self.load_btn.setEnabled(False)
        self.output_area.setText("Loading videos...")

        # Start loading in background thread
        self.loader_thread = LoaderThread(url)
        self.loader_thread.videos_loaded.connect(self.on_videos_loaded)
        self.loader_thread.error_occurred.connect(self.on_error)
        self.loader_thread.finished.connect(lambda: self.load_btn.setEnabled(True))
        self.loader_thread.start()

    def on_videos_loaded(self, videos):
        """Handle loaded videos"""
        output = f"Loaded {len(videos)} video(s):\n\n"
        for i, video in enumerate(videos, 1):
            output += f"{i}. {video['title']}\n"
            output += f"   Duration: {video['duration']}s | {video['url']}\n\n"

        self.output_area.setText(output)
        self.videos_loaded.emit(videos)

    def on_error(self, error_msg):
        """Handle loading errors"""
        self.output_area.setText(f"Error: {error_msg}")
