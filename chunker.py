import re
from typing import List
from langchain_core.documents import Document
from youtube_transcript_api import (
    YouTubeTranscriptApi,
    TranscriptsDisabled,
    NoTranscriptFound,
    CouldNotRetrieveTranscript
)
def extract_video_id(url: str) -> str:
    """Extracts the 11-character video ID from any standard YouTube URL."""
    pattern = r'(?:v=|\/|embed\/|youtu\.be\/)([0-9A-Za-z_-]{11})'
    match = re.search(pattern, url)
    if match:
        return match.group(1)
    raise ValueError(f"Invalid YouTube URL: {url}")

def format_timestamp(seconds: float) -> str:
    """Converts seconds (e.g. 75.0) into MM:SS (01:15) or HH:MM:SS format."""
    total_seconds = int(seconds)
    hours, remainder = divmod(total_seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def fetch_and_chunk_transcript(
    video_id: str, 
    target_duration_seconds: float = 30.0
) -> List[Document]:
    """
    Fetches transcripts for a video_id and groups them into 
    semantic chunks spanning ~target_duration_seconds.
    """
    # 1. Fetch raw subtitles list from YouTube
    api = YouTubeTranscriptApi()

    raw_transcript = api.fetch(video_id).to_raw_data()
    
    documents: List[Document] = []
    current_chunk_words: List[str] = []
    chunk_start_time: float = None
    accumulated_duration: float = 0.0

    # 2. Iterate through each subtitle slice
    for entry in raw_transcript:
        # Mark the start time when a new chunk begins
        if chunk_start_time is None:
            chunk_start_time = entry["start"]
        
        # Collect the spoken words and add to duration
        current_chunk_words.append(entry["text"])
        accumulated_duration += entry["duration"]  #duration of time spoken only

        # 3. Check if we reached our target duration window (e.g. 30 seconds)
        if accumulated_duration >= target_duration_seconds:
            # Combine individual lines into one clean paragraph
            combined_text = " ".join(current_chunk_words).replace("\n", " ").strip()
            
            # Create a LangChain Document with rich timestamp metadata
            doc = Document(
                page_content=combined_text,
                metadata={
                    "video_id": video_id,
                    "start_seconds": int(chunk_start_time),
                    "timestamp_str": format_timestamp(chunk_start_time)
                }
            )
            documents.append(doc)

            # Reset the temporary variables for the next bucket
            current_chunk_words = []
            chunk_start_time = None
            accumulated_duration = 0.0

    # 4. Handle remaining text after the loop finishes (the tail of the video)
    if current_chunk_words and chunk_start_time is not None:
        combined_text = " ".join(current_chunk_words).replace("\n", " ").strip()
        doc = Document(
            page_content=combined_text,
            metadata={
                "video_id": video_id,
                "start_seconds": int(chunk_start_time),
                "timestamp_str": format_timestamp(chunk_start_time)
            }
        )
        documents.append(doc)

    return documents


def safe_get_documents(video_url: str, target_duration_seconds: float = 30.0) -> List[Document]:
    """Phase 4: Safely processes a raw URL with full exception handling."""
    try:
        vid_id = extract_video_id(video_url)
        print(f"[Info] Fetching transcripts for video ID: {vid_id}")
        docs = fetch_and_chunk_transcript(vid_id, target_duration_seconds)
        return docs
    except ValueError as e:
        print(f"[Error] {e}")
        return []
    except (TranscriptsDisabled, NoTranscriptFound):
        print("[Error] This video does not have English or auto-generated subtitles enabled.")
        return []
    except CouldNotRetrieveTranscript as e:
        print(f"[Error] Could not retrieve transcript from YouTube: {e}")
        return []
    except Exception as e:
        print(f"[Error] Unexpected error occurred: {e}")
        return []


# --- Verification Test ---
if __name__ == "__main__":
    test_url = "https://www.youtube.com/watch?v=zjkBMFhNj_g"
    chunks = safe_get_documents(test_url, target_duration_seconds=30.0)
    
    print(f"\nTotal Chunks Created: {len(chunks)}")
    if chunks:
        print("\n--- First Chunk ---")
        print(f"Timestamp: {chunks[0].metadata['timestamp_str']} ({chunks[0].metadata['start_seconds']}s)")
        print(f"Text: {chunks[0].page_content[:120]}...")
        
        print("\n--- Second Chunk ---")
        print(f"Timestamp: {chunks[1].metadata['timestamp_str']} ({chunks[1].metadata['start_seconds']}s)")
        print(f"Text: {chunks[1].page_content[:120]}...")
        