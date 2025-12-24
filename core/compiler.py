"""Main compiler for downloading and combining clips"""
import os
import subprocess
from pathlib import Path
from PyQt6.QtCore import QObject, pyqtSignal, QThread
import yt_dlp
import ffmpeg


class DownloadThread(QThread):
    """Background thread for downloading videos"""
    progress = pyqtSignal(int, str)
    complete = pyqtSignal(int, int)  # (successful_count, total_count)
    error = pyqtSignal(str)

    def __init__(self, videos, download_dir):
        super().__init__()
        self.videos = videos
        self.download_dir = download_dir

    def run(self):
        try:
            os.makedirs(self.download_dir, exist_ok=True)

            successful_downloads = 0
            failed_videos = []

            for i, video in enumerate(self.videos):
                self.progress.emit(
                    int((i / len(self.videos)) * 100),
                    f"Downloading: {video['title']}"
                )

                # Use a safe filename based on index
                video_id = video.get('id', f'video{i}')
                output_path = os.path.join(
                    self.download_dir,
                    f"{i:03d}_{video_id}.%(ext)s"
                )

                ydl_opts = {
                    'format': 'bestaudio[ext=m4a]/bestaudio/best',
                    'outtmpl': output_path,
                    'quiet': True,
                    'no_warnings': True,
                    'retries': 10,
                    'fragment_retries': 10,
                    'extractor_retries': 3,
                    'http_chunk_size': 10485760,  # 10MB chunks
                }

                try:
                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        ydl.download([video['url']])

                    # Look for downloaded file with prefix matching the index
                    downloaded_files = list(Path(self.download_dir).glob(f"{i:03d}_*"))
                    # Filter out directories and temp files
                    downloaded_files = [f for f in downloaded_files if f.is_file() and not f.name.endswith('.part')]

                    if downloaded_files:
                        video['downloaded_path'] = str(downloaded_files[0])
                        successful_downloads += 1
                    else:
                        failed_videos.append(video['title'])
                        print(f"Warning: No file downloaded for {video['title']}")
                except Exception as e:
                    failed_videos.append(video['title'])
                    print(f"Warning: Failed to download {video['title']}: {str(e)}")
                    continue

            if successful_downloads == 0:
                self.error.emit("All downloads failed. Please check the videos and try again.")
            else:
                status_msg = f"Downloaded {successful_downloads}/{len(self.videos)} videos"
                if failed_videos:
                    status_msg += f" ({len(failed_videos)} failed)"
                self.progress.emit(100, status_msg)
                self.complete.emit(successful_downloads, len(self.videos))

        except Exception as e:
            self.error.emit(f"Download error: {str(e)}")


