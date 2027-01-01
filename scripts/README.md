# How the profile art works

Every word on the page is a bar chart. A letter is a period of time, and its
height is how much happened in it:

| Graphic | One letter is | File |
| --- | --- | --- |
| The big word | a day | `assets/hero-*.svg` |
| A project name | a week | `assets/project-*-*.svg` |
| CONTRIBUTIONS | a month | `assets/year-*.svg` |
| Ticker tape | not a chart: latest releases and merges | `assets/tape-*.svg` |

`scripts/build.py` draws them all from `profile.toml` (the words) and GitHub's
API (the numbers), then updates `README.md`. The Market data workflow runs it
every night and after each push that touches `profile.toml` or `scripts/`.

## Change something

- **The words, or a project:** edit `profile.toml` and push. Adding a
  `[[projects]]` block adds the row, its link and its alt text.
- **Colours:** `scripts/art/theme.py`. There is one blue per colour scheme.
- **Timing:** `scripts/art/motion.py` for the shared clock, and the constants at
  the top of `scripts/art/hero.py` for the day change.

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
- **Motion** is SVG's own `<animate>`, because GitHub allows no scripts. All
  graphics share an 18 second cycle and start a beat apart, so each change runs
  down the page. With "reduce motion" on, every graphic shows its final pose.
- **Themes** use `<picture>` with a colour-scheme rule and nothing else. For
  visitors who picked a theme by hand, GitHub rewrites those rules, which would
  drop a width condition.

## Credits

- Typeface: [Archivo](https://github.com/Omnibus-Type/Archivo), SIL Open Font
  License (`scripts/fonts/OFL.txt`). Subsets are embedded in each SVG.
- Layout ideas: [terkelg](https://github.com/terkelg/terkelg) for the fluid,
  borderless SVGs, and [mizorewww](https://github.com/mizorewww/mizorewww) for
  the quiet text.
- The motion takes its rhythm from role-playing game menus: hold, cut, settle.
  All code, shapes and lettering here are original; nothing is taken from a game.
