from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

from models import VideoMetadata


LOGGER = logging.getLogger(__name__)
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def get_youtube_service(client_secrets_file: Path, token_file: Path) -> Any:
    credentials: Credentials | None = None

    if token_file.exists():
        LOGGER.info("Loading YouTube OAuth token from %s", token_file)
        credentials = Credentials.from_authorized_user_file(str(token_file), SCOPES)

    if credentials and credentials.expired and credentials.refresh_token:
        LOGGER.info("Refreshing expired YouTube OAuth token")
        credentials.refresh(Request())

    if not credentials or not credentials.valid:
        if not client_secrets_file.exists():
            raise FileNotFoundError(
                f"YouTube client secrets file not found: {client_secrets_file}"
            )
        LOGGER.info("Starting YouTube OAuth browser flow")
        flow = InstalledAppFlow.from_client_secrets_file(str(client_secrets_file), SCOPES)
        credentials = flow.run_local_server(port=0)

    token_file.write_text(credentials.to_json(), encoding="utf-8")
    LOGGER.info("Saved YouTube OAuth token to %s", token_file)
    return build("youtube", "v3", credentials=credentials)


def upload_video(
    video_path: Path,
    metadata: VideoMetadata,
    client_secrets_file: Path,
    token_file: Path,
) -> dict[str, Any]:
    LOGGER.info("Preparing YouTube upload: %s", video_path)
    service = get_youtube_service(client_secrets_file, token_file)

    body = {
        "snippet": {
            "title": metadata.title,
            "description": metadata.description_with_hashtags,
            "tags": [tag.lstrip("#") for tag in metadata.hashtags],
            "categoryId": "22",
        },
        "status": {
            "privacyStatus": metadata.privacy,
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(str(video_path), chunksize=-1, resumable=True)

    try:
        request = service.videos().insert(
            part="snippet,status",
            body=body,
            media_body=media,
        )
        response = request.execute()
    except HttpError as exc:
        LOGGER.exception("YouTube upload failed with API error")
        raise RuntimeError(f"YouTube upload failed: {exc}") from exc
    except Exception:
        LOGGER.exception("YouTube upload failed unexpectedly")
        raise

    video_id = response.get("id")
    LOGGER.info("YouTube upload succeeded: video_id=%s", video_id)
    return {
        "success": True,
        "video_id": video_id,
        "url": f"https://www.youtube.com/watch?v={video_id}" if video_id else None,
        "raw_response": response,
    }
