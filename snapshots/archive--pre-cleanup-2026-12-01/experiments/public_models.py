"""Local CPU exploratory image-to-HTML generation. Arguments: forms repo, llama directory, workdir."""

import base64, json, subprocess, sys, time, urllib.request
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw

forms = Path(sys.argv[1]) / "docgen/forms"
models = Path(sys.argv[2])
out = Path(sys.argv[3])
out.mkdir(exist_ok=True)
ids = ["hf244", "hf043", "gov_business_proof", "gov_business_registration"]
for fid in ids:
    src = (
        forms / fid / "look/original.pdf"
        if fid.startswith("hf")
        else forms / "official_sources" / (fid + ".pdf")
    )
    subprocess.run(
        [
            "pdftoppm",
            "-png",
            "-singlefile",
            "-f",
            "1",
            "-l",
            "1",
            "-scale-to-x",
            "794",
            "-scale-to-y",
            "-1",
            src,
            out / fid,
        ],
        check=True,
    )
    if fid.startswith("hf"):
        meta = json.loads((forms / fid / "fields.json").read_text())
        im = Image.open(out / (fid + ".png")).convert("RGB")
        s = im.width / meta["pages"][0]["width"]
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 13
        )
        boxes = []
        for x in meta["items"]:
            if x.get("t") != "text" or x.get("page") != 0 or "rect" not in x:
                continue
            a, b, c, d = [round(v * s) for v in x["rect"]]
            if (
                c - a < 40
                or d - b < 14
                or any(a < r and l < c and b < t and y < d for l, y, r, t in boxes)
            ):
                continue
            boxes.append((a, b, c, d))
            draw = ImageDraw.Draw(im)
            draw.rectangle((a, b, c, d), fill="white")
            draw.text((a + 1, b), str(3421 + 112 * len(boxes)), font=font, fill="black")
            if len(boxes) == 4:
                break
        im.save(out / (fid + ".png"))
        (out / (fid + "-tracers.json")).write_text(
            json.dumps([str(3421 + 112 * (i + 1)) for i in range(len(boxes))])
        )
for name in ["SmolVLM", "Qwen2"]:
    model = next(models.glob(name + "*.gguf"))
    proj = next(models.glob("mmproj-" + name + "*.gguf"))
    log = (out / (name + ".log")).open("w")
    server = subprocess.Popen(
        [
            models / "llama-b12898/llama-server",
            "-m",
            model,
            "--mmproj",
            proj,
            "--host",
            "127.0.0.1",
            "--port",
            "18356",
            "-t",
            "2",
            "-tb",
            "2",
            "-c",
            "4096",
            "-np",
            "1",
            "-ngl",
            "0",
        ],
        stdout=log,
        stderr=log,
    )
    try:
        for _ in range(180):
            if server.poll() is not None:
                raise RuntimeError((out / (name + ".log")).read_text()[-1500:])
            try:
                if (
                    urllib.request.urlopen(
                        "http://127.0.0.1:18356/health", timeout=1
                    ).status
                    == 200
                ):
                    break
            except Exception:
                time.sleep(1)
        for fid in ids:
            uri = (
                "data:image/png;base64,"
                + base64.b64encode((out / (fid + ".png")).read_bytes()).decode()
            )
            for mode in ["faithful", "reorder"]:
                prompt = (
                    'Convert this Korean form image into compact editable HTML. Preserve visible Korean field labels and values. Mark each value as <span data-field="id">value</span>. '
                    + (
                        "Reproduce the original layout."
                        if mode == "faithful"
                        else "Rearrange the field groups into a new layout while preserving the same labels and values."
                    )
                    + " Output HTML only."
                )
                body = {
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {"type": "image_url", "image_url": {"url": uri}},
                                {"type": "text", "text": prompt},
                            ],
                        }
                    ],
                    "temperature": 0,
                    "seed": 42,
                    "max_tokens": 768,
                }
                req = urllib.request.Request(
                    "http://127.0.0.1:18356/v1/chat/completions",
                    data=json.dumps(body).encode(),
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(req, timeout=1200) as f:
                    result = json.load(f)
                row = {
                    "form": fid,
                    "model": name,
                    "mode": mode,
                    "usage": result["usage"],
                    "finish": result["choices"][0]["finish_reason"],
                    "text": result["choices"][0]["message"]["content"],
                }
                (out / (name + "_" + fid + "_" + mode + ".json")).write_text(
                    json.dumps(row, ensure_ascii=False)
                )
    finally:
        server.terminate()
        server.wait()
        log.close()
