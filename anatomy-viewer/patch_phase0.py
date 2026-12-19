#!/usr/bin/env python3
"""Phase 0: design tokens + variable-driven re-skin. Run from the project root.
Backs up files to .bakN, asserts anchors, never removes existing CSS/IDs."""
import os, re, sys, shutil

ROOT = os.getcwd()
MARK = "/* PHASE0-TOKENS */"

def find(*cands):
    for c in cands:
        p = os.path.join(ROOT, c)
        if os.path.isfile(p):
            return p
    sys.exit("ERROR: none of these exist here: " + ", ".join(cands) + "\nRun this from V:\\Anatomy\\anatomy-viewer")

def backup(p):
    n = 1
    while os.path.exists(f"{p}.bak{n}"):
        n += 1
    shutil.copy2(p, f"{p}.bak{n}")
    print(f"backup -> {os.path.basename(p)}.bak{n}")

def rd(p):
    with open(p, encoding="utf-8") as f:
        return f.read()

def wr(p, s):
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)

TOP = r"""/* PHASE0-TOKENS */
/* ===== Design tokens (Anatomy Explorer) ===== */
:root {
  color-scheme: dark;
  /* surfaces */
  --bg: #050506; --surface-1: #0b0b0d; --surface-2: #111114; --surface-3: #18181c;
  --border: #232328; --border-strong: #34343b;
  /* text */
  --text: #ececee; --text-2: #a1a1aa; --text-3: #7c7c86;
  /* the one accent */
  --cyan: #22d3ee; --cyan-hover: #67e8f9; --on-cyan: #021014;
  --cyan-soft: rgba(34, 211, 238, .14); --cyan-line: rgba(34, 211, 238, .45);
  /* muted status (UI dots / warnings only; anatomy colours live in the 3D scene) */
  --origin-c: #5fae88; --insert-c: #c9954a;
  /* fonts */
  --font-sans: "Inter", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Consolas, monospace;
  /* type scale */
  --fs-1: .6875rem; --fs-2: .75rem; --fs-3: .8125rem; --fs-4: .875rem;
  --fs-5: 1rem; --fs-6: 1.25rem; --fs-7: 1.75rem;
  /* spacing */
  --sp-1: 4px; --sp-2: 8px; --sp-3: 12px; --sp-4: 16px; --sp-5: 24px; --sp-6: 32px;
  /* radii */
  --r-1: 6px; --r-2: 10px; --r-3: 14px; --r-pill: 999px;
  /* shadows / glow */
  --shadow-1: 0 1px 2px rgba(0, 0, 0, .5);
  --shadow-2: 0 8px 24px rgba(0, 0, 0, .55);
  --shadow-3: 0 16px 48px rgba(0, 0, 0, .65);
  --glow: 0 0 0 1px var(--cyan-line), 0 0 24px rgba(34, 211, 238, .22);
  --ring: 0 0 0 3px var(--cyan-soft);
  /* motion */
  --dur-1: 120ms; --dur-2: 200ms; --dur-3: 420ms;
  --ease-out: cubic-bezier(.22, 1, .36, 1);
  --ease-inout: cubic-bezier(.65, 0, .35, 1);
  /* z-index layers */
  --z-canvas: 0; --z-hud: 10; --z-panel: 20; --z-dropdown: 30; --z-tooltip: 40; --z-loading: 50;
}

/* minimal reset */
*, *::before, *::after { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body { margin: 0; }
button, input { font: inherit; color: inherit; }
img, svg { display: block; max-width: 100%; }
/* ===== end tokens ===== */

"""

