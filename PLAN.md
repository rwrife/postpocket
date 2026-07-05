# postpocket 📮

> Smuggle a whole tiny app into a social post.

## 1. Pitch

`postpocket` packs any small file or folder into a **self-decoding thread of social posts** — or a single `data:` URL — that anyone can reassemble in their browser with **no server, no upload, no install**. Point it at a file, it spits out an intro post, a self-inflating decoder post, and N chunk posts sized to fit your platform's character limit. Paste the thread back into the decoder and the original file rehydrates client-side. It's the reusable, personality-having version of the "I ran Minecraft from a single tweet" party trick.

## 2. Trend inspiration

- **"Minicraft — Minecraft Classic from a single X thread"** (Show HN, Jul 2026) — a 9 MB game squeezed to ~427 K base64url chars via LZMA and smeared across ~20 posts with a `data:text/html` self-inflating decoder. Proof the trick works and delights people. <https://github.com/Kuberwastaken/minicraft>
- The **`x.com/compose?text=<url>`** rendering trick (credited to rebane2001 in that thread) that makes a raw URL print as readable text in a compose box — the seed of "text field as a transport layer."
- Broader Show HN vibe (Jul 5 2026 front page): **local-first, no-account, self-hostable, browser-runs-everything** tools keep topping the list (Bramble local password manager, self-hostable Reactive Resume, "runs from a single post" stunts). <https://news.ycombinator.com/show>

The insight: everyone reinvents the LZMA-into-posts smuggler by hand for one stunt, then throws it away. Nobody ships the **reusable packer** with a decent CLI, deterministic output, and a decoder you can trust and self-host.

## 3. Why it's different

- **It's a tool, not a stunt.** Minicraft (and its ancestors) are bespoke one-offs hardwired to one payload. `postpocket` takes *any* file, *any* platform character limit, and emits a reproducible bundle. Re-run it tomorrow on a different file and it Just Works.
- **Not a URL shortener / pastebin.** Pastebins and `dpaste`/`gist`/`0x0.st` all require a **server that hosts your bytes**. postpocket hosts nothing — the bytes literally live in the post text. Kill every server on earth and a saved thread still decodes.
- **Not `data:` URL generators.** Those exist but cap out where the URL bar / platform does and give you one blob. postpocket **chunks across a thread**, adds a manifest + integrity hashes + ordering, and a decoder that reassembles out-of-order paste.
- **Not steganography.** We're not hiding data in images; we're openly using the text field as a transport, honestly labeled, with a readable decoder.
- **Not QR.** QR tops out ~3 KB and needs a camera. postpocket rides text you can paste.

As far as I know, no maintained CLI does "arbitrary file → self-decoding multi-post thread with integrity + a self-hostable decoder."

## 4. MVP scope (v0.1)

The smallest useful thing:

- `postpocket pack <file>` → writes a `bundle/` dir containing:
  - `posts.txt` — the full thread as separated post blocks (intro, decoder note, chunks 1..N)
  - `manifest.json` — filename, total size, chunk count, sha256, codec, version
  - a single-file `decoder.html` (open locally, paste chunks, get file back)
- Pipeline: read bytes → **gzip** (stdlib, boring) → **base64url** → split into chunks sized by `--limit` (default 25000 chars, X Premium-ish) → number them `pp:<id>:<seq>/<total>:<data>`.
- `postpocket unpack <posts.txt> -o <outfile>` → CLI-side reassembly (mirror of the browser decoder) so it round-trips headlessly and is testable.
- Integrity: sha256 of the original in the manifest; decoder verifies after inflate.
- `--limit` flag for platform (presets: `x`, `x-free`, `mastodon`, `bluesky`, `custom N`).
- Refuse (with a friendly size estimate) if the payload would need more than `--max-posts` (default 30) chunks.

That's a full round trip: file in → thread out → file back, both in terminal and in a browser.

## 5. Tech stack

Pick boring, fast, zero-heavy-deps:

- **Python 3.11+**, single package, stdlib-first (`gzip`, `base64`, `hashlib`, `argparse`, `pathlib`). Justification: batteries-included compression + hashing, trivial to install, easy for the daily agent to extend, no build step.
- **`lzma` (stdlib)** as an optional higher-ratio codec behind `--codec lzma` (gzip default for speed/compat).
- **Decoder = one static `decoder.html`** with vanilla JS + a tiny embedded pure-JS inflate (fflate, vendored/minified) so it runs fully offline from `file://` or a `data:` URL. No framework.
- **pytest** for round-trip tests. **ruff** for lint. That's it.

