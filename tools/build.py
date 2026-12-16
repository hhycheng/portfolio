#!/usr/bin/env python3
"""Build the static site for chenghannah.com.

The pages are designed on a Claude design canvas (.dc.html boards) and the case
studies are standalone HTML folders. This script turns a snapshot of those into
plain static files that GitHub Pages can serve.

Usage:
    python3 tools/build.py --boards DIR --blobmap FILE --delight DIR --motimates DIR [--out .]

--boards    folder with Main.dc.html, About.dc.html, Craft.dc.html
--blobmap   TSV of: blob_id <TAB> extension <TAB> path to the file on disk
--delight   folder of the Delight case study (index.html, img/, proto/, js/, brand/)
--motimates folder of the MotiMates case study (index.html, img/, vid/, brand/)

Re-running replaces index.html, about/, craft/, delight/, motimates/, assets/.
"""
import argparse, html, json, os, re, shutil

PAGES = {  # board -> output folder ("" is the site root)
    "Main.dc.html": "",
    "Craft.dc.html": "craft",
    "About.dc.html": "about",
}
ROUTE = {"Main.dc.html": "/", "Craft.dc.html": "/craft/", "About.dc.html": "/about/"}
CANVAS_URL = "https://claude.ai/artifact/3EAfC5cSFHb2LU8uK5rx2M"
CASE_URLS = {
    "https://claude.ai/artifact/VpwhtVnzGgQfW3JFzzqDZv": "/delight/",
    "https://claude.ai/artifact/5XXebSTMSAhVBNbomVS8R7": "/motimates/",
}
ICON_LINKS = (
    '<link rel="icon" type="image/svg+xml" href="/brand/favicon.svg">\n'
    '<link rel="icon" type="image/png" sizes="32x32" href="/brand/favicon-32.png">\n'
    '<link rel="apple-touch-icon" href="/brand/apple-touch-icon.png">\n'
)
HEAD_EXTRA = '<meta name="viewport" content="width=device-width, initial-scale=1">\n' + ICON_LINKS


# Coming back with the browser's back button restores the work page from cache with the
# slide-out still applied; put the content back right away.
RESTORE_JS = (
    "<script>addEventListener('pageshow',function(e){if(!e.persisted)return;"
    "document.querySelectorAll('header ~ *').forEach(function(el){el.style.transition='none';"
    "el.style.transform='';el.style.opacity=''});});</script>\n"
)


# The brush loader is for first visits only. Hide it before first paint when the visitor
# comes from another page of the site (the canvas did this with an image onload hack,
# which fires too late on the real site).
SKIP_LOADER = (
    "<script>try{if(document.referrer&&new URL(document.referrer).origin===location.origin)"
    "document.documentElement.classList.add('hc-skip')}catch(e){}</script>\n"
    "<style>html.hc-skip #hc-loader{display:none!important}</style>\n"
)


def load_blobmap(path):
    m = {}
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if not line:
            continue
        bid, ext, src = line.split("\t")
        m[bid] = (ext, src)
    return m


def asset_name(bid, ext, src):
    base = os.path.basename(src)
    stem = os.path.splitext(base)[0]
    # Files fetched straight from the canvas are named by blob id; shorten those.
    if stem == bid:
        return f"{bid[:12]}.{ext}"
    return base


def common_fixes(s):
    # Case study buttons open in the same tab on the real site.
    for old, new in CASE_URLS.items():
        s = s.replace(f'href="{old}" target="_blank" rel="noopener"', f'href="{new}"')
        s = s.replace(f'href="{old}"', f'href="{new}"')
    # mailto links only had target=_blank for the sandboxed canvas.
    s = re.sub(r'(href="mailto:[^"]*")\s+target="_blank"(\s+rel="noopener")?', r"\1", s)
    return s


