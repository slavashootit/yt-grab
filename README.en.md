<p align="center">
  <img src="macos/icon.png" width="128" alt="YT Grab">
</p>

<h1 align="center">YT Grab</h1>

<p align="center">
  A free video downloader for Mac, with no limits and no ads.<br>
  YouTube, Instagram, TikTok, Facebook, X, Vimeo and over a thousand other sites.
</p>

<p align="center">macOS 12+ · Apple Silicon and Intel · free · <a href="https://slavashootit.github.io/yt-grab/">website</a> · <a href="README.md">Українською</a></p>

> The app interface is in Ukrainian.

## Install

**One command in Terminal** (no file download, no macOS warnings):

```bash
curl -fsSL https://raw.githubusercontent.com/slavashootit/yt-grab/main/install.sh | bash
```

**Or download** [YT-Grab.dmg](https://github.com/slavashootit/yt-grab/releases/latest/download/YT-Grab.dmg), open it and drag YT Grab into Applications. The app is not signed with a paid Apple certificate, so on first launch allow it in **System Settings → Privacy & Security → Open Anyway**.

On first launch YT Grab downloads what it needs (Python, yt-dlp, ffmpeg, deno, about 300 MB, once). No Homebrew required.

<p align="center">
  <img src="docs/home.png" width="820" alt="YT Grab">
</p>

## What it does

- **Best quality video**, up to 8K and HDR, any quality you pick, or audio only as MP3 320 kbps.
- **Straight to MP4:** downloads the best quality and converts to MP4 (H.264, or HEVC for 4K/8K and HDR). Already H.264/HEVC? It just remuxes without loss.
- **Clip by timecode:** "Only a part" → "from 12:30 to 14:05", and only that segment is downloaded, cut precisely.
- **Link from the clipboard:** copy a link in the browser, switch to YT Grab, and the preview is already there. Quality is remembered per site.
- **Playlists and whole channels:** everything, or only a period (7 days, a month, custom dates). Re-running fetches only new videos.
- **Instagram profile by period:** reels or all posts between dates, in the quality you choose. Needs browser cookies.
- **Photo posts:** Instagram carousels, TikTok slideshows with music, Threads photo posts.
- **A queue that survives restarts**, with Retry on errors, progress around the preview and a macOS notification when done.
- **Many links at once:** paste a list, drag from the browser or from a `.txt`, with one quality for the whole batch.
- **MP4 converter:** H.264 for any app, HEVC for 4K/8K and HDR, or a fast lossless remux.
- **Subtitles from video (Video → SRT):** locally and free via NVIDIA Parakeet or Whisper, or Groq in the cloud. Ukrainian, English and dozens of other languages.
- **Conversation summary:** a `.md` with key ideas, timestamped moments and agreements. Locally on the Mac (Qwen3-4B, no sign-up) or via Groq.
- **Self-updating:** yt-dlp is checked daily and updated when the queue is idle.

| Converter | Subtitles |
|---|---|
| <img src="docs/converter.png" alt="Converter"> | <img src="docs/subtitles.png" alt="Subtitles and summary"> |

## For developers

```bash
python3 app/app.py                 # run in the browser (needs python3, ffmpeg, yt-dlp)
bash macos/build-app.sh            # build and install the .app locally (needs Xcode CLT)
bash macos/make-release.sh 1.0.0   # universal .dmg and .zip in dist/
```

Releases are built by GitHub Actions on `v*` tags. Architecture: a Swift shell (`macos/main.swift`, WKWebView) starts a local Python server (`app/`, standard library only) through bundled [uv](https://github.com/astral-sh/uv). The UI is a single page, `app/index.html`.

## Responsible use

YT Grab is for personal use: archiving your own content, references, material you have rights to. Respect copyright and the rules of the platforms you download from.

## Thanks

[yt-dlp](https://github.com/yt-dlp/yt-dlp) · [gallery-dl](https://github.com/mikf/gallery-dl) · [FFmpeg](https://ffmpeg.org) · [uv](https://github.com/astral-sh/uv) · [Deno](https://deno.com) · [parakeet-mlx](https://github.com/senstella/parakeet-mlx) · [faster-whisper](https://github.com/SYSTRAN/faster-whisper) · [MLX LM](https://github.com/ml-explore/mlx-lm) · [Qwen3](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) · [Groq](https://groq.com)

## License

[MIT](LICENSE)
