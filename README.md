# postpocket 📮

**Smuggle a whole tiny app into a social post.**

`postpocket` packs any small file into a **self-decoding thread of posts** — or a single `data:` URL — that anyone can rebuild in their browser with **no server, no upload, no install**. The bytes live in the post text itself. Kill every server on earth and a saved thread still decodes.

Inspired by the "Minecraft from a single tweet" party trick — but made into an actual, reusable, boring-tech tool.

## Getting started

Requires Python 3.11 or newer. Install from a checkout with `pip install .`,
then run `postpocket --version` or `postpocket doctor`.
Packing and unpacking work in the terminal and in the offline browser decoder.
Platform presets are planned but not yet available.

```
# pack a file into a paste-ready thread
postpocket pack ./tiny-app.html

# Rebuild using posts.txt and the adjacent manifest.json:
postpocket unpack ./bundle/posts.txt -o rebuilt.html
```

Alternatively, open `bundle/decoder.html` locally and paste the contents of
`posts.txt` and `manifest.json`. Decoding and verification happen in your browser.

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

MIT (see `LICENSE` once added).
