# THE LAST CITY - character samples

Toon-style 3D look-dev samples of Adam, Mia and The AI, rendered with Blender on GitHub Actions.

## Run
1. Push this folder to a public GitHub repo.
2. Open the Actions tab, pick "Render character samples", click "Run workflow".
3. Download the `character-samples` artifact when it finishes (4 PNGs: lineup + 3 close-ups).

Defaults are 1080p with 64 samples for a quick check. For 4K use width 3840, height 2160, and raise samples to 256 or more.

## Local run
    blender -b -P scripts/make_samples.py -- --out renders --width 1920 --height 1080 --samples 64

## Run one shot only
    blender -b -P scripts/make_samples.py -- --out renders --only 03_mia

`--only` takes 01_lineup, 02_adam, 03_mia, 04_the_ai (or the short names lineup, adam, mia, ai). Without it the script renders all four in one process.

The workflow runs one job per shot in parallel, so the frames render concurrently, then a final job collects them into the single `character-samples` artifact. The shot list for the matrix is read from the script by `scripts/list_shots.py`, so adding a shot to `shots = [...]` adds a job with no workflow edit.

## Notes
- Characters are built from simple primitives, so this is for deciding the look, not final models.
- Rendering is CPU only (GitHub runners have no GPU), so 4K at high samples is slow.
- v3 (tapered hair locks and a swept fringe, dimmer glow and windows, shorter skyline, moon moved): tested on Blender 4.2.3 headless, renders all 4 PNGs.
- v2 (full figures, city backdrop, depth of field, Freestyle outlines): tested on Blender 4.2.3 headless, renders all 4 PNGs.
- Two fixes were needed for v2: every Freestyle lineset is given a line style when it has none (Blender in background mode leaves the auto-created "LineSet" without one, and the render then fails inside Freestyle), and the close-up cameras sit further back so the whole head, hair and halo are in frame.
- v1 notes: the same Freestyle line-style fix, and the same close-up framing fix.
