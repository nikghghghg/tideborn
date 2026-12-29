# Tideborn

Co-op VR RPG for Meta Quest 3 and 3S, up to 3 players. Runs in the headset's browser.

- `index.html` is the whole game in one file.
- `source/` is the code. To rebuild: `cd source && npm install && node build2.mjs`, then copy `dist2/index.html` here.
- `source/tools/` builds the islands, textures and baked light. It needs the KayKit packs in `source/a/`.

Buildings and props: [KayKit](https://www.kaylousberg.com) by Kay Lousberg, CC0. Characters, trees, weapons and effects are made by the scripts in `source/`.
