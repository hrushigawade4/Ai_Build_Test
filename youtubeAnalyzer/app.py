# app.py
from flask import Flask, request, jsonify
from googleapiclient.discovery import build
import os
from urllib.parse import urlparse

app = Flask(__name__)

# Replace with your YouTube Data API Key
YOUTUBE_API_KEY = 'AIzaSyC8kpxNfrx5MP3onFPijdFDEm3t5n7KKTc'
youtube = build('youtube', 'v3', developerKey=YOUTUBE_API_KEY)

def extract_channel_id(channel_url):
    parsed_url = urlparse(channel_url)
    if "@"+parsed_url.path.split("/")[-1] in parsed_url.path:
        # It's a handle like https://www.youtube.com/@handle
        search_response = youtube.search().list(
            q=parsed_url.path.split("/")[-1],
            type="channel",
            part="id",
            maxResults=1
        ).execute()
        return search_response["items"][0]["id"]["channelId"]
    elif "channel" in parsed_url.path:
        return parsed_url.path.split("/")[-1]
    else:
        return None

@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.get_json()
    channel_url = data.get("channelUrl")
    channel_id = extract_channel_id(channel_url)

    if not channel_id:
        return jsonify({"error": "Invalid YouTube channel URL"}), 400

    # Get channel info
    channel_response = youtube.channels().list(
        part="snippet,statistics,contentDetails",
        id=channel_id
    ).execute()

    channel = channel_response['items'][0]
    snippet = channel['snippet']
    stats = channel['statistics']

    result = {
        "name": snippet['title'],
        "avatar": snippet['thumbnails']['default']['url'],
        "startDate": snippet['publishedAt'],
        "subscribers": stats.get("subscriberCount", "0"),
        "videoCount": stats.get("videoCount", "0"),
        "viewCount": stats.get("viewCount", "0"),
        "score": 80,
        "suggestions": [
            {"type": "warning", "text": "Improve your video thumbnails."},
            {"type": "danger", "text": "Try uploading more consistently."},
            {"type": "success", "text": "Channel has good overall engagement."}
        ],
        "topVideos": [],
        "viewData": {
            "labels": [],
            "data": []
        }
    }

    # Now get uploads playlist
    uploads_playlist = channel['contentDetails']['relatedPlaylists']['uploads']
    playlist_items = youtube.playlistItems().list(
        playlistId=uploads_playlist,
        part="snippet,contentDetails",
        maxResults=50
    ).execute()

    video_ids = [item['contentDetails']['videoId'] for item in playlist_items['items']]
    video_stats = youtube.videos().list(
        part="statistics,snippet",
        id=",".join(video_ids)
    ).execute()

    top_videos = sorted(video_stats['items'], key=lambda v: int(v['statistics'].get('viewCount', 0)), reverse=True)[:5]
    result['topVideos'] = [{
        "title": v['snippet']['title'],
        "thumbnail": v['snippet']['thumbnails']['medium']['url'],
        "views": v['statistics']['viewCount'],
        "date": v['snippet']['publishedAt'][:10]
    } for v in top_videos]

    return jsonify(result)

if __name__ == "__main__":
    app.run(debug=True)
