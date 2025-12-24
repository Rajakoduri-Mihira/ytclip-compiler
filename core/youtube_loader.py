"""YouTube video loading and searching using yt-dlp"""
import yt_dlp


class YouTubeLoader:
    def __init__(self):
        self.ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': True,
        }

    def load_from_url(self, url):
        """
        Load videos from a YouTube URL (playlist or single video)
        Returns list of video info dictionaries
        """
        videos = []

        with yt_dlp.YoutubeDL(self.ydl_opts) as ydl:
            try:
                info = ydl.extract_info(url, download=False)

                if 'entries' in info:
                    for entry in info['entries']:
                        if entry:
                            videos.append(self._extract_video_info(entry))
                else:
                    videos.append(self._extract_video_info(info))

            except Exception as e:
                raise Exception(f"Failed to load videos: {str(e)}")

        return videos

    def search_videos(self, queries):
        """
        Search YouTube for videos based on query strings
        Returns list of video info dictionaries
        """
        videos = []

        for query in queries:
            try:
                search_url = f"ytsearch1:{query}"
                with yt_dlp.YoutubeDL(self.ydl_opts) as ydl:
                    info = ydl.extract_info(search_url, download=False)

                    if 'entries' in info and info['entries']:
                        for entry in info['entries']:
                            if entry:
                                videos.append(self._extract_video_info(entry))
            except Exception as e:
                print(f"Failed to search for '{query}': {str(e)}")
                continue

        return videos

    def _extract_video_info(self, entry):
        """Extract relevant info from yt-dlp entry"""
        video_id = entry.get('id', '')
        url = entry.get('url', '') or f"https://www.youtube.com/watch?v={video_id}"

        return {
            'id': video_id,
            'url': url,
            'title': entry.get('title', 'Unknown Title'),
            'duration': entry.get('duration', 0),
            'uploader': entry.get('uploader', 'Unknown'),
        }