Deliberately NOT: Node build chains, WASM, a web framework, a database.

## 6. Architecture

```
postpocket/
  postpocket/
    __init__.py
    cli.py          # argparse entry: pack / unpack / doctor
    codec.py        # gzip|lzma + base64url encode/decode, sha256
    chunker.py      # split/join, post line format, sizing to --limit
    manifest.py     # build/parse manifest.json
    bundle.py       # assemble bundle/ dir (posts.txt, manifest, decoder.html)
    presets.py      # platform char-limit presets
    templates/
      decoder.html  # self-contained browser decoder (vendored fflate)
      intro.txt     # human-readable intro post template
  tests/
    test_roundtrip.py
  README.md  PLAN.md  pyproject.toml  .gitignore
```

Key modules:
- **codec** — the only place that knows how bytes become text and back. Pluggable codec id stored in manifest so old bundles keep decoding.
- **chunker** — owns the `pp:<id>:<seq>/<total>:<b64>` line grammar; the browser decoder and CLI `unpack` must agree byte-for-byte (a shared spec doc: `SPEC.md`).
- **bundle** — pure assembly/formatting; no compression logic.

## 7. Milestones (each shippable)

1. **M1 — scaffold + hello-world.** Python package skeleton, `pyproject.toml`, `postpocket --version`, `postpocket doctor` prints env + a friendly banner. CI-less but runnable.
2. **M2 — pack/unpack round trip (CLI only).** gzip+base64url, chunker with the `pp:` line grammar, `pack`/`unpack` commands, `manifest.json`, sha256 verify. `SPEC.md` documenting the format.
3. **M3 — the browser decoder.** Self-contained `decoder.html` (vendored fflate) that accepts pasted chunks (any order), verifies sha256, and downloads the rebuilt file. Byte-parity test vs CLI `unpack`.
4. **M4 — platform presets + guardrails.** `--limit`/`--platform` presets (x, x-free, mastodon, bluesky), post-count estimate, refuse-too-big with a helpful message, `--dry-run` size report.
5. **M5 — optional lzma codec + polish.** `--codec lzma`, codec id in manifest, back-compat decode, nicer `posts.txt` formatting with copy-friendly separators, `pack --stdout`.
6. **M6 — thread-ready output + tests/CI.** Emit numbered, ready-to-paste posts (1/N counters, intro compose-link trick, char counts per post), GitHub Actions running ruff + pytest, README quickstart with a real round-trip example.

## 8. Backlog / future features (v0.2+)

1. **Folder support** — tar a directory before compressing; decoder offers a zip download.
2. **QR fallback** — for tiny payloads, also emit a single QR PNG.
3. **Encryption** — `--password` (scrypt + AES-GCM) so smuggled bytes are private, decoder prompts for the key.
4. **Bluesky/Mastodon direct-post** — optional API poster that publishes the thread for you (behind explicit auth + confirm).
5. **`data:` single-URL mode** — for payloads that fit, emit one self-inflating `data:text/html` URL like the Minicraft decoder.
6. **Redundancy / erasure coding** — Reed-Solomon parity chunks so a deleted post in the middle doesn't brick the thread.
7. **Chunk fountain codes** — paste *any* K-of-N posts and still rebuild.
8. **Live paste-progress UI** — decoder shows "17/20 chunks, missing #4, #9" as you paste.
9. **`postpocket verify <posts.txt>`** — lint a thread for missing/duplicate/corrupt chunks before you rely on it.
10. **Codec auto-pick** — try gzip vs lzma vs brotli, keep the smallest, record which in the manifest.
11. **Shareable decoder link** — publish `decoder.html` to GitHub Pages so recipients need nothing but a browser.
12. **Man-page + shell completions** — because taste.

## 9. Out of scope

- **Hosting bytes anywhere.** No server, no upload, no cloud storage. The whole point is bytes-in-text.
- **Big files.** This is for *tiny* apps/snippets/configs (think KB, low single-digit MB after compression), not media or backups.
- **Steganographic hiding.** We label what we're doing; concealment is a non-goal.
- **Being a general archiver.** Not competing with zip/7z; we wrap them, we don't replace them.
- **Platform ToS enforcement.** We warn about char limits; we don't police whether your platform likes a 20-post thread.
