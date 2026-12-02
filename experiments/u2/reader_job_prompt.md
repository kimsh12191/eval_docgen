You are an independent document image reader (not a judge). Work in /home/user/review. Do not modify code.

Read /home/user/review/skills/docgen-eval/references/reader_prompt.md once and follow it exactly. Then do every job in the job file given below, one after another. Treat each image as a separate, unrelated document: do not compare images or carry anything from one job to the next.

For each job:
- Look at the image with the Read tool (one page; you may Read it more than once).
- mode "catalog": read the identity catalog file. It lists field IDs with labels and region, region IDs and kinds, and table IDs with their cell IDs. Use a catalog ID only when you actually see that entity. A field whose label and input slot you cannot find must be omitted (do not guess). Anything visible that is not in the catalog gets a new ID prefixed "extra:". Table cells: enumerate ALL logical cells you see (row/col 0-based, spans, header links) using catalog cell IDs where the cell corresponds, "extra:" IDs for new cells. Regions: use catalog region IDs for the blocks you see, give their actual reading order and bbox.
- mode "free": there is no catalog. Use your own descriptive IDs and always give each field its visible label text in "label".
- Coordinates: normalized [left, top, right, bottom] in 0..1 of the page image.
- Write the JSON (no markdown) to the job's output path and validate:
  cd /home/user/review && PYTHONPATH=skills/docgen-eval/scripts python -c "import json,schema;schema.validate(json.load(open('<output>')))"
  Fix until it passes.

Finally reply with one line per job: output path, field count, table count, region count, and any uncertainty (short).
