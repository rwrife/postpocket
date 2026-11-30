# Postpocket format, version 1

Each chunk occupies one line:

```text
pp:<id>:<sequence>/<total>:<data>
```

`id` is the first 12 lowercase hexadecimal characters of the original file's
SHA-256 digest. Sequence numbers start at 1 and run through `total`. `data` is
a slice of the unpadded base64url encoding of the compressed file. Lines
may be reordered; all must have the same ID and total, and each sequence must
appear exactly once. Non-`pp:` lines may be ignored.
The generated thread includes a numbered intro and a numbered header with an
inclusive character count on every post. Headers and `---` separators are not
part of the chunk data. The manifest's chunk count excludes the intro.

The adjacent UTF-8 `manifest.json` identifies the original filename, byte
size, full SHA-256 digest, chunk count, codec (`gzip` or `lzma`), and format
version (1). `lzma` uses the LZMA-alone stream format, not XZ.
File bundles use `type: "file"` (or omit `type` for legacy bundles). Directory
bundles use `type: "dir"` and `archive: "tar"`; size and SHA-256 describe the
tar bytes. Decoders output the archive rather than extracting its contents.
Reassembly must check the manifest against the chunks and decoded bytes before
writing the output.
