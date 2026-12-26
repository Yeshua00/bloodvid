![bloodvid — lossless video, written in Blood](docs/header.webp)

# bloodvid

**lossless video compression, written in [Blood](https://blood-lang.org).**

![Blood 0.0.22](https://img.shields.io/badge/Blood-0.0.22-8a0303)
![tests 5/5](https://img.shields.io/badge/tests-5%2F5-brightgreen)
![lossless](https://img.shields.io/badge/lossless-bit--identical-blue)
![license MIT](https://img.shields.io/badge/license-MIT-green)

> [Blood](https://blood-lang.org) — a stupidly fast language for building
> anything. memory-safe with typed effects and built-in verification.
> no garbage collector.

A working lossless video codec in pure Blood. It stores raw RGB24 video
in a fraction of the space and decodes back **bit-identical** — verified
by SHA-256 on every test file, plus an FNV-1a 64 checksum inside the
format that makes the decoder refuse corrupt files instead of returning
damaged frames.

## How it works

Per frame, the encoder tries every mode and keeps the smallest result:

1. **Predict** — turn the frame into a residual:
   - *spatial*: each byte predicted from the same-channel byte to its left,
     or the byte one row above (intra-frame, like PNG/FFV1-style filters)
   - *temporal*: each byte predicted from the same byte in the previous frame
   - all arithmetic mod 256, so prediction is exactly reversible
2. **Entropy-code the residual** with one of two coders:
   - *rANS* — order-0 asymmetric numeral systems, 2^12 table, byte
     renormalisation; the per-frame frequency table rides in the payload
   - *LZSS* — 4 KiB window, hash-chained match search, 3–18 byte matches
3. **Fallbacks** — a frame identical to the previous one is stored as a
   5-byte SKIP record; a frame nothing compresses (pure noise) is stored
   RAW, so worst case costs ~5 bytes per frame over raw, never more.

## Formats

`.braw` (input/output of decode): header `BRAW`, then u32le width, height,
fps, frame count, then `frames × w×h×3` bytes of RGB24.

`.bvid`: header `BVID`, same four u32le fields, u64le FNV-1a checksum of
all frame bytes, then per frame: u8 mode, u32le payload length, payload.
Modes: 0 SKIP, 1 RAW, 2 rANS+spatial, 3 rANS+temporal, 4 LZ+spatial,
5 LZ+temporal.

Any raw RGB24 source converts with ffmpeg, e.g.
`ffmpeg -i in.mp4 -f rawvideo -pix_fmt rgb24 frames.raw` plus the 20-byte
header — or feed frames from any generator, as `tools/gen_test_videos.py` does.

## Use

```
blood build --release -o bloodvid
./bloodvid encode in.braw out.bvid
./bloodvid decode out.bvid back.braw   # verifies checksum before writing
```

## Verified results (Blood 0.0.22, this machine, 2026-12-26)

`blood test`: 5/5 pass · `blood lint`: clean

| test video | raw | .bvid | ratio | decode |
|---|---|---|---|
| synth 96×64 ×60 (gradient, moving box, frozen stretch) | 1,105,940 | 32,734 | 33.8× smaller | SHA-256 identical |
| photo 160×90 ×32 (real screenshots, slow pan) | 1,382,420 | 708,556 | 1.95× smaller | SHA-256 identical |
| noise 64×64 ×20 (incompressible worst case) | 245,780 | 245,888 | +0.04% overhead | SHA-256 identical |
| synth with one flipped byte | — | — | — | decode refuses, no file written |

## Limits

- Order-0 entropy coding only — no context modelling, no motion vectors,
  RGB24 only. FFV1/H.264-lossless will beat it on camera footage; the
  photo test's ~2× is the honest current level there.
- Whole file is held in memory; not a streaming codec (yet).

## About

Built with [Blood](https://blood-lang.org) 0.0.22. Blood is **early
pre-alpha** — per blood-lang.org, its cryptography and TLS are unaudited;
bloodvid uses neither, just arithmetic and a checksum. Independent
project, not affiliated with Anomaly or the Blood team.
