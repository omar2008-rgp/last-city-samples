# THE LAST CITY - character samples

Toon-style 3D look-dev samples of Adam, Mia and The AI, rendered with Blender on GitHub Actions.

## Run
1. Push this folder to a public GitHub repo.
2. Open the Actions tab, pick "Render character samples", click "Run workflow".
3. Download the `character-samples` artifact when it finishes (5 PNGs: wide, two-shot, 3 close-ups).

Defaults are vertical 1080x1920 with 64 samples for a quick check. For 4K use width 2160, height 3840, and raise samples to 256 or more.

## Local run
    blender -b -P scripts/make_samples.py -- --out renders --width 1080 --height 1920 --samples 64

## Notes
- Characters are built from simple primitives, so this is for deciding the look, not final models.
- Rendering is CPU only (GitHub runners have no GPU), so 4K at high samples is slow.
- Tested on Blender 4.2.3 headless: renders all 5 PNGs at 1080x1920 / 64 samples.
- Two fixes are needed to run it: every Freestyle lineset is given a line style when it has none (Blender in background mode leaves the auto-created "LineSet" without one and the frames come out with no ink outlines), and `--only <shot>` renders a single shot.
- The workflow runs one job per shot in parallel, then a final job collects them into the single `character-samples` artifact. The job list is read from the script by `scripts/list_shots.py`, so adding a shot to `shots = [...]` adds a job with no workflow edit.
