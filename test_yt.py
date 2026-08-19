from youtube_transcript_api import YouTubeTranscriptApi
import re

def extract_video_id(url: str) -> str:
    patterns = [
        r'(?:v=|\/)([0-9A-Za-z_-]{11}).*',
        r'(?:embed\/)([0-9A-Za-z_-]{11})',
        r'(?:watch\?v=)([0-9A-Za-z_-]{11})'
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    raise ValueError("Invalid YouTube URL provided.")

# Test with a known video ID (e.g., 3Blue1Brown or a tech talk)
video_url = "https://www.youtube.com/watch?v=y3IEfRuUuVg"
video_id = extract_video_id(video_url)

transcript = YouTubeTranscriptApi().fetch(video_id, languages=['de'])

print("First 3 items:")
print(transcript.to_raw_data()[:3])








