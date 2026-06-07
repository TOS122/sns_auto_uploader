from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class MetadataError(ValueError):
    pass


@dataclass(frozen=True)
class VideoMetadata:
    title: str
    description: str
    hashtags: list[str]
    privacy: str
    publish_youtube: bool
    publish_instagram: bool

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "VideoMetadata":
        required_fields = {
            "title",
            "description",
            "hashtags",
            "privacy",
            "publish_youtube",
            "publish_instagram",
        }
        missing_fields = sorted(required_fields - raw.keys())
        if missing_fields:
            raise MetadataError(f"meta.json is missing fields: {', '.join(missing_fields)}")

        title = raw["title"]
        description = raw["description"]
        hashtags = raw["hashtags"]
        privacy = raw["privacy"]
        publish_youtube = raw["publish_youtube"]
        publish_instagram = raw["publish_instagram"]

        if not isinstance(title, str) or not title.strip():
            raise MetadataError("title must be a non-empty string")
        if not isinstance(description, str):
            raise MetadataError("description must be a string")
        if not isinstance(hashtags, list) or not all(
            isinstance(tag, str) for tag in hashtags
        ):
            raise MetadataError("hashtags must be a list of strings")
        if privacy not in {"private", "public", "unlisted"}:
            raise MetadataError("privacy must be one of: private, public, unlisted")
        if not isinstance(publish_youtube, bool):
            raise MetadataError("publish_youtube must be a boolean")
        if not isinstance(publish_instagram, bool):
            raise MetadataError("publish_instagram must be a boolean")

        return cls(
            title=title.strip(),
            description=description,
            hashtags=hashtags,
            privacy=privacy,
            publish_youtube=publish_youtube,
            publish_instagram=publish_instagram,
        )

    @property
    def description_with_hashtags(self) -> str:
        normalized_tags = [tag if tag.startswith("#") else f"#{tag}" for tag in self.hashtags]
        if not normalized_tags:
            return self.description
        return f"{self.description}\n\n{' '.join(normalized_tags)}".strip()
