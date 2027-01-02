# How the profile art works

The big words on the page are bar charts. A letter is a period of time, and its
height is how much happened in it:

| Graphic | One letter is | File |
| --- | --- | --- |
| The big word | a day | `assets/hero.svg` |
| A project name | a week | `assets/project-*.svg` |
| CONTRIBUTIONS | a month | `assets/year.svg` |
| A language with a figure | not time: the whole name is one bar, its share of your public code | `assets/stack.svg` |
| Other languages, and tools | not a chart: lists from `profile.toml` | `assets/stack.svg` |
| Ticker tape | not a chart: latest releases and merges | `assets/tape.svg` |

Behind them is one night sea. The page starts at the moon, which shows its real
phase each night, and sinks as you scroll. The characters drifting in the water
are a chart too: a column is a day, denser when busy.

`scripts/build.py` draws it all from `profile.toml` (the words) and GitHub's
API (the numbers), then updates `README.md`. The Market data workflow runs it
every night and after each push that touches `profile.toml` or `scripts/`.

## Change something

- **The words, or a project:** edit `profile.toml` and push. Adding a
  `[[projects]]` block adds the row, its link and its alt text.
- **Languages and tools:** the `[stack]` lists in `profile.toml`. The five biggest
  languages are measured instead, from your public repos without forks. A planned
  language is an empty outline until it turns up in that code.
- **Colours:** `scripts/art/theme.py`. The page paints its own background, so one
  palette serves GitHub's light and dark schemes. Red is kept for one meaning,
  "now": today's tag and the busiest project.
- **The sea, the moon, the wave:** `scripts/art/scene.py`.
- **Timing:** `scripts/art/motion.py`.

## Run it

```bash
pip install fonttools brotli
python scripts/build.py --demo --out preview   # made-up numbers, to check the layout
GH_TOKEN=ghp_xxx python scripts/build.py       # live data; rewrites assets/ and README.md
```

To count private contributions too, save a fine-grained personal access token
with read-only access as a repository secret named `PROFILE_TOKEN`.

## How it is built

- **`letters.py`** stretches capitals to any height by lengthening only the
  stems, so horizontal strokes keep their weight. Each letter keeps the same
  outline points at every height, which lets the browser morph between them.
- **`canvas.py`** gives each SVG a fixed height, full width and no `viewBox`.
  Text is therefore the same size on a phone and a desktop, and a second layout
  takes over on narrow screens.
- **`scene.py`** is the sea. GitHub cannot layer images, so each one paints its
  own window onto a single picture, and stacked they join up.
- **Motion** is SVG's own `<animate>` and `<set>`, because GitHub allows no
  scripts. All graphics share an 18 second cycle. The big word flips through the
  past week, holds on yesterday, and then a wave crosses the whole page; what
  changes, changes while the wave covers it. At rest only the water moves.
  After ten cycles everything stops. With "reduce motion" on, it never moves.
- **Cost** is easy to get wrong: Chrome redraws an image on every frame while an
  `<animate>` in it is active, even one that is holding still. So `motion.py`
  writes one short `<animate>` per movement, and nothing for the holds.

## Credits

- Typeface: [Archivo](https://github.com/Omnibus-Type/Archivo), SIL Open Font
  License (`scripts/fonts/OFL.txt`). Subsets are embedded in each SVG.
- Layout ideas: [terkelg](https://github.com/terkelg/terkelg) for the fluid
  SVGs, and [mizorewww](https://github.com/mizorewww/mizorewww) for the quiet text.
- The mood comes from the menus of Persona 3 Reload (night, water, depth) and
  Persona 5 (hard planes, crooked slabs, one sweeping cut). Everything here is
  drawn from scratch: no art, lettering, characters or logos from either game.
  This is a personal page, not affiliated with Atlus or Sega.