class CompileThread(QThread):
    """Background thread for compiling clips"""
    progress = pyqtSignal(int, str)
    complete = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, videos, output_file, fade_duration):
        super().__init__()
        self.videos = videos
        self.output_file = output_file
        self.fade_duration = fade_duration

    def run(self):
        try:
            temp_dir = "downloads/temp_clips"
            os.makedirs(temp_dir, exist_ok=True)

            self.progress.emit(10, "Extracting clips...")

            # Determine output format from file extension
            output_ext = os.path.splitext(self.output_file)[1].lower()
            is_m4a = output_ext == '.m4a'

            # Set codec and temp file extension based on output format
            if is_m4a:
                codec = 'aac'
                temp_ext = 'm4a'
            else:
                codec = 'libmp3lame'
                temp_ext = 'mp3'

            clip_files = []
            skipped_videos = []

            for i, video in enumerate(self.videos):
                if 'downloaded_path' not in video:
                    skipped_videos.append(video['title'])
                    print(f"Skipping {video['title']} - not downloaded")
                    continue

                clip_path = os.path.join(temp_dir, f"clip_{i:03d}.{temp_ext}")

                self.progress.emit(
                    10 + int((i / len(self.videos)) * 40),
                    f"Extracting clip {i+1}/{len(self.videos)}"
                )

                duration = video['end'] - video['start']

                try:
                    (
                        ffmpeg
                        .input(video['downloaded_path'], ss=video['start'])
                        .output(clip_path, t=duration, acodec=codec, audio_bitrate='192k')
                        .overwrite_output()
                        .run(quiet=True, capture_stdout=True, capture_stderr=True)
                    )
                    clip_files.append(clip_path)
                except ffmpeg.Error as e:
                    print(f"Failed to extract clip from {video['title']}: {e.stderr.decode()}")
                    skipped_videos.append(video['title'])
                    continue

            if not clip_files:
                raise Exception("No clips were successfully extracted.")

            self.progress.emit(60, "Combining clips...")

            if len(clip_files) == 1:
                import shutil
                shutil.copy(clip_files[0], self.output_file)
            else:
                self._combine_with_crossfade(clip_files, self.output_file, codec)

            self.progress.emit(100, "Compilation complete!")
            self.complete.emit(self.output_file)

        except Exception as e:
            self.error.emit(f"Compilation error: {str(e)}")

    def _combine_with_crossfade(self, clip_files, output_file, codec):
        """Combine clips with crossfade using ffmpeg"""
        if self.fade_duration <= 0:
            concat_file = "downloads/temp_clips/concat.txt"
            with open(concat_file, 'w') as f:
                for clip in clip_files:
                    f.write(f"file '{os.path.abspath(clip)}'\n")

            try:
                (
                    ffmpeg
                    .input(concat_file, format='concat', safe=0)
                    .output(output_file, acodec=codec, audio_bitrate='192k')
                    .overwrite_output()
                    .run(quiet=True, capture_stdout=True, capture_stderr=True)
                )
            except ffmpeg.Error as e:
                raise Exception(f"Failed to combine clips: {e.stderr.decode()}")
        else:
            filter_complex = []
            inputs = []

            for clip in clip_files:
                inputs.append(ffmpeg.input(clip))

            if len(inputs) == 2:
                filter_complex = f"[0][1]acrossfade=d={self.fade_duration}[out]"
                stream = ffmpeg.filter([inputs[0], inputs[1]], 'acrossfade', d=self.fade_duration)
                stream = ffmpeg.output(stream, output_file, acodec=codec, audio_bitrate='192k')
            else:
                result = inputs[0]
                for i in range(1, len(inputs)):
                    result = ffmpeg.filter([result, inputs[i]], 'acrossfade', d=self.fade_duration)

                stream = ffmpeg.output(result, output_file, acodec=codec, audio_bitrate='192k')

            try:
                stream.overwrite_output().run(quiet=True, capture_stdout=True, capture_stderr=True)
            except ffmpeg.Error as e:
                raise Exception(f"Failed to crossfade clips: {e.stderr.decode()}")


class ClipCompiler(QObject):
    """Main compiler coordinating downloads and compilation"""
    progress_update = pyqtSignal(int)
    status_update = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    download_complete = pyqtSignal(int, int)  # (successful_count, total_count)
    compilation_complete = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.videos = []
        self.download_thread = None
        self.compile_thread = None

    def download_clips(self, videos):
        """Start downloading clips"""
        self.videos = videos
        self.download_thread = DownloadThread(videos, "downloads")
        self.download_thread.progress.connect(self._on_download_progress)
        self.download_thread.complete.connect(self._on_download_complete)
        self.download_thread.error.connect(self.error_occurred)
        self.download_thread.start()

    def compile_audio(self, output_file, fade_duration):
        """Start compiling audio (backward compatibility)"""
        self.compile_thread = CompileThread(self.videos, output_file, fade_duration)
        self.compile_thread.progress.connect(self._on_compile_progress)
        self.compile_thread.complete.connect(self._on_compile_complete)
        self.compile_thread.error.connect(self.error_occurred)
        self.compile_thread.start()

    def compile_audio_with_videos(self, videos, output_file, fade_duration):
        """Start compiling audio with specific video list"""
        self.compile_thread = CompileThread(videos, output_file, fade_duration)
        self.compile_thread.progress.connect(self._on_compile_progress)
        self.compile_thread.complete.connect(self._on_compile_complete)
        self.compile_thread.error.connect(self.error_occurred)
        self.compile_thread.start()

    def _on_download_progress(self, percent, status):
        self.progress_update.emit(percent)
        self.status_update.emit(status)

    def _on_download_complete(self, successful_count, total_count):
        self.download_complete.emit(successful_count, total_count)

    def _on_compile_progress(self, percent, status):
        self.progress_update.emit(percent)
        self.status_update.emit(status)

    def _on_compile_complete(self, output_file):
        self.compilation_complete.emit(output_file)
