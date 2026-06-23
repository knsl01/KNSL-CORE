# KNSL — Kansil Network Solutions Labs

A cinematic, single-page immersive experience for KNSL: a titanium-silver-on-obsidian
journey through the KNSL ecosystem (KNSL Legal AI, Kala, Kolekta), built as a fully
self-contained static site.

## What's in here

```
index.html      ← the entire experience, self-contained (fonts, scripts, styles inlined)
vercel.json     ← static hosting config (clean URLs + security headers)
```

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
