"""Build a small self-contained, offline data URL."""

import base64
import gzip
from importlib.resources import files
import json
from pathlib import Path

MAX_URL_LENGTH = 200_000
PREFIX = "data:text/html;base64,"


def _literal(value: str) -> str:
    return json.dumps(value, ensure_ascii=True).replace("<", "\\u003c")


def create(source: Path) -> str:
    if source.is_dir():
        raise ValueError("data-url mode supports files, not folders")
    compressed = gzip.compress(source.read_bytes(), mtime=0)
    payload = base64.b64encode(compressed).decode("ascii")
    templates = files("postpocket").joinpath("templates")
    html = templates.joinpath("data_url.html").read_text(encoding="utf-8")
    license_text = templates.joinpath("fflate-LICENSE.txt").read_text(encoding="utf-8")
    library = templates.joinpath("fflate.js").read_text(encoding="utf-8")
    html = html.replace("/* FFLATE_LICENSE */", license_text.replace("*/", "* /"))
    html = html.replace("/* FFLATE_SOURCE */", library)
    html = html.replace("/* PAYLOAD */", _literal(payload))
    html = html.replace("/* FILENAME */", _literal(source.name))
    url = PREFIX + base64.b64encode(html.encode("utf-8")).decode("ascii")
    if len(url) > MAX_URL_LENGTH:
        raise ValueError(f"data URL is {len(url)} characters; maximum is {MAX_URL_LENGTH}")
    return url
