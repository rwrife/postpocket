"""Split and join version 1 post lines."""

import re

LINE = re.compile(r"pp:([0-9a-f]{12}):([1-9][0-9]*)/([1-9][0-9]*):([A-Za-z0-9_-]+)")


def plan(data_length: int, identifier: str, limit: int = 25000) -> tuple[int, int]:
    digits = 1
    while True:
        capacity = limit - len(f"pp:{identifier}:{'9' * digits}/{'9' * digits}:")
        if capacity <= 0:
            raise ValueError("post limit is too small for a chunk header")
        total = (data_length + capacity - 1) // capacity
        new_digits = len(str(total))
        if new_digits <= digits:
            break
        digits = new_digits
    return capacity, total


def split(data: str, identifier: str, limit: int = 25000) -> list[str]:
    capacity, total = plan(len(data), identifier, limit)
    return [f"pp:{identifier}:{index + 1}/{total}:{data[index * capacity:(index + 1) * capacity]}"
            for index in range(total)]


def join(posts: str) -> tuple[str, str, int]:
    chunks: dict[int, str] = {}
    identifier = None
    total = None
    for line in posts.splitlines():
        line = line.strip()
        if not line.startswith("pp:"):
            continue
        match = LINE.fullmatch(line)
        if not match:
            raise ValueError("invalid post line")
        current_id, seq_text, total_text, data = match.groups()
        seq, current_total = int(seq_text), int(total_text)
        if identifier is None:
            identifier, total = current_id, current_total
        if current_id != identifier or current_total != total:
            raise ValueError("inconsistent post ID or total")
        if seq > current_total:
            raise ValueError("post sequence exceeds total")
        if seq in chunks:
            raise ValueError(f"duplicate post sequence {seq}")
        chunks[seq] = data
    if identifier is None or total is None:
        raise ValueError("no post lines found")
    if len(chunks) != total:
        raise ValueError(f"missing posts: expected {total}, found {len(chunks)}")
    return identifier, "".join(chunks[i] for i in range(1, total + 1)), total
