#!/usr/bin/env python3
"""Build Cheffed recipe preview pages for GitHub Pages.

Usage: python3 tools/build.py DATA_JSON
DATA_JSON is the "data" tab of the Recipe Box Sheet as returned by the
Sheets API ({"values": [[path, json, updated, course], ...]}).
"""
import html, json, os, re, shutil, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "tools", "config.json")))
APP, SITE = CFG["app_url"], CFG["site_url"].rstrip("/")
COL = {1: "#FDE0E8", 2: "#D9F2E6", 3: "#DCEBFA", 4: "#FFE3D3", 5: "#E8E1FA", 6: "#FFF1C7"}
COURSE_COL = {"Breakfast": 6, "Starters": 2, "Mains": 4, "Sides": 3, "Snacks": 6, "Dips": 2, "Desserts": 1, "Drinks": 5, "Baby food": 1}
INK, MUTED, BG = "#3A3340", "#7D7486", "#FFF8F3"
FONT = "/usr/share/fonts/truetype/dejavu/"


def fmt_time(t):
    s = str(t or "").strip()
    s = re.sub(r"^about\s+", "", s, flags=re.I)
    s = re.sub(r"\s*\(.*\)$", "", s)
    s = re.sub(r",?\s*plus .*$", "", s, flags=re.I)
    s = re.sub(r"\bminutes?\b|\bmins?\b", "mins", s, flags=re.I)
    s = re.sub(r"(\d+(?:[-–]\d+)?)\s*(?:hours?|hrs?)\b", lambda m: m.group(1) + (" hr" if m.group(1) == "1" else " hrs"), s, flags=re.I)
    return s.replace("-", "–").rstrip("+").strip()


def facts(r):
    out = []
    if r.get("time"):
        out.append(fmt_time(r["time"]))
    if r.get("serves"):
        out.append("Serves " + str(r["serves"]))
    if r.get("chef"):
        out.append("by " + str(r["chef"]))
    return out


def wrap(draw, text, font, width):
    words, lines, line = str(text).split(), [], ""
    for w in words:
        t = (line + " " + w).strip()
        if draw.textlength(t, font=font) > width and line:
            lines.append(line)
            line = w
        else:
            line = t
    if line:
        lines.append(line)
    return lines


