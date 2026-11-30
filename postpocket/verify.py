"""Inspect post lines and optionally verify an adjacent manifest."""

import base64
import binascii
import re
from pathlib import Path

from . import bundle, manifest

LINE = re.compile(r"pp:([0-9a-f]{12}):([1-9][0-9]*)/([1-9][0-9]*):(.*)")
DATA = re.compile(r"[A-Za-z0-9_-]+")


def inspect(posts_path: Path, *, password: str | None = None) -> tuple[list[str], int, bool]:
    errors = []
    chunks: dict[int, str] = {}
    identifier = None
    total = None
    for line_number, raw in enumerate(posts_path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line.startswith("pp:"):
            continue
        match = LINE.fullmatch(line)
        if match is None:
            errors.append(f"line {line_number}: malformed post")
            continue
        current_id, seq_text, total_text, data = match.groups()
        try:
            sequence, count = int(seq_text), int(total_text)
        except ValueError:
            errors.append(f"line {line_number}: invalid sequence or total")
            continue
        if identifier is None:
            identifier, total = current_id, count
        if current_id != identifier or count != total:
            errors.append(f"line {line_number}: inconsistent post ID or total")
            continue
        if sequence > count:
            errors.append(f"line {line_number}: sequence {sequence} exceeds total {count}")
            continue
        if sequence in chunks:
            errors.append(f"line {line_number}: duplicate sequence {sequence}")
        else:
            chunks[sequence] = data
        if not DATA.fullmatch(data):
            errors.append(f"line {line_number}: bad base64url data")

    if identifier is None or total is None:
        errors.append("no valid post lines found")
    else:
        missing = []
        next_sequence = 1
        for sequence in sorted(chunks):
            if sequence > next_sequence:
                missing.append(_range(next_sequence, sequence - 1))
            next_sequence = sequence + 1
        if next_sequence <= total:
            missing.append(_range(next_sequence, total))
        if missing:
            errors.append(f"missing sequence numbers: {', '.join(missing)}")
        if len(chunks) != total:
            errors.append(f"chunk count mismatch: expected {total}, found {len(chunks)}")

    manifest_path = posts_path.parent / "manifest.json"
    try:
        manifest_text = manifest_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        manifest_text = None
    metadata = None
    if manifest_text is not None:
        try:
            metadata = manifest.parse(manifest_text)
        except ValueError as exc:
            errors.append(f"manifest: {exc}")
    elif password is not None:
        errors.append("a manifest is required to verify an encrypted bundle")

    if not errors:
        encoded = "".join(chunks[i] for i in range(1, total + 1))
        try:
            base64.b64decode(encoded + "=" * (-len(encoded) % 4), altchars=b"-_", validate=True)
        except (binascii.Error, ValueError):
            errors.append("bad base64url data")
        if not errors and metadata is not None:
            try:
                decoded, digest_data = bundle.decode_payload(encoded, metadata, password)
                errors.extend(f"manifest integrity check failed: {error}"
                              for error in manifest.problems(metadata, identifier, total, decoded,
                                                             digest_data=digest_data))
            except ValueError as exc:
                errors.append(str(exc))
    return errors, len(chunks), manifest_text is not None


def _range(first: int, last: int) -> str:
    return str(first) if first == last else f"{first}-{last}"
