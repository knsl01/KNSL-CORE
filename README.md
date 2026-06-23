# KNSL — Kansil Network Solutions Labs

A cinematic, single-page immersive experience for KNSL: a titanium-silver-on-obsidian
journey through the KNSL ecosystem (KNSL Legal AI, Kala, Kolekta), built as a fully
self-contained static site.

## What's in here

```
index.html             ← the entire experience, self-contained (fonts, scripts, styles inlined)
vercel.json            ← static hosting config (clean URLs + security headers + asset caching)
site.webmanifest       ← PWA manifest (name, theme, home-screen icons)
404.html               ← redirects unknown paths to /
robots.txt             ← crawler policy
favicon.ico            ← browser tab icon (16/32/48)
favicon-16x16.png
favicon-32x32.png
apple-touch-icon.png   ← iOS "Add to Home Screen" icon (180×180)
icon-192.png           ← Android home-screen icon
icon-512.png           ← PWA install / splash icon
icon-512-maskable.png  ← Android adaptive (maskable) icon
scripts/make-icons.py  ← regenerates every icon above from the brand mark
```

### App icon ("Add to Home Screen")

All icons render the KNSL brand mark (titanium sphere on obsidian) and are wired
up in `index.html`'s `<head>` plus `site.webmanifest`. On a phone, **Share →
Add to Home Screen** (iOS) or **Install app** (Android/Chrome) shows the KNSL
icon and launches full-screen. To regenerate them after a brand change, run
`python3 scripts/make-icons.py` (needs `pillow` + `numpy`).

> Note: `index.html` is a compiled artifact. If you re-export it from the design
> project, re-add the favicon / manifest / `apple-touch-icon` block in `<head>`,
> since the export won't include it.

`index.html` has **zero external build dependencies** — it runs offline by just
opening the file. No `npm install`, no bundler, no framework runtime required to deploy.

## Deploy to Vercel (via GitHub)

1. Create a new GitHub repository and push these files to the root:
   ```bash
   git init
   git add index.html vercel.json README.md
   git commit -m "KNSL immersive site"
   git branch -M main
   git remote add origin https://github.com/<you>/<repo>.git
   git push -u origin main
   ```
2. Go to https://vercel.com/new and **Import** the repository.
3. Framework Preset: **Other** (it's static — no build step).
   - Build Command: *(leave empty)*
   - Output Directory: `./` (root)
4. Click **Deploy**. Done — Vercel serves `index.html` at your domain.

### Or deploy instantly with the CLI
```bash
npm i -g vercel
vercel        # preview
vercel --prod # production
```

## Editing later

`index.html` is a **compiled** artifact — don't hand-edit it. The source of truth is
`KNSL.dc.html` in the design project; re-export to regenerate `index.html` after changes.
