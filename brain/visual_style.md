# FocusPulse — Visual Style & Creative Spec Tokens

## Color Palette
| Token | Hex | Usage |
| --- | --- | --- |
| **Deep Slate** | `#0F172A` | Primary dark background, high-contrast headlines on light cards |
| **Focus Indigo** | `#4F46E5` | Primary brand accent, active timer ring, primary CTA button |
| **Pulse Mint** | `#10B981` | Positive progress indicators, streak completion, shield active badge |
| **Warm Paper** | `#F8FAFC` | Clean light card background, body text on dark surfaces |
| **Alert Coral** | `#F43F5E` | Distraction/interruption contrast badges (use sparingly) |

## Typography
- **Display / Headline:** Inter ExtraBold / SF Pro Display (`700`–`800` weight), tight tracking (`-0.02em`), crisp legibility on 6-inch mobile screens.
- **Body / Caption:** Inter Medium (`500` weight), line-height `1.35`, minimum `28px` rendered font size on `1080px`-wide canvases.
- **UI Numeric / Timer:** Tabular numerals (`font-variant-numeric: tabular-nums`) so `25:00` countdown badges stay visually anchored.

## Layout & Aspect Ratio Safe Zones
- **9:16 Vertical (`1080x1920`, Meta Reels / Stories / UAC Portrait):** Keep all critical headlines, logos, and CTAs clear of the top `250px` (handle/header overlay) and bottom `380px` (caption/CTA overlay), with `60px` horizontal margins.
- **1:1 Square (`1080x1080`, Meta Feed / UAC Square):** Maintain `72px` uniform outer padding; keep text coverage concise for fast feed scanning.
- **16:9 / Landscape (`1200x628`, Meta Link / UAC Landscape):** Use a 2-column split (headline + CTA left, visual timer/phone frame right) with `64px` outer padding and zero text clipping.

## Imagery & Visual Tone
- Clean, calm UI mockups showing the FocusPulse countdown ring and dimmed distracting app icons.
- Avoid cluttered neon gradients, stock-photo thumbs-up poses, or tiny unreadable UI screenshots.
- High-contrast text backing whenever placing captions over photo/video frames.