def build_board(name, boards, blobmap, used, out):
    src = open(os.path.join(boards, name), encoding="utf-8").read()
    title = re.search(r"<title>(.*?)</title>", src, re.S).group(1).strip()
    helmet = re.search(r"<helmet>(.*?)</helmet>", src, re.S).group(1)
    body = re.search(r"<x-dc>(.*?)</x-dc>", src, re.S).group(1)
    body = re.sub(r"<helmet>.*?</helmet>", "", body, flags=re.S)

    # Template values: defaults from the board's data-props.
    props = {}
    m = re.search(r"data-props='(.*?)'", src, re.S)
    if m:
        for k, v in json.loads(html.unescape(m.group(1))).items():
            if isinstance(v, dict) and "default" in v:
                props[k] = v["default"]

    def sub_prop(mm):
        k = mm.group(1).strip()
        if k not in props:
            raise SystemExit(f"{name}: no default for template value {k}")
        return str(props[k])

    body = re.sub(r"\{\{\s*([A-Za-z_$][\w$]*)\s*\}\}", sub_prop, body)

    doc = (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        f"<title>{title}</title>\n{HEAD_EXTRA}{helmet.strip()}\n</head>\n<body>\n"
        f"{body.strip()}\n</body>\n</html>\n"
    )

    def sub_blob(mm):
        bid = mm.group(1)
        if bid not in blobmap:
            raise SystemExit(f"{name}: blob {bid} missing from blob map")
        ext, path = blobmap[bid]
        fname = asset_name(bid, ext, path)
        used[fname] = path
        return f"/assets/{fname}"

    doc = re.sub(r"/_blob/([0-9a-f]{32})", sub_blob, doc)
    for board, route in ROUTE.items():
        doc = re.sub(rf'href="{re.escape(board)}(#[^"]*)?"', lambda mm, r=route: f'href="{r}{mm.group(1) or ""}"', doc)
    doc = common_fixes(doc)
    if name == "Main.dc.html":
        doc = doc.replace("</body>", RESTORE_JS + "</body>")
        doc = doc.replace("</head>", SKIP_LOADER + "</head>", 1)
    if "_blob" in doc or ".dc.html" in doc:
        raise SystemExit(f"{name}: unresolved canvas reference left in output")

    folder = os.path.join(out, PAGES[name])
    os.makedirs(folder, exist_ok=True)
    open(os.path.join(folder, "index.html"), "w", encoding="utf-8").write(doc)


def fix_case_study(path):
    s = open(path, encoding="utf-8").read()
    s = re.sub(
        rf'href="{re.escape(CANVAS_URL)}"([^>]*)>(\s*)(craft|about)\b',
        lambda m: f'href="/{m.group(3)}/"{m.group(1)}>{m.group(2)}{m.group(3)}',
        s,
    )
    s = s.replace(f'href="{CANVAS_URL}"', 'href="/"')
    s = re.sub(r'<link rel="icon"[^>]*href="brand/favicon.png"[^>]*>', ICON_LINKS.strip(), s)
    # The slide-out script looked for links to the canvas artifact; on the site they point at /.
    s = s.replace("\"a[href*='\"+HOME+\"']\"", "\"a[href^='/']:not([href^='//'])\"")
    # Load the heavy prototype iframes only when they come near the screen.
    s = re.sub(r'<iframe(?![^>]*loading=)', '<iframe loading="lazy"', s)
    s = common_fixes(s)
    if "claude.ai/artifact" in s:
        raise SystemExit(f"{path}: artifact link left in output")
    open(path, "w", encoding="utf-8").write(s)


def copy_case_study(src, dst, skip=("app", "__pycache__")):
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(
        src, dst,
        ignore=lambda d, names: [n for n in names if n in skip or n.endswith((".py", ".zip"))],
    )
    fix_case_study(os.path.join(dst, "index.html"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--boards", required=True)
    ap.add_argument("--blobmap", required=True)
    ap.add_argument("--delight", required=True)
    ap.add_argument("--motimates", required=True)
    ap.add_argument("--out", default=".")
    a = ap.parse_args()

    blobmap = load_blobmap(a.blobmap)
    assets = os.path.join(a.out, "assets")
    if os.path.exists(assets):
        shutil.rmtree(assets)
    os.makedirs(assets)
    used = {}
    for board in PAGES:
        build_board(board, a.boards, blobmap, used, a.out)
    for fname, path in sorted(used.items()):
        shutil.copyfile(path, os.path.join(assets, fname))
    copy_case_study(a.delight, os.path.join(a.out, "delight"))
    copy_case_study(a.motimates, os.path.join(a.out, "motimates"))
    print(f"built 3 pages, {len(used)} assets, 2 case studies")


if __name__ == "__main__":
    main()
