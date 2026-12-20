# THE LAST CITY - character samples

Toon-style 3D look-dev samples of Adam, Mia and The AI, rendered with Blender on GitHub Actions.

## Run
1. Push this folder to a public GitHub repo.
2. Open the Actions tab, pick "Render character samples", click "Run workflow".
3. Download the `character-samples` artifact when it finishes (4 PNGs: lineup + 3 close-ups).

Defaults are 1080p with 64 samples for a quick check. For 4K use width 3840, height 2160, and raise samples to 256 or more.

## Local run
    blender -b -P scripts/make_samples.py -- --out renders --width 1920 --height 1080 --samples 64

## Notes
- Characters are built from simple primitives, so this is for deciding the look, not final models.
- Rendering is CPU only (GitHub runners have no GPU), so 4K at high samples is slow.
- Tested on Blender 4.2.3 headless. The workflow renders all 4 PNGs at 1920x1080 / 64 samples in about 5 minutes on a GitHub runner.
- Two fixes were needed to make it run: the Freestyle lineset is given a line style when it has none (it was a hard crash), and the close-up cameras sit further back so the whole head and shoulders are in frame.
