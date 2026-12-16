#!/usr/bin/env python3
"""Convert a Markdown writeup into one self-contained, styled HTML article.

The HTML page is written directly into the output folder (default: ./writeups).
Optional photos are copied into ./writeups/images/<article-slug>/ and linked locally.

Requires Python 3.9+ and Markdown: python -m pip install Markdown
"""
from __future__ import annotations

import argparse
import html
import re
import shutil
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

import markdown
from bs4 import BeautifulSoup

CSS = r''' :root{color-scheme:dark;--bg:#101722;--surface:#192332;--border:#354458;--text:#e4eaf2;--muted:#aab8c9;--accent:#a3e635}*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at top,#1b2b37 0,#101722 55%);background-attachment:fixed;color:var(--text);font:16px/1.65 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}a{color:var(--accent)}button{font:inherit}a:focus-visible,button:focus-visible{outline:2px solid var(--accent);outline-offset:4px}.top{position:sticky;top:0;background:#111b28f5;backdrop-filter:blur(12px);border-bottom:1px solid var(--border);z-index:2}.bar{max-width:1160px;margin:auto;display:flex;align-items:center;justify-content:space-between;padding:12px 24px;gap:18px}.brand{display:flex;align-items:center;gap:12px;color:var(--accent);font-weight:750;text-decoration:none}.mark{display:grid;place-items:center;background:#263347;color:var(--accent);width:40px;height:40px;border-radius:10px;font-family:monospace;font-size:23px}.navlink{color:#dce6ef;font-size:14px;text-decoration:none}.navlink:hover{color:var(--accent)}main{max-width:1100px;margin:auto;padding:38px 24px 70px}.article{max-width:1050px;margin:auto}.crumb{display:inline-block;margin-bottom:24px;font-size:15px;color:var(--accent);text-decoration:none}.hero{display:block;padding-bottom:24px;border-bottom:1px solid var(--border)}.hero-row{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:16px}.eyebrow{font-size:12px;letter-spacing:.15em;text-transform:uppercase;color:var(--accent);font-weight:700}.badge{font-size:12px;line-height:1.3;padding:5px 10px;border-radius:7px;background:#263347;color:var(--accent)}h1,h2,h3,h4,p{margin-top:0}h1{font-size:clamp(38px,6vw,58px);line-height:1.08;letter-spacing:-.045em;margin:0 0 18px;color:#f4f7fa}.hero p{max-width:800px;margin:0;color:#c3cedb;font-size:19px}.summary{margin:26px 0;padding:22px 26px;border:1px solid var(--border);border-radius:12px;background:linear-gradient(110deg,#192635,#151f2c)}.summary h2{font-size:24px;line-height:1.3;color:#f4f7fa;margin:0 0 12px}.summary ul{padding-left:23px;margin:0}.summary li{padding:3px 0;color:#d5deea}.notice{font-size:14px;color:#c3cedb;margin:24px 0}.writeup-content{color:var(--text);overflow-wrap:anywhere}.writeup-content h2,.writeup-content h3,.writeup-content h4{color:#f4f7fa;margin:32px 0 12px;line-height:1.3}.writeup-content h2{font-size:25px}.writeup-content h3{font-size:20px}.writeup-content p{color:#e4eaf2;line-height:1.8}.writeup-content ul,.writeup-content ol{padding-left:26px;margin:12px 0 22px}.writeup-content li{padding:4px 0;color:#e4eaf2}.writeup-content strong{color:#f4f7fa}.writeup-content code{font-family:ui-monospace,SFMono-Regular,Consolas,monospace}.writeup-content p code{background:#263347;border:1px solid var(--border);border-radius:4px;padding:2px 5px;font-size:.92em}.writeup-content pre{background:#080e17;padding:18px;overflow:auto;white-space:pre;border:1px solid var(--border);border-radius:8px;margin:0 0 20px;line-height:1.55}.writeup-content pre code{background:none;border:0;padding:0;color:#e4eaf2;font-size:13px;white-space:pre}.copy-code{display:block;margin:16px 0 0;color:var(--text);background:#263347;border:1px solid #526179;border-radius:6px;padding:7px 12px;cursor:pointer;font-size:13px}.copy-code+pre{margin-top:0}.copy-code:hover{border-color:var(--accent);color:var(--accent)}.writeup-content img{max-width:100%;height:auto;border:1px solid var(--border);border-radius:8px}.writeup-content table{display:block;overflow:auto;border-collapse:collapse;margin:18px 0;width:100%}.writeup-content td,.writeup-content th{border:1px solid #425169;padding:8px;text-align:left}.writeup-content th{background:#192332;color:#f4f7fa}.writeup-content blockquote{border-left:3px solid var(--accent);margin:18px 0;padding:4px 16px;color:#c3cedb;background:#121c28}.writeup-content hr{border:0;border-top:1px solid var(--border);margin:28px 0}.writeup-content a{color:var(--accent)}.footer{border-top:1px solid var(--border);padding:22px;color:var(--muted);font-size:13px;text-align:center}@media(max-width:650px){main{padding:26px 16px 48px}.bar{padding:12px 16px}.hero-row{align-items:flex-start}.hero p{font-size:17px}.summary{padding:18px}}'''.strip()

