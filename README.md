# postpocket 📮

**Smuggle a whole tiny app into a social post.**

`postpocket` packs any small file into a **self-decoding thread of posts** — or a single `data:` URL — that anyone can rebuild in their browser with **no server, no upload, no install**. The bytes live in the post text itself. Kill every server on earth and a saved thread still decodes.

Inspired by the "Minecraft from a single tweet" party trick — but made into an actual, reusable, boring-tech tool.

## Getting started

Requires Python 3.11 or newer. Install from a checkout with `pip install .`,
then run `postpocket --version` or `postpocket doctor`.
Packing and unpacking work in the terminal and in the offline browser decoder.

```sh
# Create a small file, then pack it into a paste-ready thread.
python -c "from pathlib import Path; Path('tiny-app.html').write_text('<h1>Hello from Postpocket</h1>', encoding='utf-8')"
postpocket pack ./tiny-app.html

# Rebuild using posts.txt and the adjacent manifest.json:
postpocket unpack ./bundle/posts.txt -o rebuilt.html
python -c "from pathlib import Path; assert Path('tiny-app.html').read_bytes() == Path('rebuilt.html').read_bytes(); print('Round trip OK')"
```

Run `postpocket verify ./bundle/posts.txt` to check a thread before unpacking.
It also verifies the SHA-256 when an adjacent `manifest.json` is available;
without a manifest, only chunk structure and base64 are checked.

For a small file, `postpocket pack ./tiny-app.html --mode data-url` prints one
offline `data:text/html` URL. Paste it into a browser's address bar and use its
download button. The command refuses URLs longer than 200,000 characters;
browser limits vary. This mode uses gzip and requires a browser with
`DecompressionStream` support; it does not create a thread or bundle.
It does not support `--password`; anyone with the URL can recover its contents.

Alternatively, open `bundle/decoder.html` locally and paste the contents of
`posts.txt` and `manifest.json`. Decoding and verification happen in your browser.

To pack a folder, use `postpocket pack ./my-folder`. Rebuild it with
`postpocket unpack ./bundle/posts.txt -o my-folder.tar`; the browser downloads
the same tar archive. Postpocket never extracts archives. Extract only archives
you trust, using a tool that protects against unsafe paths and links.

For encryption, install the optional dependency with `pip install '.[encryption]'`
from a checkout, then use `postpocket pack ./tiny-app.html --password` and enter
the passphrase at the prompt. Add `--password` to `unpack` or `verify`, or enter
the passphrase in the browser decoder. The file bytes are encrypted, but the
manifest still exposes the filename, original size, codec, and chunk count.
Keep the passphrase separate from the posts. Losing it makes the file unrecoverable.
If a native Windows ARM wheel for `cryptography` is unavailable, use x64 Python
or install the compiler and library prerequisites needed to build it.

Use `--platform x`, `x-free`, `mastodon`, or `bluesky` to select a character
limit; `--limit N` overrides it (or supplies a limit for `--platform custom`).
The defaults are 25,000 characters and at most 30 posts including the intro. Use `--max-posts N`
to change the cap, and `--dry-run` to see the estimate without writing files.
Limits are estimates and may differ from a platform's current rules.

Gzip is the default codec; use `--codec lzma` for higher compression. To stream
the posts instead of writing `posts.txt`, create the output directory first and
run `postpocket pack ./tiny-app.html --stdout > bundle/posts.txt`. The manifest
and decoder are still written to the output directory; keep the manifest next
to the redirected posts for unpacking. Size reports go to stderr in this mode.

## What it is

- **A tool, not a stunt.** Any file, any platform char-limit, reproducible output.
- **Serverless by construction.** The data is the post. No pastebin, no upload.
- **Verifiable.** sha256 in the manifest; the decoder checks it before handing you the file.

## What it isn't

- Not a pastebin/URL shortener (those host your bytes; we don't).
- Not steganography (we openly label the payload).
- Not a general archiver (we wrap zip/gzip, we don't replace them).
- Not for big files — this is for **KB-to-a-few-MB** payloads.

## Status

🚧 Early. See [`PLAN.md`](./PLAN.md) for scope and milestones. Follow the issues tagged `milestone`.

## License

MIT; see [`LICENSE`](./LICENSE). The bundled decoder libraries retain their own licenses.
