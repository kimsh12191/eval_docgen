---
name: docgen-generate
description: Generate static HTML from an attached local document image and render using installed Chromium.
---
Read prompts/generate.md. Verify actual image visibility by describing visible title and table shape first; stop if unavailable. Save generated.html and generation_notes.md in case folder. Use original image dimensions; for PNG read the header or use local image metadata. Run python scripts/render.py CASE/generated.html CASE/generated.png --width W --height H --log CASE/render.json. Inspect actual PNG. Do not optimize against evaluator or repair scored results unless explicitly requested as new experiment. No network, no screenshot-as-HTML, no active scripts. Never bypass checks or disable sandbox without authorization. Preserve logs if failed.