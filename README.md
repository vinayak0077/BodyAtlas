# BodyAtlas

An interactive 3D human anatomy explorer that runs entirely in the browser. The body is shown in **layers**: a level slider peels it from the outside in (muscles, skeleton, organs, nerves and vessels, brain). Click any structure to open a side panel with its description, attachments, related structures and more. Click into the brain to explore its regions.

It is a **static website**: no backend, no database. All models and data ship as files and can be hosted for free (GitHub Pages, Netlify, Cloudflare Pages).

**Try it live: [vinayak.stream/body-atlas](https://vinayak.stream/body-atlas/)**

## Features

- **Layer slider** with fade, plus an **isolate** toggle (show only the current layer, or everything up to it)
  1. Superficial muscles
  2. Deep muscles
  3. Skeleton (and joints/ligaments)
  4. Organs (visceral systems, cardiovascular, lymphoid)
  5. Nerves and vessels
  6. Brain (zoom-in mode with its own clickable regions)
- **Click to inspect**: raycast picking, highlight, camera focus
- **Side panel** built from per-structure JSON: description, origin and insertion, function, nerve and blood supply, "what you feel", clinical notes, sources
- **Clickable links** between related structures
- **Origin / insertion markers** highlighted on the model when a muscle is selected
- **Search** over all structures (command-palette style)
- **Left side mirrored in the viewer** from the right-side models, so the files stay small
- Optional checkbox to show tendons, fascia, bursae and ligaments
- Draco-compressed `.glb` models (about 7 MB for the body muscles, bones and attachments combined, down from about 40 MB raw)
- Mobile-friendly bottom sheet panel

## Tech stack

- [Three.js](https://threejs.org/) (with `DRACOLoader`) for rendering
- [Vite](https://vitejs.dev/) for dev server and build
- Plain JavaScript and CSS, no framework
- Python scripts for model/data preparation (Blender's `bpy` plus small helper scripts)

## Project structure

```
.
├── anatomy-viewer/            # The website (Vite + Three.js)
│   ├── index.html
│   ├── src/
│   │   ├── main.js            # Viewer, UI logic, search, panel
│   │   └── style.css
│   ├── public/
│   │   ├── models/            # Draco-compressed .glb files, one per layer group
│   │   ├── data/              # One JSON per structure + index.json
│   │   └── draco/             # Draco decoder
│   ├── add_*.py               # Add a new layer (joints, organs, nerves, brain) to the viewer
│   ├── patch_*.py             # One-off patches applied to main.js / style / index.html
│   └── design-tokens.md
├── anatomy_export/            # Early right-arm-only export (pipeline prototype)
├── arm_export.py              # Blender export script for the right arm
├── merge_into_viewer.py       # Copies exported models and data into the viewer
├── fill_content*.py           # Fills empty content fields for the arm structures
└── Anatomy_plan.md            # Full project plan and decisions
```

## Running locally

Requirements: [Node.js](https://nodejs.org/) (LTS recommended).

```bash
cd anatomy-viewer
npm install
npm run dev
```

Then open <http://localhost:5173>.

### Build

```bash
npm run build
```

The static site is written to `anatomy-viewer/dist`. For hosting in a sub-folder, set `base: './'` in `vite.config.js` before building. Upload the contents of `dist` to any static host.

## How the data is made

The 3D models and structure data come from the **Z-Anatomy** Blender file. The pipeline is:

1. **Blender export** (scripts run in Blender 4.1's text editor with the Z-Anatomy template): meshes are exported per layer as `.glb`, with one JSON per structure (name, layer, type, side, group, origin/insertion, text).
2. **Muscle layering**: a ray test in Blender decides which muscles are superficial and which are deep, with reviewed manual overrides.
3. **Merge** (`merge_into_viewer.py`): copies models and JSON into `anatomy-viewer/public` while keeping content already written.
4. **Compress** the GLBs with `npx @gltf-transform/cli draco`.
5. **Add layers** (`add_joints.py`, `add_organs.py`, `add_nerves.py`, `add_brain.py`): compress, copy JSON, extend `index.json` and patch the viewer.
6. **Build and deploy.**

Nerves and vessels are Blender curves in the source file; they are converted to thin tube meshes before export. Raw (uncompressed) models are kept locally in `anatomy-viewer/models_raw`.

## Status

Working locally: full body (right side plus midline, left mirrored), 6 levels, joints and ligaments, organs, nerves and vessels, and a first version of the brain with clickable regions.

Known gaps and next steps:

- Only the 17 right-arm structures have hand-drafted function, nerve supply, blood supply, "what you feel" and clinical notes. Other structures currently show the Wikipedia-derived description only.
- Brain interior access (hiding or peeling cortex, white matter, cerebellum, brainstem) is not built yet.
- Origin/insertion markers are missing for eye, tongue, face and throat muscles (not present in the source file).
- No skin layer yet (the source has no skin mesh); a translucent body shell is a possible addition.
- Spinal cord, and splitting vessels into arteries and veins.
- Mobile polish, offline cache, quiz mode.

## Medical disclaimer

This project is for **education only**. Content fields written by AI are marked `verified: false` and shown with a "not verified" badge until checked against reliable sources (Gray's Anatomy, Kenhub, TeachMeAnatomy). Do not use it for diagnosis or treatment decisions.

## License and credits

Everything derived from Z-Anatomy is released under **CC BY-SA 4.0**; derived model files stay under the same license.

- 3D models: [Z-Anatomy](https://www.z-anatomy.com/), "The libre 3D atlas of anatomy" (CC BY-SA 4.0)
- Underlying mesh data: BodyParts3D, The Database Center for Life Science (CC BY-SA 2.1 Japan)
- Definitions: Wikipedia articles (CC BY-SA 3.0), each linking back to its source article
- Brain: adapts "Brainder" and "White matter" (University of Washington) and "Cranial Nerves and Foramina" (University of Dundee, CC BY 4.0)
- Code: Three.js (MIT), Vite (MIT)

**Non-commercial parts:** the inner ear (University of Dundee, CC BY-NC-SA 4.0) and kidney (Lissie Cowley, CC BY-NC 4.0) models are non-commercial. This is fine for a free educational site, but they **must be removed if the site ever carries ads or takes payments.**
