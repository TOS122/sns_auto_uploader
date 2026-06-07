from __future__ import annotations

import logging
import time
from typing import Any

import requests

from models import VideoMetadata


LOGGER = logging.getLogger(__name__)


def graph_api_base_url(api_version: str) -> str:
    version = api_version.strip().lstrip("/")
    return f"https://graph.facebook.com/{version}"


def create_media_container(
    user_id: str,
    access_token: str,
    video_url: str,
    caption: str,
    api_version: str,
) -> str:
    endpoint = f"{graph_api_base_url(api_version)}/{user_id}/media"
    payload = {
        "media_type": "REELS",
        "video_url": video_url,
        "caption": caption,
        "access_token": access_token,
    }

    LOGGER.info("Creating Instagram media container")
    response = requests.post(endpoint, data=payload, timeout=30)
    response.raise_for_status()
    data = response.json()

    container_id = data.get("id")
    if not container_id:
        raise RuntimeError(f"Instagram did not return a media container id: {data}")

    LOGGER.info("Instagram media container created: container_id=%s", container_id)
    return container_id


def wait_for_container_ready(
    container_id: str,
    access_token: str,
    api_version: str,
    max_attempts: int = 20,
    interval_seconds: int = 15,
) -> dict[str, Any]:
    endpoint = f"{graph_api_base_url(api_version)}/{container_id}"
    params = {
        "fields": "status_code,status",
        "access_token": access_token,
    }

    for attempt in range(1, max_attempts + 1):
        LOGGER.info(
            "Checking Instagram container status: container_id=%s attempt=%s/%s",
            container_id,
            attempt,
            max_attempts,
        )
        response = requests.get(endpoint, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        status_code = data.get("status_code")

        if status_code == "FINISHED":
            LOGGER.info("Instagram container is ready: container_id=%s", container_id)
            return data
        if status_code == "ERROR":
            raise RuntimeError(f"Instagram media container processing failed: {data}")

        time.sleep(interval_seconds)

    raise TimeoutError(
        f"Instagram media container was not ready after {max_attempts} attempts"
    )


def publish_media(
    user_id: str,
    access_token: str,
    container_id: str,
    api_version: str,
) -> dict[str, Any]:
    endpoint = f"{graph_api_base_url(api_version)}/{user_id}/media_publish"
    payload = {
        "creation_id": container_id,
        "access_token": access_token,
    }

    LOGGER.info("Publishing Instagram Reels media: container_id=%s", container_id)
    response = requests.post(endpoint, data=payload, timeout=30)
    response.raise_for_status()
    data = response.json()

    media_id = data.get("id")
    if not media_id:
        raise RuntimeError(f"Instagram did not return a published media id: {data}")

    LOGGER.info("Instagram Reels publish succeeded: media_id=%s", media_id)
    return data


def publish_reel(
    metadata: VideoMetadata,
    user_id: str,
    access_token: str,
    video_url: str,
    api_version: str = "v25.0",
) -> dict[str, Any]:
    if not user_id:
        raise ValueError("INSTAGRAM_USER_ID is not set")
    if not access_token:
        raise ValueError("INSTAGRAM_ACCESS_TOKEN is not set")
    if not video_url:
        raise ValueError("INSTAGRAM_VIDEO_URL is not set")

    caption = metadata.description_with_hashtags

    try:
        container_id = create_media_container(
            user_id=user_id,
            access_token=access_token,
            video_url=video_url,
            caption=caption,
            api_version=api_version,
        )
        status = wait_for_container_ready(
            container_id=container_id,
            access_token=access_token,
            api_version=api_version,
        )
        publish_response = publish_media(
            user_id=user_id,
            access_token=access_token,
            container_id=container_id,
            api_version=api_version,
        )
    except requests.HTTPError as exc:
        response_text = exc.response.text if exc.response is not None else ""
        LOGGER.exception("Instagram Graph API request failed: %s", response_text)
        raise RuntimeError(f"Instagram publish failed: {response_text}") from exc
    except Exception:
        LOGGER.exception("Instagram publish failed unexpectedly")
        raise

    return {
        "success": True,
        "container_id": container_id,
        "status": status,
        "media_id": publish_response.get("id"),
        "raw_response": publish_response,
    }
