# Skill Playbook — Mobile Creative Specs & Storyboards

## Static Image Dimensions (Exact Pixels Verified by Pillow)
| Aspect Ratio | Dimensions | Primary Placement | Safe Zone Rules |
| --- | --- | --- | --- |
| **`9:16`** | `1080 x 1920` | Meta Reels / Stories / UAC Portrait | Clear top `250px` and bottom `380px`; `60px` side margins |
| **`1:1`** | `1080 x 1080` | Meta Feed / UAC Square | `72px` uniform outer padding |
| **`16:9`** | `1200 x 628` | Meta Link / UAC Landscape | `64px` outer padding, 2-column split layout |

## Static Creative Rules
- Render locally via HTML/CSS + headless Playwright (`$0` API cost default).
- Use brand tokens from `brain/visual_style.md` (`#0F172A`, `#4F46E5`, `#10B981`, `#F8FAFC`).
- Keep overlay headlines crisp (<= 8 words) so text stays readable on small mobile viewports.
- Record `file_path`, `aspect_ratio`, `width_px`, `height_px`, `file_size_bytes`, `safe_zone_compliant`, and `cost_usd` inside `MediaManifest`.

## UGC Video Storyboard Schema
- Every UGC ad maps to at least **3 ordered beats** covering `0s -> 30s` with `end_sec > start_sec`.
- Each beat specifies: `start_sec`, `end_sec`, `visual_direction`, `on_screen_text`, and `voiceover_line`.
