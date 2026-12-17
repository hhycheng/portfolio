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


# Page transitions. One mechanism for every page: the browser's cross-document View
# Transitions. The site header is its own layer and stays still; the rest of the page
# slides 32px and fades (old page out in .18s, new page in in .28s). Moving right in the
# nav (work -> case study -> craft -> about) slides forward, moving left slides back.
# Entry animations that were meant for a first visit are switched off on in-site visits,
# and the nav underline slides from the tab you actually came from.
# Browsers without View Transitions just navigate; reduced motion turns it all off.
NAV_HEAD = r"""<script>(function(){
var H=document.documentElement;
function rank(u){try{u=new URL(u,location.href)}catch(e){return null}
if(u.origin!==location.origin)return null;var p=u.pathname;
if(p==="/"||p==="/index.html")return 0;if(/^\/(delight|motimates)\//.test(p))return .5;
if(/^\/craft\//.test(p))return 1;if(/^\/about\//.test(p))return 2;return null}
function tab(r){return r===null?null:Math.floor(r)}
function from(){var a=window.navigation&&navigation.activation;
if(a){if(a.from&&a.from.url)return a.from.url;if(a.navigationType)return null}
return document.referrer||null}
function apply(){var f=from(),rf=f?rank(f):null,rt=rank(location.href);
if(rf===null||rt===null){H.removeAttribute("data-hc-from");return false}
H.classList.add("hc-nav");H.setAttribute("data-dir",rt<rf?"back":"fwd");
var tf=tab(rf),tt=tab(rt);if(tf!==tt){H.setAttribute("data-hc-from","");H.style.setProperty("--hc-from",tf)}else H.removeAttribute("data-hc-from");
return true}
apply();
var isWork=rank(location.href)===0,restored=false;
function restore(){if(!isWork||restored)return;var a=window.navigation&&navigation.activation;
if(a&&a.navigationType==="traverse"){restored=true;return}
var f=from();if(!f||rank(f)!==.5)return;if(!document.body)return;restored=true;
var y=+sessionStorage.getItem("hcWorkY");
if(!y){var p=new URL(f).pathname,l=document.querySelector('a[href="'+p+'"]');
if(l){var c=l.closest("article,section,li")||l;y=c.getBoundingClientRect().top+scrollY-Math.max(0,(innerHeight-c.offsetHeight)/2)}}
if(y)scrollTo({top:y,behavior:"instant"})}
window.__hcRestore=restore;
if(isWork)addEventListener("pagehide",function(){sessionStorage.setItem("hcWorkY",String(Math.round(scrollY)))});
addEventListener("DOMContentLoaded",restore);
function offTop(){var h=document.querySelector("[data-site-header]");if(h)h.style.viewTransitionName=h.getBoundingClientRect().bottom<=0?"none":""}
addEventListener("pagereveal",function(e){restore();if(!e.viewTransition)return;if(!apply()){e.viewTransition.skipTransition();return}offTop();
e.viewTransition.finished.then(function(){var h=document.querySelector("[data-site-header]");if(h)h.style.viewTransitionName=""})});
addEventListener("pageswap",function(e){if(e.viewTransition)offTop()});
})();</script>
<style id="hc-vt">
@view-transition{navigation:auto}
[data-site-header]{view-transition-name:hc-header}
::view-transition-group(hc-header),::view-transition-new(hc-header){animation:none}
::view-transition-old(hc-header){display:none}
::view-transition-old(hc-header):only-child{display:block;animation:hc-fade .18s cubic-bezier(.4,0,1,1) reverse both}
::view-transition-new(hc-header):only-child{animation:hc-fade .23s .07s cubic-bezier(.2,.8,.2,1) both}
@keyframes hc-fade{from{opacity:0}}
::view-transition-old(root){animation:hc-out .18s cubic-bezier(.4,0,1,1) both}
::view-transition-new(root){animation:hc-in .23s .07s cubic-bezier(.2,.8,.2,1) both}
html[data-dir=back]::view-transition-old(root){animation-name:hc-out-back}
html[data-dir=back]::view-transition-new(root){animation-name:hc-in-back}
@keyframes hc-out{to{opacity:0;transform:translateX(-32px)}}
@keyframes hc-in{from{opacity:0;transform:translateX(32px)}}
@keyframes hc-out-back{to{opacity:0;transform:translateX(32px)}}
@keyframes hc-in-back{from{opacity:0;transform:translateX(-32px)}}
html.hc-nav .in:not(.qiao),html.hc-nav .ink,html.hc-nav .fi{animation:none!important}
html.hc-nav .qiao{animation-name:none,drift!important}
html[data-hc-from] .nav{--from:var(--hc-from)!important}
html:not([data-hc-from]) .nav::after{animation:none!important}
@media (prefers-reduced-motion:reduce){@view-transition{navigation:none}}
</style>
"""

