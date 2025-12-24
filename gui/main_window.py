"""Main application window"""
import traceback
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QPushButton, QLabel, QProgressBar,
    QMessageBox, QFileDialog
)
from PyQt6.QtCore import Qt, pyqtSignal
from gui.url_tab import URLTab
from gui.chat_tab import ChatTab
from gui.song_list import SongListWidget
from core.compiler import ClipCompiler


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.compiler = ClipCompiler()
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("YouTube Clip Compiler")
        self.setMinimumSize(900, 700)

        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        # Tab widget for URL input and AI chat
        self.tab_widget = QTabWidget()
        self.url_tab = URLTab()
        self.chat_tab = ChatTab()

        self.tab_widget.addTab(self.url_tab, "Playlist URL")
        self.tab_widget.addTab(self.chat_tab, "AI Song Finder")

        layout.addWidget(self.tab_widget)

        # Connect signals
        self.url_tab.videos_loaded.connect(self.on_videos_loaded)
        self.chat_tab.videos_loaded.connect(self.on_videos_loaded)

        # Song list section
        list_label = QLabel("Songs to Compile:")
        list_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(list_label)

        self.song_list = SongListWidget()
        layout.addWidget(self.song_list)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        # Status label
        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: #666; font-style: italic;")
        layout.addWidget(self.status_label)

        # Action buttons
        button_layout = QHBoxLayout()

        self.download_btn = QPushButton("Download Clips")
        self.download_btn.setEnabled(False)
        self.download_btn.clicked.connect(self.download_clips)
        button_layout.addWidget(self.download_btn)

        self.compile_btn = QPushButton("Compile Final Audio")
        self.compile_btn.setEnabled(False)
        self.compile_btn.clicked.connect(self.compile_audio)
        button_layout.addWidget(self.compile_btn)

        button_layout.addStretch()
        layout.addLayout(button_layout)

        # Connect compiler signals
        self.compiler.progress_update.connect(self.on_progress_update)
        self.compiler.status_update.connect(self.on_status_update)
        self.compiler.error_occurred.connect(self.on_error)
        self.compiler.download_complete.connect(self.on_download_complete)
        self.compiler.compilation_complete.connect(self.on_compilation_complete)

    def on_videos_loaded(self, videos):
        """Handle loaded videos from either tab"""
        try:
            # Ask user whether to replace or add to existing list
            if self.song_list.videos:
                reply = QMessageBox.question(
                    self,
                    "Add or Replace?",
                    f"You have {len(self.song_list.videos)} song(s) already.\n\n"
                    f"Add {len(videos)} new song(s) to the list, or replace existing songs?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel,
                    QMessageBox.StandardButton.Yes
                )

                if reply == QMessageBox.StandardButton.Cancel:
                    return
                elif reply == QMessageBox.StandardButton.Yes:
                    # Yes = Add
                    self.song_list.add_videos(videos)
                    self.status_label.setText(f"Added {len(videos)} video(s). Total: {len(self.song_list.videos)}")
                else:
                    # No = Replace
                    self.song_list.set_videos(videos)
                    self.status_label.setText(f"Loaded {len(videos)} video(s)")
            else:
                self.song_list.set_videos(videos)
                self.status_label.setText(f"Loaded {len(videos)} video(s)")

            self.download_btn.setEnabled(True)
        except Exception as e:
            print(f"Error in on_videos_loaded: {e}")
            print(traceback.format_exc())
            QMessageBox.critical(self, "Error", f"Failed to load videos: {str(e)}")

    def download_clips(self):
        """Start downloading clips"""
        try:
            videos = self.song_list.get_video_configs()
            if not videos:
                QMessageBox.warning(self, "No Videos", "No videos to download.")
                return

            # Ask if user wants to clear old downloads
            from pathlib import Path
            existing_files = list(Path("downloads").glob("*.m4a")) + list(Path("downloads").glob("*.mp3")) + list(Path("downloads").glob("*.mp4"))
            if existing_files:
                reply = QMessageBox.question(
                    self,
                    "Clear Old Downloads?",
                    f"Found {len(existing_files)} existing downloaded file(s).\n\n"
                    "Clear old downloads before starting new download?\n"
                    "(Recommended to avoid mixing sessions)",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.Yes
                )

                if reply == QMessageBox.StandardButton.Yes:
                    import shutil
                    for file in existing_files:
                        file.unlink()
                    # Also clear temp clips
                    temp_dir = Path("downloads/temp_clips")
                    if temp_dir.exists():
                        shutil.rmtree(temp_dir)

            self.progress_bar.setVisible(True)
            self.progress_bar.setValue(0)
            self.download_btn.setEnabled(False)
            self.compile_btn.setEnabled(False)

            self.compiler.download_clips(videos)
        except Exception as e:
            print(f"Error in download_clips: {e}")
            print(traceback.format_exc())
            self.progress_bar.setVisible(False)
            self.download_btn.setEnabled(True)
            QMessageBox.critical(self, "Error", f"Failed to start download: {str(e)}")

    def compile_audio(self):
        """Compile downloaded clips into final audio"""
        try:
            # Get currently selected (included) videos from the table
            videos = self.song_list.get_video_configs()

            if not videos:
                QMessageBox.warning(self, "No Videos", "No videos are included for compilation.")
                return

            # Check if any have been downloaded
            has_downloads = any('downloaded_path' in v for v in videos)
            if not has_downloads:
                QMessageBox.warning(
                    self,
                    "No Downloads",
                    "None of the selected videos have been downloaded yet.\n"
                    "Please download clips first."
                )
                return

            fade_duration = self.song_list.get_fade_duration()

            output_file, _ = QFileDialog.getSaveFileName(
                self,
                "Save Compiled Audio",
                "output/compilation.m4a",
                "M4A Audio (*.m4a);;MP3 Audio (*.mp3)"
            )

            if not output_file:
                return

            self.progress_bar.setVisible(True)
            self.progress_bar.setValue(0)
            self.compile_btn.setEnabled(False)
            self.download_btn.setEnabled(False)

            # Use the filtered video list for compilation
            self.compiler.compile_audio_with_videos(videos, output_file, fade_duration)
        except Exception as e:
            print(f"Error in compile_audio: {e}")
            print(traceback.format_exc())
            self.progress_bar.setVisible(False)
            self.compile_btn.setEnabled(True)
            self.download_btn.setEnabled(True)
            QMessageBox.critical(self, "Error", f"Failed to start compilation: {str(e)}")

    def on_progress_update(self, value):
        """Update progress bar"""
        self.progress_bar.setValue(value)

    def on_status_update(self, status):
        """Update status label"""
        self.status_label.setText(status)

    def on_error(self, error_msg):
        """Handle errors"""
        self.progress_bar.setVisible(False)
        self.download_btn.setEnabled(True)
        QMessageBox.critical(self, "Error", error_msg)

    def on_download_complete(self, downloaded_count, total_count):
        """Handle download completion"""
        self.progress_bar.setVisible(False)
        self.download_btn.setEnabled(True)

        # Copy downloaded_path info from compiler.videos back to song_list.videos
        for i, video in enumerate(self.compiler.videos):
            if i < len(self.song_list.videos) and 'downloaded_path' in video:
                self.song_list.videos[i]['downloaded_path'] = video['downloaded_path']

        if downloaded_count > 0:
            self.compile_btn.setEnabled(True)
            if downloaded_count < total_count:
                failed_count = total_count - downloaded_count
                QMessageBox.warning(
                    self,
                    "Partial Success",
                    f"Downloaded {downloaded_count} out of {total_count} videos.\n\n"
                    f"{failed_count} video(s) were unavailable or failed to download.\n"
                    f"You can still compile the successfully downloaded clips."
                )
            else:
                QMessageBox.information(self, "Success", f"All {downloaded_count} clips downloaded successfully!")
        else:
            QMessageBox.critical(
                self,
                "Download Failed",
                "No videos could be downloaded. Please check the URLs and try again."
            )

    def on_compilation_complete(self, output_file):
        """Handle compilation completion"""
        self.progress_bar.setVisible(False)
        self.download_btn.setEnabled(True)
        self.compile_btn.setEnabled(True)
        self.status_label.setText(f"Compilation saved to: {output_file}")

        # Show success message with cleanup options
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setWindowTitle("Compilation Complete!")
        msg.setText(f"Your compilation has been saved to:\n{output_file}")
        msg.setInformativeText("What would you like to do with the downloaded clips?")

        delete_btn = msg.addButton("Delete Clips", QMessageBox.ButtonRole.DestructiveRole)
        archive_btn = msg.addButton("Move to Archive Folder", QMessageBox.ButtonRole.ActionRole)
        keep_btn = msg.addButton("Keep Clips", QMessageBox.ButtonRole.RejectRole)

        msg.exec()

        clicked = msg.clickedButton()
        if clicked == delete_btn:
            self.cleanup_clips(delete=True)
        elif clicked == archive_btn:
            self.cleanup_clips(archive=True)

    def cleanup_clips(self, delete=False, archive=False):
        """Clean up downloaded clips"""
        import os
        import shutil
        from pathlib import Path

        downloads_dir = Path("downloads")

        if delete:
            # Delete all downloaded files
            for file in downloads_dir.glob("*.m4a"):
                file.unlink()
            for file in downloads_dir.glob("*.mp3"):
                file.unlink()
            for file in downloads_dir.glob("*.mp4"):
                file.unlink()

            # Delete temp clips
            temp_dir = downloads_dir / "temp_clips"
            if temp_dir.exists():
                shutil.rmtree(temp_dir)

            QMessageBox.information(self, "Cleanup", "Downloaded clips have been deleted.")

        elif archive:
            # Move to archive folder
            archive_dir = Path("archive")
            archive_dir.mkdir(exist_ok=True)

            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            session_dir = archive_dir / timestamp
            session_dir.mkdir(exist_ok=True)

            for file in downloads_dir.glob("*.m4a"):
                shutil.move(str(file), str(session_dir / file.name))
            for file in downloads_dir.glob("*.mp3"):
                shutil.move(str(file), str(session_dir / file.name))
            for file in downloads_dir.glob("*.mp4"):
                shutil.move(str(file), str(session_dir / file.name))

            # Delete temp clips
            temp_dir = downloads_dir / "temp_clips"
            if temp_dir.exists():
                shutil.rmtree(temp_dir)

            QMessageBox.information(
                self,
                "Archived",
                f"Clips have been moved to:\n{session_dir}"
            )
