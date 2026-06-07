from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    youtube_client_secrets_file: Path
    youtube_token_file: Path
    instagram_graph_api_version: str
    instagram_access_token: str
    instagram_user_id: str
    instagram_video_url: str


def load_settings(project_root: Path) -> Settings:
    from dotenv import load_dotenv

    load_dotenv(project_root / ".env")

    return Settings(
        youtube_client_secrets_file=project_root / os.getenv(
            "YOUTUBE_CLIENT_SECRETS_FILE", "client_secrets.json"
        ),
        youtube_token_file=project_root / os.getenv("YOUTUBE_TOKEN_FILE", "token.json"),
        instagram_graph_api_version=os.getenv("INSTAGRAM_GRAPH_API_VERSION", "v25.0"),
        instagram_access_token=os.getenv("INSTAGRAM_ACCESS_TOKEN", ""),
        instagram_user_id=os.getenv("INSTAGRAM_USER_ID", ""),
        instagram_video_url=os.getenv("INSTAGRAM_VIDEO_URL", ""),
    )
