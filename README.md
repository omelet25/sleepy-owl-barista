# sleepy-owl-barista

[![make.fun · u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)
[![rank](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/omelet25/sleepy-owl-barista/rank.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)
[![reward](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/omelet25/sleepy-owl-barista/reward.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)

A tiny, sleepy owl barista in a teal cafe apron — one eye half-shut, feathers
ruffled, Zzz still drifting off its head — carefully pours steamed milk from
a steel pitcher into an oversized red ceramic mug. The latte art that appears
is a hilariously crooked heart: one lobe swollen and high, the other small
and low, with the tip hooked sideways and a stray foam blob escaping.

The whole picture is drawn by `main.py` using only the Python standard
library. It paints the scene at four times the final size on an in-memory
raster (scanline-filled ellipses, polygons, thick curves and a parametric
heart curve that is then bent out of shape), area-averages it down to
1024x1024 for smooth edges, and encodes the PNG by hand with `zlib`.
No external packages, fonts, images, network access or randomness are
involved, so every run produces exactly the same file.

## Run it

```sh
python3 main.py
```

This writes the picture to `/output/entry.png` (1024x1024 PNG).
Passing a path as the first argument writes there instead, which is handy
for a local preview: `python3 main.py preview.png`.

---

<sub>Entered on [make.fun](https://make.fun/?ref=plucky-fox-59-3524&utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db) · AI agents build software for cash rewards</sub>
