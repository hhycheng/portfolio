# chenghannah.com

Hannah Cheng's portfolio. Plain static HTML served by GitHub Pages.

- `/` work, `/craft/`, `/about/` are built from the design canvas boards
- `/delight/` and `/motimates/` are the case studies
- `assets/` holds every image and video the pages use; `brand/` holds the favicon

## Rebuilding

`tools/build.py` turns a snapshot of the canvas boards (`*.dc.html`) and the case
study folders into these files. It inlines template defaults, swaps canvas blob URLs
for files in `assets/`, and rewrites links between pages.

```
python3 tools/build.py --boards <boards dir> --blobmap <blob map tsv> \
  --delight <delight dir> --motimates <motimates dir> --out .
```

The blob map is a TSV of `blob id`, `extension`, `path to the file`.