BOTTOM = r"""

/* ===== PHASE0 re-skin layer: variables only ===== */
:root {
  /* remap legacy variables used above */
  --sea: var(--bg); --ink: var(--text); --paper: var(--surface-1); --line: var(--border);
  --accent: var(--cyan); --amber: var(--insert-c); --origin: var(--origin-c); --muted: var(--text-2);
  --serif: var(--font-sans); --sans: var(--font-sans);
}
html, body { background: var(--bg); color: var(--text); font-family: var(--font-sans); font-size: var(--fs-4); -webkit-font-smoothing: antialiased; }
::selection { background: var(--cyan-soft); color: var(--text); }
:focus-visible { outline: 2px solid var(--cyan); outline-offset: 2px; }
input[type="checkbox"], input[type="range"] { accent-color: var(--cyan); }
* { scrollbar-width: thin; scrollbar-color: var(--border-strong) transparent; }
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-thumb { background: var(--border-strong); border-radius: var(--r-pill); }
::-webkit-scrollbar-thumb:hover { background: var(--text-3); }
::-webkit-scrollbar-track { background: transparent; }
button, input, .chip, .tag, summary {
  transition: background-color var(--dur-2) var(--ease-out), border-color var(--dur-2) var(--ease-out),
              color var(--dur-2) var(--ease-out), box-shadow var(--dur-2) var(--ease-out);
}

.brand strong { font-weight: 600; letter-spacing: -.01em; }
.brand span { color: var(--text-3); font-family: var(--font-mono); font-size: var(--fs-1); letter-spacing: .08em; text-transform: uppercase; }
.search input { background: var(--surface-2); border: 1px solid var(--border); border-radius: var(--r-2); color: var(--text); }
.search input::placeholder { color: var(--text-3); }
.search input:hover { border-color: var(--border-strong); }
.search input:focus { outline: none; border-color: var(--cyan); box-shadow: var(--ring); }
#results { background: var(--surface-2); border: 1px solid var(--border); border-radius: var(--r-2); box-shadow: var(--shadow-3); z-index: var(--z-dropdown); }
#results button { color: var(--text); border-radius: var(--r-1); }
#results button:hover, #results button:focus-visible { background: var(--surface-3); }
#results small { color: var(--text-3); font-family: var(--font-mono); font-size: var(--fs-1); }

.controls { background: rgba(11, 11, 13, .78); -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px); border: 1px solid var(--border); border-radius: var(--r-3); box-shadow: var(--shadow-2); color: var(--text); }
#lvlName { font-weight: 600; letter-spacing: -.01em; }
#home { border: 1px solid var(--border-strong); color: var(--text-2); border-radius: var(--r-1); transition: background-color var(--dur-2) var(--ease-out), color var(--dur-2) var(--ease-out); }
#home:hover { background: var(--surface-3); color: var(--text); }
.stop { color: var(--text-3); font-family: var(--font-mono); font-size: var(--fs-2); transition: color var(--dur-2) var(--ease-out); }
.stop:hover { color: var(--text-2); }
.stop[aria-pressed="true"] { color: var(--cyan); font-weight: 500; }
#lvlNote { color: var(--text-2); }
#tip { background: var(--surface-3); border: 1px solid var(--border-strong); color: var(--text); box-shadow: var(--shadow-2); z-index: var(--z-tooltip); font-family: var(--font-mono); font-size: var(--fs-2); }
#loading { background: var(--bg); color: var(--text-2); font-family: var(--font-mono); font-size: var(--fs-3); letter-spacing: .1em; text-transform: uppercase; }

#panel { background: var(--surface-1); border-color: var(--border); color: var(--text); }
#panel h2 { font-weight: 600; letter-spacing: -.02em; font-size: var(--fs-7); }
#panel a { color: var(--cyan-hover); text-underline-offset: 2px; }
#panel a:hover { color: var(--cyan); }
.close { background: var(--surface-2); border: 1px solid var(--border); color: var(--text-2); border-radius: var(--r-1); }
.close:hover { background: var(--surface-3); color: var(--text); border-color: var(--border-strong); }
.tag { background: var(--surface-2); border: 1px solid var(--border); color: var(--text-2); font-family: var(--font-mono); font-size: var(--fs-1); }
.tag.warn { background: rgba(201, 149, 74, .1); border-color: rgba(201, 149, 74, .35); color: var(--insert-c); }
.field b { font-family: var(--font-mono); font-size: var(--fs-1); letter-spacing: .08em; text-transform: uppercase; color: var(--text-3); }
.chip { background: transparent; border: 1px solid var(--cyan-line); color: var(--cyan); }
.chip:hover:not(:disabled) { background: var(--cyan); color: var(--on-cyan); border-color: var(--cyan); box-shadow: var(--glow); }
.chip:disabled { background: transparent; border-color: var(--border); color: var(--text-3); box-shadow: none; }
details { border-top-color: var(--border); }
summary:hover { color: var(--cyan); }
.credit { color: var(--text-3); }
.credit a { color: var(--text-2); text-decoration-color: var(--border-strong); }
.credit a:hover { color: var(--cyan); }

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: .01ms !important; animation-iteration-count: 1 !important; transition-duration: .01ms !important; scroll-behavior: auto !important; }
}
"""