# Old hand-rolled slide (JS delays + inline transforms) that this replaces.
OLD_ONCLICK = re.compile(r'\s*onclick="if\(this\.dataset\.ptGo\)[^"]*"')
OLD_PT_CSS = re.compile(r'(<!-- page transition:[^>]*-->\s*)?<style id="pt-css">.*?</style>\s*', re.S)
OLD_PT_JS = re.compile(r'<script>\s*\(function\(\)\{\s*var HOME="[^"]*".*?\}\)\(\);\s*</script>\s*', re.S)

RESUME_URL = "https://drive.google.com/file/d/1JjKMFz7NoKnto8O2cNbd2gc3O8mOICC2/view?usp=sharing"
OLD_RESUME_URLS = ["https://drive.google.com/file/d/1_jbQkRSpCjngybICvgIXn2heDDlUcLrd/view?usp=sharing"]


def styles_to_head(s):
    # Some pages carry <style> blocks at the end of <body>. The browser can paint (and a
    # view transition can reveal) the page before it parses them, which flashes unstyled
    # content. Move them, in order, to the end of <head>.
    head, sep, body = s.partition("<body")
    found = []
    body = re.sub(r"<style\b[^>]*>.*?</style>\s*", lambda m: found.append(m.group(0)) or "", body, flags=re.S)
    return head.replace("</head>", "".join(found) + "</head>", 1) + sep + body


STAMP_HEAD = '<link rel="stylesheet" href="/brand/stamp.css">\n<script src="/brand/stamp.js" defer></script>\n'


def stamp(s):
    # Contact footer: pink panel + logo stamp cursor (brand/stamp.css, brand/stamp.js).
    if "/brand/stamp.js" not in s:
        s = s.replace("</head>", STAMP_HEAD + "</head>", 1)
    return s


def transitions(s):
    s = OLD_ONCLICK.sub("", s)
    s = OLD_PT_CSS.sub("", s)
    s = OLD_PT_JS.sub("", s)
    if "ptGo" in s or 'id="pt-css"' in s or "HOME=" in s:
        raise SystemExit("old page transition code left in output")
    s = styles_to_head(s)
    s = s.replace("<header", "<header data-site-header", 1)
    s = s.replace("</head>", NAV_HEAD + "</head>", 1)
    return stamp(s)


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
    # Any resume placeholder or older resume link goes to her current resume.
    for u in OLD_RESUME_URLS:
        s = s.replace(u, RESUME_URL)
    s = s.replace('href="#resume"', f'href="{RESUME_URL}" target="_blank" rel="noopener"')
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
    doc = transitions(doc)
    if name == "Main.dc.html":
        doc = doc.replace("</head>", SKIP_LOADER + "</head>", 1)
        # Coming back from a case study, return to where the visitor was before first paint.
        doc = doc.replace("</body>", "<script>window.__hcRestore&&__hcRestore()</script>\n</body>", 1)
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
    # Load the heavy prototype iframes only when they come near the screen.
    s = re.sub(r'<iframe(?![^>]*loading=)', '<iframe loading="lazy"', s)
    s = common_fixes(s)
    s = transitions(s)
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
