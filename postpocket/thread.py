"""Format independently pasteable, character-counted thread posts."""

from . import chunker

INTRO = ("Postpocket: rebuild this file offline. Open decoder.html and paste "
         "manifest.json and the following chunks. Compose: "
         "https://x.com/compose?text=Postpocket%20thread")


def plan(data_length: int, identifier: str, limit: int) -> tuple[int, int]:
    digits = 1
    while True:
        widest = "9" * digits
        count_width = "9" * len(str(limit))
        overhead = len(f"[{widest}/{widest} | {count_width} chars]\n")
        chunk_limit = limit - overhead
        _, chunks = chunker.plan(data_length, identifier, chunk_limit)
        required_digits = len(str(chunks + 1))
        if required_digits <= digits:
            break
        digits = required_digits
    intro = format_post(1, chunks + 1, INTRO)
    if len(intro) > limit:
        raise ValueError(f"post limit {limit} is too small for the decoder intro ({len(intro)} characters)")
    return chunk_limit, chunks


def format_post(index: int, total: int, content: str) -> str:
    count = len(content)
    while True:
        result = f"[{index}/{total} | {count} chars]\n{content}"
        if len(result) == count:
            return result
        count = len(result)


def render(encoded: str, identifier: str, limit: int) -> list[str]:
    chunk_limit, count = plan(len(encoded), identifier, limit)
    chunks = chunker.split(encoded, identifier, chunk_limit)
    total = count + 1
    return [format_post(1, total, INTRO),
            *(format_post(index + 2, total, chunk) for index, chunk in enumerate(chunks))]
