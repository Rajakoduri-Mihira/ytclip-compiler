"""Tab for AI-powered song discovery"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QTextEdit, QPushButton, QScrollArea, QFrame
)
from PyQt6.QtCore import pyqtSignal, QThread, Qt
from core.ai_finder import AIFinder
from core.youtube_loader import YouTubeLoader


class AIFinderThread(QThread):
    """Background thread for AI chat"""
    response_ready = pyqtSignal(str)
    videos_found = pyqtSignal(list)
    error_occurred = pyqtSignal(str)

    def __init__(self, user_message, conversation_history):
        super().__init__()
        self.user_message = user_message
        self.conversation_history = conversation_history
        self.ai_finder = AIFinder()
        self.youtube_loader = YouTubeLoader()

    def run(self):
        try:
            response, video_queries = self.ai_finder.get_song_suggestions(
                self.user_message,
                self.conversation_history
            )
            self.response_ready.emit(response)

            if video_queries:
                videos = self.youtube_loader.search_videos(video_queries)
                if videos:
                    self.videos_found.emit(videos)
        except Exception as e:
            self.error_occurred.emit(str(e))


class ChatTab(QWidget):
    videos_loaded = pyqtSignal(list)

    def __init__(self):
        super().__init__()
        self.conversation_history = []
        self.ai_thread = None
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # Instructions
        instructions = QLabel(
            "Describe the music you're looking for and AI will help find songs. "
            "Example: \"I want upbeat 80s pop songs\""
        )
        instructions.setWordWrap(True)
        layout.addWidget(instructions)

        # Side-by-side layout: input on left, conversation on right
        main_layout = QHBoxLayout()

        # LEFT SIDE: Input area
        input_container = QWidget()
        input_layout = QVBoxLayout(input_container)
        input_layout.setContentsMargins(0, 0, 5, 0)

        input_label = QLabel("Your message:")
        input_label.setStyleSheet("font-weight: bold;")
        input_layout.addWidget(input_label)

        self.message_input = QTextEdit()
        self.message_input.setPlaceholderText("Type your message here...")
        self.message_input.setMinimumHeight(100)
        input_layout.addWidget(self.message_input)

        button_layout = QHBoxLayout()
        self.send_btn = QPushButton("Send")
        self.send_btn.clicked.connect(self.send_message)
        self.clear_btn = QPushButton("Clear Chat")
        self.clear_btn.clicked.connect(self.clear_chat)

        button_layout.addWidget(self.send_btn)
        button_layout.addWidget(self.clear_btn)
        input_layout.addLayout(button_layout)

        input_layout.addStretch()
        main_layout.addWidget(input_container)

        # RIGHT SIDE: Conversation history
        conv_container = QWidget()
        conv_layout = QVBoxLayout(conv_container)
        conv_layout.setContentsMargins(5, 0, 0, 0)

        history_label = QLabel("Conversation:")
        history_label.setStyleSheet("font-weight: bold;")
        conv_layout.addWidget(history_label)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("QScrollArea { border: 1px solid #ccc; background-color: white; }")

        self.chat_display = QWidget()
        self.chat_layout = QVBoxLayout(self.chat_display)
        self.chat_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.chat_layout.setSpacing(10)
        self.scroll_area.setWidget(self.chat_display)

        conv_layout.addWidget(self.scroll_area)
        main_layout.addWidget(conv_container)

        # Set proportions: input 40%, conversation 60%
        main_layout.setStretch(0, 2)
        main_layout.setStretch(1, 3)

        # Limit total height of chat area
        chat_widget = QWidget()
        chat_widget.setLayout(main_layout)
        chat_widget.setMaximumHeight(200)
        layout.addWidget(chat_widget)

    def send_message(self):
        """Send message to AI"""
        message = self.message_input.toPlainText().strip()
        if not message:
            return

        self.message_input.clear()
        self.send_btn.setEnabled(False)

        # Add user message to display
        self.add_message("You", message, is_user=True)

        # Start AI processing in background
        self.ai_thread = AIFinderThread(message, self.conversation_history)
        self.ai_thread.response_ready.connect(self.on_response_ready)
        self.ai_thread.videos_found.connect(self.on_videos_found)
        self.ai_thread.error_occurred.connect(self.on_error)
        self.ai_thread.finished.connect(lambda: self.send_btn.setEnabled(True))
        self.ai_thread.start()

        # Add to conversation history
        self.conversation_history.append({"role": "user", "content": message})

    def on_response_ready(self, response):
        """Handle AI response"""
        self.add_message("AI", response, is_user=False)
        self.conversation_history.append({"role": "assistant", "content": response})

    def on_videos_found(self, videos):
        """Handle found videos"""
        if videos:
            self.add_message(
                "System",
                f"✓ Found {len(videos)} song(s)! Check the 'Songs to Compile' section below.",
                is_user=False
            )
            self.videos_loaded.emit(videos)
        else:
            self.add_message("System", "No videos found. Try being more specific.", is_user=False)

    def on_error(self, error_msg):
        """Handle errors"""
        self.add_message("System", f"Error: {error_msg}", is_user=False)

    def add_message(self, sender, text, is_user):
        """Add message to chat display"""
        message_frame = QFrame()
        message_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        message_frame.setMaximumWidth(800)

        if is_user:
            message_frame.setStyleSheet("""
                QFrame {
                    background-color: #1e3a5f;
                    border-radius: 8px;
                    padding: 10px;
                    margin: 5px;
                    border: 1px solid #4a90e2;
                }
                QLabel {
                    color: #ffffff;
                }
            """)
        else:
            message_frame.setStyleSheet("""
                QFrame {
                    background-color: #2d2d2d;
                    border-radius: 8px;
                    padding: 10px;
                    margin: 5px;
                    border: 1px solid #555555;
                }
                QLabel {
                    color: #e0e0e0;
                }
            """)

        message_layout = QVBoxLayout(message_frame)
        message_layout.setContentsMargins(5, 5, 5, 5)
        sender_label = QLabel(f"<b>{sender}:</b>")
        text_label = QLabel(text)
        text_label.setWordWrap(True)
        text_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        message_layout.addWidget(sender_label)
        message_layout.addWidget(text_label)

        # Add message to layout
        self.chat_layout.addWidget(message_frame)

        # Scroll to bottom after adding message
        self.scroll_area.verticalScrollBar().setValue(
            self.scroll_area.verticalScrollBar().maximum()
        )

    def clear_chat(self):
        """Clear chat history"""
        self.conversation_history = []
        while self.chat_layout.count() > 0:
            item = self.chat_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
