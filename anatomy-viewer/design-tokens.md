# Design tokens: Anatomy Explorer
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