COPY_JS = r'''document.querySelectorAll('.writeup-content pre').forEach(pre=>{const b=document.createElement('button');b.type='button';b.className='copy-code';b.textContent='Copy';pre.before(b);b.addEventListener('click',async()=>{try{await navigator.clipboard.writeText(pre.innerText)}catch(e){const t=document.createElement('textarea');t.value=pre.innerText;t.style.position='fixed';t.style.opacity='0';document.body.append(t);t.select();document.execCommand('copy');t.remove()}b.textContent='Copied';setTimeout(()=>b.textContent='Copy',1300)})});'''


def slugify(value: str) -> str:
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", value.lower())).strip("-") or "writeup"


def first_paragraph(source: str) -> str:
    for block in re.split(r"\n\s*\n", source.strip()):
        block = block.strip()
        if block and not block.startswith(("#", "```", "!", "|", ">")):
            return re.sub(r"[`*_>#]", "", block).replace("\n", " ").strip()[:250]
    return "Full writeup and study notes."


def rewrite_images(source: str, md_file: Path, photo_dir: Path | None, output_dir: Path, slug: str) -> str:
    image_dir = output_dir / "images" / slug

    def replace(match: re.Match[str]) -> str:
        alt, url = match.group(1), match.group(2).strip()
        if re.match(r"^(https?:|data:)", url, re.I):
            return match.group(0)
        decoded = unquote(url.split("#", 1)[0].split("?", 1)[0])
        rel = PurePosixPath(decoded)
        candidates = [md_file.parent / Path(*rel.parts)]
        if photo_dir:
            candidates.extend([photo_dir / Path(*rel.parts), photo_dir / Path(rel.name)])
        image = next((p for p in candidates if p.is_file()), None)
        if image is None:
            print(f"Warning: image not found, leaving reference unchanged: {url}")
            return match.group(0)
        image_dir.mkdir(parents=True, exist_ok=True)
        target = image_dir / image.name
        if target.exists() and target.resolve() != image.resolve():
            target = image_dir / f"{image.stem}-{len(list(image_dir.iterdir()))}{image.suffix}"
        if target.resolve() != image.resolve():
            shutil.copy2(image, target)
        return f"![{alt}](images/{slug}/{target.name})"

    return re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", replace, source)


def summary_section(title: str, values: list[str]) -> str:
    if not values:
        return ""
    items = "".join(f"<li>{html.escape(item)}</li>" for item in values)
    return f'<section class="summary"><h2>{html.escape(title)}</h2><ul>{items}</ul></section>'


def convert_one(md_file: Path, args: argparse.Namespace, photo_dir: Path | None) -> Path:
    original = md_file.read_text(encoding="utf-8-sig")
    heading_match = re.match(r"^\s*#\s+(.+?)\s*\n+", original)
    title = args.title or (heading_match.group(1).strip() if heading_match else md_file.stem)
    body_md = original[heading_match.end():] if heading_match else original
    slug = slugify(title)
    description = args.description or first_paragraph(body_md)
    output_dir = args.output.expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    body_md = rewrite_images(body_md, md_file, photo_dir, output_dir, slug)
    rendered = markdown.markdown(body_md, extensions=["fenced_code", "tables", "sane_lists"])
    body = BeautifulSoup(rendered, "html.parser")
    for code in body.select("pre code"):
        if not code.get("class"):
            code["class"] = ["language-bash"]

    badge_class = args.difficulty.lower() if args.difficulty.lower() in {"easy", "medium", "hard"} else "unspecified"
    summaries = summary_section("Security concepts", args.concept) + summary_section("Defensive lessons", args.lesson)
    notice = f'<p class="notice">{html.escape(args.notice)}</p>' if args.notice else ""
    result = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="{html.escape(description, quote=True)}"><title>{html.escape(title)} | Security Writeups</title><style>{CSS}</style></head>
