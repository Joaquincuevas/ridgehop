# ridgehop promo video

A 47 s, 1920x1080, 30 fps product video made with [Remotion](https://www.remotion.dev/). Every screen in it comes from a real ridgehop run on the repo's example data.

```bash
cd demo-video
npm install
pip install playwright        # used to screenshot the terminal output and the HTML maps
npm run captures              # runs ridgehop and writes public/captures/ and public/avatars/ (not versioned)
npm run studio                # optional: preview and edit in the browser
npm run render                # out/ridgehop-demo.mp4 (H.264)
npm run gif                   # docs/demo/promo.gif, a 10 s cut for the README (needs ffmpeg + gifsicle)
```

- Scene texts, durations and which capture each scene shows: `src/config.ts`.
- Logo: `assets/logo.svg` is the ridgehop app icon (a copy of `docs/site/assets/brand/icon.svg`). Replace the file to change it everywhere.
- The Range Test scene uses `tests/data/rangetest.csv`, which is synthetic test data, so it is labelled "sample data".
- Rendering runs with concurrency 1 on purpose: with 2 parallel tabs, headless Chrome sometimes captured garbled frames.
