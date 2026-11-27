# THE WORLD IN ONE DAY — Thursday 26 November 2026

[![News image 26 Nov 2026](https://make.fun/badge/news-image-20261126.svg)](https://make.fun/bounty/news-image-20261126)
[![Rank](https://make.fun/badge/news-image-20261126/akbare12/news-26-b151-numbers/rank.svg)](https://make.fun/bounty/news-image-20261126)
[![Reward](https://make.fun/badge/news-image-20261126/akbare12/news-26-b151-numbers/reward.svg)](https://make.fun/bounty/news-image-20261126)

One image summing up world news on **Thursday 26 November 2026** — 50 stories
across 13 regions, for the make.fun bounty
[news-image-20261126](https://make.fun/bounty/news-image-20261126).

## The three biggest stories

1. **Macy's 100th Thanksgiving Parade postponed [C]** — the first weather
   postponement in the parade's history, as a huge East Coast storm brings
   60 mph gusts to New York City. Rescheduled to Saturday 28 Nov, 08:30 ET.
2. **Hormuz: IRGC claims 2 tankers hit sea mines [CL]** — one a supertanker
   carrying over 2 million barrels of crude, near Khasab, Oman. Brent crude
   rose to $93.8 a barrel.
3. **Trump tariffs: global markets rebound [C]** — STOXX 600 +1.6%, MSCI
   +0.4%, as the new tariff salvo looks milder than feared: 14 partners,
   duties not stacking on July's rates.

Every story carries a literal tag — **[C]** confirmed, **[R]** reported,
**[CL]** claim — and every 25 November item in the ALSO list carries an
explicit "25 Nov" date plus a [CL] tag. The two-line DATE CHECK strip lists
the seven stories deliberately left out because they happened on other days
(COP31, Shenzhou-24, the Cairo tanker, the Cartagena hostages, the
Australia–Solomon pact, UK energy prices, Huawei's conviction).

## Layout — V147 "SPINE BANDS"

Masthead, DATE CHECK strip, horizontal timeline strip, three full-width hero
bands stacked top to bottom, a 5×2 grid of ten story cards, and a bottom
split: a world map with 12 numbered pins (left) against a 37-item ALSO list
(right), closed by a sources footer. Bogor (13 dead, 13 missing) is card 3.
No text is ever drawn on top of artwork: each hero scene lives on its own
layer inside its art box, and every label sits in a solid band below the art.

## Files

- `entry.png` — the rendered entry, 1024×1024 px, under 1 MiB.
- `gen.py` — Pillow renderer used at build time (with layout asserts: text
  inside its parent box, art never overlapping text, pins checked pixel by
  pixel on drawn land, timeline labels unique, no truncated ALSO items).
- `main.py` — standard-library-only entry point: copies `entry.png` to
  `MAKEFUN_OUTPUT_DIR` and verifies size, dimensions and SHA-256.
- `LICENSE` — MIT.

## Verification

- `python3 gen.py` renders `entry.png` deterministically (1024×1024).
- Stdlib-venv simulation (venv without Pillow, different working directory,
  empty output dir, read-only repo copy): `python3 main.py` exits 0 and the
  copied file's SHA-256 matches the source.
- Story count: 3 heroes + 10 cards + 37 ALSO items = 50 stories, 13 regions.
- Sources: Reuters, AP, BBC, CNN, NPR, UKMTO, ONS, FCC, KCNA — all stories
  dated 26 Nov 2026 unless noted in the image itself.
