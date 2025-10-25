from dotenv import load_dotenv
import os

load_dotenv(dotenv_path=".env")
api_key = os.getenv("YOUTUBE_API_KEY")
print("YOUTUBE KEY:", api_key)

from dotenv import load_dotenv
import os
from googleapiclient.discovery import build

load_dotenv()

api_key = os.getenv("YOUTUBE_API_KEY")
print("YOUTUBE KEY:", api_key)

youtube = build('youtube', 'v3', developerKey=api_key)

request = youtube.search().list(
    q="guided meditation mental health",
    part="snippet",
    maxResults=1
)

response = request.execute()

video_id = response['items'][0]['id']['videoId']
video_url = f"https://www.youtube.com/watch?v={video_id}"

print("Suggested Video:", video_url)
