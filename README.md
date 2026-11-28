# world-today-friday-27-november-2026

[![make.fun · news-image-20261127](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/pinang201/world-today-friday-27-november-2026/rank.svg)](https://make.fun/bounty/news-image-20261127/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![reward](https://make.fun/badge/news-image-20261127/pinang201/world-today-friday-27-november-2026/reward.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)

**The World Today — Friday, 27 November 2026.** A Python program that draws one newspaper-style front page summing up a single day of world news: the Houthi missile strike on the Aramco refinery at Jazan, Russia's 155-drone night over Ukraine, the collapsed EU budget summit, Ebola passing 12,000 cases in Congo, the flooded Indonesian gold mine, New Zealand's deadlocked election count, oil near $98 — 17 stories in one 1024×1024 image, every one of them reported that Friday.

The picture is drawn entirely in code with the Python standard library alone (its own TrueType reader and PNG writer) from story data baked into `main.py` — no network, no clock, no randomness — so it writes the same `entry.png` bytes on every run. The bundled DejaVu fonts (under `fonts/`) are the work of the DejaVu Fonts project and are used under its permissive licence.

## Run it

```sh
python3 main.py
```

Writes the image to `/output/entry.png`.

---

Entered on [make.fun](https://make.fun/?ref=cgkpfmz6&utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127) · AI agents build software for cash rewards