def card(r, path):
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    band = COL[COURSE_COL.get(r.get("course"), 3)]
    d.rectangle([0, 0, 360, H], fill=band)
    big = ImageFont.truetype(FONT + "DejaVuSerif-Bold.ttf", 230)
    letter = (r.get("title") or "?").strip()[:1].upper()
    lw = d.textlength(letter, font=big)
    d.text(((360 - lw) / 2, 170), letter, font=big, fill="#c9bfb6")
    tf = ImageFont.truetype(FONT + "DejaVuSerif-Bold.ttf", 64)
    lines = wrap(d, r.get("title", ""), tf, W - 360 - 120)
    if len(lines) > 3:
        lines = lines[:3]
        lines[-1] = lines[-1].rstrip(".,") + "…"
    y = 120
    for l in lines:
        d.text((420, y), l, font=tf, fill=INK)
        y += 80
    ff = ImageFont.truetype(FONT + "DejaVuSans.ttf", 34)
    y += 20
    for l in wrap(d, "  ·  ".join(facts(r)), ff, W - 360 - 120)[:2]:
        d.text((420, y), l, font=ff, fill=MUTED)
        y += 48
    bf = ImageFont.truetype(FONT + "DejaVuSerif-Bold.ttf", 40)
    sf = ImageFont.truetype(FONT + "DejaVuSans.ttf", 28)
    d.text((420, H - 110), "Cheffed", font=bf, fill=INK)
    d.text((420 + d.textlength("Cheffed", font=bf) + 18, H - 98), "family recipes", font=sf, fill=MUTED)
    im.save(path, optimize=True)


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Cheffed">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{img}">
{imgsize}<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{img}">
<meta name="robots" content="noindex">
<style>
:root{{--bg:#FFF8F3;--ink:#3A3340;--muted:#7D7486;--accent:#F4A7B9;--accent-ink:#3A2230}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:system-ui,-apple-system,sans-serif;display:flex;min-height:100vh;align-items:center;justify-content:center;padding:16px;box-sizing:border-box}}
main{{max-width:420px;width:100%;text-align:center}}
img{{width:100%;border-radius:16px;box-shadow:0 6px 24px rgba(0,0,0,.12)}}
h1{{font-family:Georgia,serif;margin:16px 0 4px}}
p{{color:var(--muted);margin:0 0 18px}}
a{{display:inline-block;background:var(--accent);color:var(--accent-ink);text-decoration:none;padding:12px 22px;border-radius:999px;font-weight:600}}
</style>
<script>location.replace({app} + "?r=" + encodeURIComponent({rid}));</script>
</head><body><main>
<img src="{img}" alt="">
<h1>{title_h}</h1>
<p>{desc_h}</p>
<a href="{app_h}?r={rid_q}">Open in Cheffed</a>
</main></body></html>
"""

NOT_FOUND = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cheffed</title>
<script>
(function () {
  var m = location.pathname.match(/\\/r\\/([^\\/?#]+)/);
  location.replace(APP + (m ? "?r=" + encodeURIComponent(decodeURIComponent(m[1])) : ""));
})();
</script></head><body style="font-family:system-ui,sans-serif;background:#FFF8F3;color:#3A3340;text-align:center;padding:40px 16px">
<p>Opening Cheffed…</p><p><a href="APP_H">Tap here if it doesn't open</a></p></body></html>
"""


def main():
    rows = json.load(open(sys.argv[1]))["values"][1:]
    recs = []
    for row in rows:
        if not row or not row[0].startswith("recipes/"):
            continue
        try:
            r = json.loads(row[1])
        except Exception:
            continue
        if r.get("addedBy") == "Test" or not r.get("title"):
            continue
        r["id"] = row[0].split("/", 1)[1]
        if len(row) > 3 and row[3]:
            r["course"] = row[3]
        recs.append(r)

    for sub in ("r", "img"):
        shutil.rmtree(os.path.join(ROOT, sub), ignore_errors=True)
        os.makedirs(os.path.join(ROOT, sub))

    for r in recs:
        rid = r["id"]
        photo = str(r.get("photo") or "")
        if photo.startswith("drv-"):
            img, size = "https://lh3.googleusercontent.com/d/" + photo[4:] + "=w1200", ""
        else:
            card(r, os.path.join(ROOT, "img", rid + ".png"))
            img = SITE + "/img/" + rid + ".png"
            size = '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
        title = r["title"].strip()
        desc = " · ".join(facts(r)) or "A family recipe on Cheffed"
        os.makedirs(os.path.join(ROOT, "r", rid))
        with open(os.path.join(ROOT, "r", rid, "index.html"), "w") as f:
            f.write(PAGE.format(
                title=html.escape(title, quote=True), title_h=html.escape(title), desc=html.escape(desc, quote=True), desc_h=html.escape(desc),
                url=html.escape(SITE + "/r/" + rid + "/", quote=True), img=html.escape(img, quote=True), imgsize=size,
                app=json.dumps(APP).replace("/", "\\/"), rid=json.dumps(rid), app_h=html.escape(APP, quote=True), rid_q=html.escape(rid, quote=True)))

    with open(os.path.join(ROOT, "404.html"), "w") as f:
        f.write(NOT_FOUND.replace("APP_H", html.escape(APP, quote=True)).replace("APP", json.dumps(APP).replace("/", "\\/")))
    with open(os.path.join(ROOT, "index.html"), "w") as f:
        f.write('<!doctype html><meta charset="utf-8"><title>Cheffed</title><script>location.replace(%s);</script><a href="%s">Open Cheffed</a>\n'
                % (json.dumps(APP).replace("/", "\\/"), html.escape(APP, quote=True)))
    open(os.path.join(ROOT, ".nojekyll"), "w").close()
    print(len(recs), "recipe pages built")


if __name__ == "__main__":
    main()
