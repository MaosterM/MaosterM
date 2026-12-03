# How the profile art works

Every graphic in the profile README is an SVG drawn by `scripts/build.py`.
The words come from `profile.toml`; the numbers come from GitHub's API.

| File | What it draws | Updates |
| --- | --- | --- |
| `assets/hero-*.svg` | Candlestick chart spelling MING, name, status, tagline | When `profile.toml` changes |
| `assets/tape-*.svg` | Scrolling headlines | When `profile.toml` changes |
| `assets/card-*-*.svg` | Project cards with stars and 26-week commit lines | Daily |
| `assets/stack-*.svg` | Stack board (Simple Icons glyphs, CC0) | When `profile.toml` changes |
| `assets/market-*.svg` | 52-week contribution chart, streaks, languages | Daily |
| `output` branch | Contribution snake (Platane/snk) | Daily |

Each graphic comes in `-dark` and `-light` versions. The README picks one
with `<picture>`, following your GitHub theme.

## Set up

1. Create a **public** repository named exactly `MaosterM`. GitHub shows its
   README on your profile.
2. Copy this whole folder into it, including the hidden `.github` folder, and
   push to `main`.
3. Open the **Actions** tab. Both workflows start on that first push. If either
   asks you to enable workflows, enable them, then use **Run workflow**.
4. Wait about a minute. The market panel and cards fill in, and the snake
   appears on the `output` branch.

If a workflow fails at the push step, go to **Settings → Actions → General →
Workflow permissions** and choose **Read and write permissions**.

### Optional: count private work

The built-in token only sees public activity. To include private repos and
contributions, create a fine-grained personal access token with read-only
access, then save it as a repository secret named `PROFILE_TOKEN`. The market
workflow uses it automatically.

## Edit the content

Change `profile.toml` and push. The market workflow redraws everything within
a minute or so. Keep each card summary to two lines; the build prints a note
if one runs longer.

The hero can only spell letters that have a shape in `GLYPHS` in
`scripts/art/hero.py` (currently M, I, N and G).

## Run it locally

```bash
pip install fonttools brotli
python scripts/build.py                      # static art; live panels keep their last data
GH_TOKEN=ghp_xxx python scripts/build.py     # with live data
python scripts/build.py --demo --out preview # sample numbers, for layout checks only
```

## Credits

- Typeface: [Archivo](https://github.com/Omnibus-Type/Archivo), SIL Open Font
  License (`scripts/fonts/OFL.txt`). Subsets are embedded in each SVG.
- Stack glyphs: [Simple Icons](https://simpleicons.org), CC0. Brand marks
  belong to their owners.
- Snake: [Platane/snk](https://github.com/Platane/snk).
