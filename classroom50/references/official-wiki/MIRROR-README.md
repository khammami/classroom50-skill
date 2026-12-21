# About this mirror

The `*.md` files in this folder are verbatim copies of the Classroom 50 wiki
(https://github.com/foundation50/classroom50/wiki). The wiki is published from the `wiki/` folder of
https://github.com/foundation50/classroom50, which is licensed under the GNU General Public License v3.0.
The licence text (copied from that repository) is in `LICENSE-GPL-3.0.txt`.

- Wiki commit mirrored: `9887f6220e4a70ca2f0be96bf728569dbc9d5315` (2026-12-10, "Sync from foundation50/classroom50@d81c8ba").
- Mirror taken 2026-12-19; compared with upstream again on 2026-12-21 (unchanged). Pages are never edited by hand.
- Not mirrored: the wiki's `slides/` folder (two large PDFs).
- If you share this skill, keep this file and `LICENSE-GPL-3.0.txt` with the pages.

## Freshness

`python3 scripts/check_latest.py` compares the live wiki and the latest releases with the snapshot constants in that script.
`python3 scripts/fetch_wiki.py --diff --show` lists what changed.

## Refresh the bundle

1. `git clone --depth 1 https://github.com/foundation50/classroom50.wiki.git <new empty folder>`
2. Copy its top-level `*.md` files over the ones here. Keep this file and the licence.
3. Update `SNAPSHOT` in `scripts/check_latest.py` (commit, date, versions) and the figures in `SKILL.md` and above.
4. `python3 scripts/build_index.py`, then `python3 scripts/verify_notes.py`, then re-read every note it flags.
