from __future__ import annotations

import argparse
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from config import load_settings
from models import MetadataError, VideoMetadata


LOGGER = logging.getLogger(__name__)


def configure_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )


def load_metadata(meta_path: Path) -> VideoMetadata:
    if not meta_path.exists():
        raise FileNotFoundError(f"meta.json not found: {meta_path}")

    try:
        raw = json.loads(meta_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise MetadataError(f"meta.json is invalid JSON: {exc}") from exc

    if not isinstance(raw, dict):
        raise MetadataError("meta.json must be a JSON object")

    return VideoMetadata.from_dict(raw)


def ensure_video_exists(video_path: Path) -> None:
    if not video_path.exists():
        raise FileNotFoundError(f"video file not found: {video_path}")
    if not video_path.is_file():
        raise FileNotFoundError(f"video path is not a file: {video_path}")


def run_channel(
    channel_name: str,
    enabled: bool,
    action: Callable[[], dict[str, Any]],
) -> dict[str, Any]:
    if not enabled:
        LOGGER.info("Skipping %s because publishing is disabled in meta.json", channel_name)
        return {"success": False, "skipped": True, "reason": "disabled"}

    try:
        return action()
    except Exception as exc:
        LOGGER.exception("%s publishing failed", channel_name)
        return {
            "success": False,
            "skipped": False,
            "error": str(exc),
            "error_type": type(exc).__name__,
        }


def save_result(result_path: Path, result: dict[str, Any]) -> None:
    result_path.parent.mkdir(parents=True, exist_ok=True)
    result_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    LOGGER.info("Saved result: %s", result_path)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Upload one short video to YouTube Shorts and Instagram Reels."
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Project root containing input/, output/, and .env",
    )
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    configure_logging(args.verbose)

    project_root = args.project_root.resolve()
    video_path = project_root / "input" / "video.mp4"
    meta_path = project_root / "input" / "meta.json"
    result_path = project_root / "output" / "result.json"

    LOGGER.info("Project root: %s", project_root)

    try:
        ensure_video_exists(video_path)
        metadata = load_metadata(meta_path)
        settings = load_settings(project_root)
    except Exception as exc:
        LOGGER.exception("Input validation failed")
        result = {
            "success": False,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "error": str(exc),
            "error_type": type(exc).__name__,
        }
        save_result(result_path, result)
        return 1

    result: dict[str, Any] = {
        "success": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "input": {
            "video_path": str(video_path),
            "meta_path": str(meta_path),
            "title": metadata.title,
        },
        "youtube": run_channel(
            "YouTube",
            metadata.publish_youtube,
            lambda: upload_to_youtube(video_path, metadata, settings),
        ),
        "instagram": run_channel(
            "Instagram",
            metadata.publish_instagram,
            lambda: upload_to_instagram(metadata, settings),
        ),
    }
    result["success"] = bool(
        result["youtube"].get("success") or result["instagram"].get("success")
    )

    save_result(result_path, result)
    return 0 if result["success"] else 1


def upload_to_youtube(
    video_path: Path,
    metadata: VideoMetadata,
    settings: Any,
) -> dict[str, Any]:
    from youtube_uploader import upload_video

    return upload_video(
        video_path=video_path,
        metadata=metadata,
        client_secrets_file=settings.youtube_client_secrets_file,
        token_file=settings.youtube_token_file,
    )


def upload_to_instagram(
    metadata: VideoMetadata,
    settings: Any,
) -> dict[str, Any]:
    from instagram_uploader import publish_reel

    return publish_reel(
        metadata=metadata,
        user_id=settings.instagram_user_id,
        access_token=settings.instagram_access_token,
        video_url=settings.instagram_video_url,
        api_version=settings.instagram_graph_api_version,
    )


if __name__ == "__main__":
    raise SystemExit(main())