<body><header class="top"><nav class="bar"><span class="brand"><span class="mark">&gt;_</span> Security Writeups</span></nav></header>
<main><article class="article"><div class="hero"><div class="hero-row"><span class="eyebrow">{html.escape(args.category)}</span><span class="badge {badge_class}">{html.escape(args.difficulty)}</span></div><h1>{html.escape(title)}</h1><p>{html.escape(description)}</p></div>{summaries}{notice}<div class="writeup-content">{body}</div></article></main><footer class="footer">Security Writeups · Lab study notes &amp; defensive security</footer><script>{COPY_JS}</script></body></html>'''
    page_path = output_dir / f"{slug}.html"
    page_path.write_text(result, encoding="utf-8")
    return page_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert Markdown writeups into standalone styled HTML pages in a writeups folder.")
    parser.add_argument("input_path", type=Path, help="A .md file, or a folder when using --batch")
    parser.add_argument("--batch", action="store_true", help="Convert every .md/.markdown file in input_path")
    parser.add_argument("--recursive", action="store_true", help="With --batch, also scan subfolders")
    parser.add_argument("--photos", type=Path, help="Optional photo folder; batch mode checks per-file subfolders named after the Markdown filename first")
    parser.add_argument("--output", type=Path, default=Path("writeups"), help="Output folder (default: ./writeups)")
    parser.add_argument("--title", help="Page title for single-file mode; batch mode uses each file's first H1 or filename")
    parser.add_argument("--category", default="Security Notes", help="Small category label above each page title")
    parser.add_argument("--difficulty", choices=["Easy", "Medium", "Hard", "Unspecified"], default="Unspecified")
    parser.add_argument("--description", help="Short page description; batch mode uses each file's first paragraph")
    parser.add_argument("--concept", action="append", default=[], help="Security concepts summary item (repeatable)")
    parser.add_argument("--lesson", action="append", default=[], help="Defensive lessons summary item (repeatable)")
    parser.add_argument("--notice", default="", help="Optional notice shown before each full writeup")
    args = parser.parse_args()

    source = args.input_path.expanduser().resolve()
    photo_root = args.photos.expanduser().resolve() if args.photos else None
    if photo_root and not photo_root.is_dir():
        parser.error(f"Photo folder does not exist: {photo_root}")

    if args.batch:
        if not source.is_dir():
            parser.error("With --batch, input_path must be a directory containing Markdown files.")
        candidates = source.rglob("*") if args.recursive else source.iterdir()
        files = sorted(p for p in candidates if p.is_file() and p.suffix.lower() in {".md", ".markdown"})
        if not files:
            parser.error(f"No .md or .markdown files found in {source}")
        if args.title:
            parser.error("--title is for single-file mode; in batch mode titles come from each file's H1 or filename.")
    else:
        if not source.is_file() or source.suffix.lower() not in {".md", ".markdown"}:
            parser.error(f"Input must be an existing Markdown file; use --batch for a directory: {source}")
        files = [source]

    slugs = []
    for md_file in files:
        raw = md_file.read_text(encoding="utf-8-sig")
        heading = re.match(r"^\s*#\s+(.+?)\s*\n+", raw)
        title = args.title if not args.batch and args.title else (heading.group(1).strip() if heading else md_file.stem)
        slugs.append(slugify(title))
    if len(slugs) != len(set(slugs)):
        parser.error("Two or more input files resolve to the same HTML filename; use unique H1 titles or process them separately.")

    for md_file in files:
        photo_dir = photo_root
        if photo_root and args.batch:
            for candidate in (photo_root / md_file.stem, photo_root / slugify(md_file.stem)):
                if candidate.is_dir():
                    photo_dir = candidate
                    break
            else:
                # Windows folder names are commonly capitalized differently from the Markdown filename.
                matching = next(
                    (p for p in photo_root.iterdir()
                     if p.is_dir() and p.name.casefold() in {md_file.stem.casefold(), slugify(md_file.stem).casefold()}),
                    None,
                )
                if matching:
                    photo_dir = matching
        page_path = convert_one(md_file, args, photo_dir)
        print(f"Created page: {page_path}")
        images = page_path.parent / "images" / page_path.stem
        if images.is_dir():
            print(f"  Photos: {images}")
    print(f"Finished: {len(files)} page(s) in {args.output.expanduser().resolve()}")


if __name__ == "__main__":
    main()