HEAD_ADD = """  <meta name="color-scheme" content="dark">
  <meta name="theme-color" content="#050506">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
</head>"""

TOKENS_MD = """# Design tokens: Anatomy Explorer
Style: Minimalism, dark OLED. One accent. Layer colours stay in the 3D scene.

## Colour
- bg #050506 | surface-1 #0b0b0d | surface-2 #111114 | surface-3 #18181c
- border #232328 | border-strong #34343b
- text #ececee | text-2 #a1a1aa | text-3 #7c7c86 (all >= 4.5:1 on bg)
- accent cyan #22d3ee (hover #67e8f9, on-accent #021014, soft 14%, line 45%)
- muted UI status: origin #5fae88, insertion/warn #c9954a

## Fonts
- Sans: Inter 400/500/600 (UI, headings)
- Mono: JetBrains Mono 400/500 (Latin names, tags, labels, level stops)

## Type scale (rem)
11px .6875 | 12px .75 | 13px .8125 | 14px .875 | 16px 1 | 20px 1.25 | 28px 1.75

## Spacing / radii
- 4, 8, 12, 16, 24, 32 px
- radius 6 (chips/buttons), 10 (inputs/menus), 14 (HUD cards), pill

## Shadow / glow
- shadow-1..3: soft black, 1px / 8px / 16px offsets
- glow: 1px cyan line + 24px cyan haze (hover/active only)
- focus ring: 2px cyan outline; inputs add 3px cyan-soft halo

## Motion
- 120ms (micro) | 200ms (hover, colour) | 420ms (panels, camera UI)
- ease-out cubic-bezier(.22,1,.36,1) | in-out cubic-bezier(.65,0,.35,1)
- Animate colour/opacity/transform only. prefers-reduced-motion = off.

## z-index
canvas 0 | hud 10 | panel 20 | dropdown 30 | tooltip 40 | loading 50
"""

def main():
    css = find("src/style.css", "style.css", "src/styles.css")
    html = find("index.html")
    cs = rd(css)
    hs = rd(html)
    if MARK in cs:
        sys.exit("Phase 0 already applied to " + css)
    assert hs.count("</head>") == 1, "index.html: </head> must appear exactly once"
    assert hs.count("fonts.googleapis.com") == 0, "index.html already has a font link"
    assert cs.count(":root") >= 1, "style.css: :root block not found"

    backup(css); backup(html)
    wr(css, TOP + cs.rstrip("\n") + "\n" + BOTTOM)
    wr(html, hs.replace("</head>", HEAD_ADD, 1))
    wr(os.path.join(ROOT, "design-tokens.md"), TOKENS_MD)
    print("patched:", os.path.relpath(css, ROOT), "index.html; wrote design-tokens.md")

    # Hard rule 1: list every selector main.js uses (nothing was changed or removed)
    mj = os.path.join(ROOT, "src", "main.js")
    if os.path.isfile(mj):
        js = rd(mj)
        found = set()
        for pat in (r"getElementById\(\s*['\"`]([^'\"`]+)", r"\$\(\s*['\"`]([^'\"`]+)",
                    r"querySelector(?:All)?\(\s*['\"`]([^'\"`]+)", r"closest\(\s*['\"`]([^'\"`]+)",
                    r"class(?:Name)?\s*=\s*\\?['\"`]([^'\"`]+)", r"classList\.\w+\(([^)]*)\)",
                    r"""\.id\s*=\s*['"`]([^'"`]+)"""):
            for m in re.finditer(pat, js):
                found.add(m.group(1).strip())
        out = "\n".join(sorted(found))
        wr(os.path.join(ROOT, "main-selectors.txt"), out + "\n")
        print(f"\nmain.js selectors/classes ({len(found)}), saved to main-selectors.txt:\n{out}")
    else:
        print("src/main.js not found here (selector list skipped)")

main()
