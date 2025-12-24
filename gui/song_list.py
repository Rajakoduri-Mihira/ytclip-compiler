"""Widget for displaying and configuring song list"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QTableWidget, QTableWidgetItem, QSpinBox,
    QDoubleSpinBox, QHeaderView, QPushButton,
    QCheckBox, QMessageBox
)
from PyQt6.QtCore import Qt


class SongListWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.videos = []
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Global settings
        settings_layout = QHBoxLayout()

        # Default clip duration
        settings_layout.addWidget(QLabel("Default clip duration (seconds):"))
        self.default_duration = QSpinBox()
        self.default_duration.setMinimum(5)
        self.default_duration.setMaximum(600)
        self.default_duration.setValue(30)
        self.default_duration.valueChanged.connect(self.update_default_durations)
        settings_layout.addWidget(self.default_duration)

        settings_layout.addSpacing(20)

        # Fade duration
        settings_layout.addWidget(QLabel("Fade duration (seconds):"))
        self.fade_duration = QDoubleSpinBox()
        self.fade_duration.setMinimum(0.0)
        self.fade_duration.setMaximum(10.0)
        self.fade_duration.setValue(2.0)
        self.fade_duration.setSingleStep(0.5)
        settings_layout.addWidget(self.fade_duration)

        settings_layout.addStretch()
        layout.addLayout(settings_layout)

        # Song table
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "Include", "Title", "Duration", "Start (s)", "End (s)", "Clip Length", "Custom", "Delete"
        ])

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(7, QHeaderView.ResizeMode.ResizeToContents)

        layout.addWidget(self.table)

        # Clear list button
        clear_layout = QHBoxLayout()
        clear_layout.addStretch()
        self.clear_btn = QPushButton("Clear All Songs")
        self.clear_btn.clicked.connect(self.clear_all)
        clear_layout.addWidget(self.clear_btn)
        layout.addLayout(clear_layout)

    def set_videos(self, videos):
        """Replace the list of videos"""
        self.videos = videos
        self._populate_table()

    def add_videos(self, videos):
        """Add videos to the existing list"""
        self.videos.extend(videos)
        self._populate_table()

    def clear_all(self):
        """Clear all videos from the list"""
        reply = QMessageBox.question(
            self,
            "Clear All?",
            "Remove all songs from the list?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.videos = []
            self.table.setRowCount(0)

    def _populate_table(self):
        """Populate table with videos"""
        self.table.setRowCount(len(self.videos))

        for i, video in enumerate(self.videos):
            # Ensure duration is valid - handle None and 0
            raw_duration = video.get('duration', 0)
            if raw_duration is None or raw_duration == 0:
                duration = 180  # Default to 3 minutes if unknown
            else:
                duration = max(1, int(raw_duration))
            video['duration'] = duration

            # Include checkbox (column 0)
            include_check = QCheckBox()
            include_check.setChecked(True)  # Include by default
            include_check.stateChanged.connect(lambda state, row=i: self.toggle_include(row, state))
            widget = QWidget()
            layout_include = QHBoxLayout(widget)
            layout_include.addWidget(include_check)
            layout_include.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout_include.setContentsMargins(0, 0, 0, 0)
            self.table.setCellWidget(i, 0, widget)

            # Title (column 1)
            title_item = QTableWidgetItem(video['title'])
            title_item.setFlags(title_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(i, 1, title_item)

            # Duration (column 2)
            duration_item = QTableWidgetItem(f"{duration}s")
            duration_item.setFlags(duration_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(i, 2, duration_item)

            # Start time (column 3)
            start_spin = QSpinBox()
            start_spin.setMinimum(0)
            start_spin.setMaximum(max(1, duration))
            start_spin.setValue(0)
            start_spin.valueChanged.connect(lambda v, row=i: self.update_clip_length(row))
            self.table.setCellWidget(i, 3, start_spin)

            # End time (column 4)
            end_spin = QSpinBox()
            end_spin.setMinimum(1)
            end_spin.setMaximum(max(1, duration))
            end_spin.setValue(min(self.default_duration.value(), duration))
            end_spin.valueChanged.connect(lambda v, row=i: self.update_clip_length(row))
            self.table.setCellWidget(i, 4, end_spin)

            # Clip length (column 5, read-only)
            clip_length = min(self.default_duration.value(), video['duration'])
            length_item = QTableWidgetItem(f"{clip_length}s")
            length_item.setFlags(length_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(i, 5, length_item)

            # Custom checkbox (column 6)
            custom_check = QCheckBox()
            custom_check.setChecked(False)
            custom_check.stateChanged.connect(lambda state, row=i: self.toggle_custom(row))
            widget_custom = QWidget()
            layout_custom = QHBoxLayout(widget_custom)
            layout_custom.addWidget(custom_check)
            layout_custom.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout_custom.setContentsMargins(0, 0, 0, 0)
            self.table.setCellWidget(i, 6, widget_custom)

            # Delete button (column 7)
            delete_btn = QPushButton("✕")
            delete_btn.setMaximumWidth(30)
            delete_btn.setStyleSheet("QPushButton { color: red; font-weight: bold; }")
            delete_btn.clicked.connect(lambda checked, row=i: self.delete_row(row))
            widget_delete = QWidget()
            layout_delete = QHBoxLayout(widget_delete)
            layout_delete.addWidget(delete_btn)
            layout_delete.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout_delete.setContentsMargins(0, 0, 0, 0)
            self.table.setCellWidget(i, 7, widget_delete)

            # Store video data
            video['start'] = 0
            video['end'] = clip_length
            video['include'] = True

    def update_default_durations(self, value):
        """Update all non-custom clips to use default duration"""
        for i in range(self.table.rowCount()):
            custom_widget = self.table.cellWidget(i, 6)
            custom_check = custom_widget.layout().itemAt(0).widget()

            if not custom_check.isChecked():
                end_spin = self.table.cellWidget(i, 4)
                max_duration = self.videos[i]['duration']
                end_spin.setValue(min(value, max_duration))

    def toggle_custom(self, row):
        """Toggle custom timing for a row"""
        custom_widget = self.table.cellWidget(row, 6)
        custom_check = custom_widget.layout().itemAt(0).widget()

        start_spin = self.table.cellWidget(row, 3)
        end_spin = self.table.cellWidget(row, 4)

        if custom_check.isChecked():
            start_spin.setEnabled(True)
            end_spin.setEnabled(True)
        else:
            start_spin.setEnabled(False)
            end_spin.setEnabled(False)
            start_spin.setValue(0)
            end_spin.setValue(min(self.default_duration.value(), self.videos[row]['duration']))

    def update_clip_length(self, row):
        """Update the clip length display"""
        start_spin = self.table.cellWidget(row, 3)
        end_spin = self.table.cellWidget(row, 4)

        start = start_spin.value()
        end = end_spin.value()

        if end <= start:
            end = min(start + 1, self.videos[row]['duration'])
            end_spin.setValue(end)

        clip_length = end - start
        length_item = QTableWidgetItem(f"{clip_length}s")
        length_item.setFlags(length_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        self.table.setItem(row, 5, length_item)

        self.videos[row]['start'] = start
        self.videos[row]['end'] = end

    def toggle_include(self, row, state):
        """Toggle whether a video is included"""
        self.videos[row]['include'] = (state == Qt.CheckState.Checked.value)

    def get_video_configs(self):
        """Get video configurations with clip timings (only included videos)"""
        configs = []
        for i, video in enumerate(self.videos):
            # Check if video is included
            include_widget = self.table.cellWidget(i, 0)
            include_check = include_widget.layout().itemAt(0).widget()

            if not include_check.isChecked():
                continue  # Skip excluded videos

            start_spin = self.table.cellWidget(i, 3)
            end_spin = self.table.cellWidget(i, 4)

            config = {
                'url': video['url'],
                'title': video['title'],
                'duration': video['duration'],
                'start': start_spin.value(),
                'end': end_spin.value()
            }
            # Copy downloaded_path if it exists
            if 'downloaded_path' in video:
                config['downloaded_path'] = video['downloaded_path']

            configs.append(config)

        return configs

    def delete_row(self, row):
        """Delete a specific row from the table"""
        if row < len(self.videos):
            del self.videos[row]
            self._populate_table()

    def get_fade_duration(self):
        """Get fade duration in seconds"""
        return self.fade_duration.value()
