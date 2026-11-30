"""Post character limits; explicit limits can override presets."""

PRESETS = {"x": 25000, "x-free": 280, "mastodon": 500, "bluesky": 300}
DEFAULT_LIMIT = PRESETS["x"]


def resolve(platform: str | None, limit: int | None) -> int:
    if limit is not None:
        if limit < 1:
            raise ValueError("post limit must be positive")
        return limit
    if platform == "custom":
        raise ValueError("the custom platform requires --limit")
    return PRESETS[platform] if platform else DEFAULT_LIMIT
