# Markdown Writeup Converter

This folder contains `markdown_to_writeup_site.py`, a Python script that converts Markdown writeups into standalone, styled HTML pages. The converter supports one file or batches of files, can copy referenced images, and does not create an index page. It also does not insert a separate **“Full writeup”** heading before the Markdown content.

## Requirements

- Python 3.9 or newer
- `Markdown`
- `beautifulsoup4`

Install the dependencies with the same Python interpreter you will use to run the script:

```bash
python3 -m pip install Markdown beautifulsoup4
```

If your system uses a different Python command, use it consistently for installation and execution. For example, if you run the script with `python`, install with `python -m pip install Markdown beautifulsoup4`.

## Convert one Markdown file

```bash
python3 markdown_to_writeup_site.py "My Writeup.md"
```

The generated page is placed in `./writeups/` by default. Its filename is based on the Markdown H1 title, or the source filename if there is no H1.

Choose a different output folder with `--output`:

```bash
python3 markdown_to_writeup_site.py "My Writeup.md" --output ./site-pages
```

## Convert a folder in batch mode

Convert Markdown files directly inside a folder:

```bash
python3 markdown_to_writeup_site.py ./markdown-files --batch
```

To search that folder and all its subfolders:

```bash
python3 markdown_to_writeup_site.py ./markdown-files --batch --recursive
```

Batch conversion creates one standalone HTML page per Markdown file in the output directory. It does not create an index. You can set the output directory explicitly:

```bash
python3 markdown_to_writeup_site.py ./markdown-files --batch --output ./writeups
```

Each generated filename comes from the Markdown file's first H1 heading, or its filename when there is no H1. If multiple source files would produce the same HTML filename, the script stops with an error so you can give the source files unique titles.

## Include photos

Use normal Markdown image syntax in the source file:

```markdown
![Description of the image](images/example.png)
```

The script checks for a referenced image beside the Markdown file and in an optional photo folder. Add `--photos` to specify that folder:

```bash
python3 markdown_to_writeup_site.py "My Writeup.md" --photos ./photos
```

For batch conversion, photo folders can be organized by Markdown filename. For example, use `photos/Taskflow/` for `Taskflow.md`:

```bash
python3 markdown_to_writeup_site.py ./markdown-files --batch --photos ./photos
```

The converter checks a matching per-file subfolder first, then the shared photo folder, and also checks beside each Markdown source file. Images it finds are copied into `writeups/images/<article-slug>/` (or the matching output directory) so the HTML pages can use local copies.

## Optional page settings

For a single file, you can set the title, category, difficulty, description, output folder, and an optional notice:

```bash
python3 markdown_to_writeup_site.py "My Writeup.md" \
  --output ./writeups \
  --title "My Writeup" \
  --category "Linux" \
  --difficulty Easy \
  --description "A short summary shown under the page title." \
  --notice "Authorized lab notes."
```

`--difficulty` accepts `Easy`, `Medium`, `Hard`, or `Unspecified`. The converter also supports repeatable `--concept` and `--lesson` options for optional summary panels. In batch mode, title and description are taken from each file; category, difficulty, summary options, and notice apply to every generated page. `--title` is only for single-file mode.

## Content and formatting

The converter renders Markdown headings, paragraphs, lists, tables, images, and fenced code blocks. Generated pages include their styling and a copy button for code blocks. The article body begins directly after the page introduction; no extra **“Full writeup”** divider is generated.

## Troubleshooting

### `ModuleNotFoundError: No module named 'markdown'`

Install the packages with the same interpreter used to run the script. For example:

```bash
python3 -m pip install Markdown beautifulsoup4
python3 markdown_to_writeup_site.py "My Writeup.md"
```

Avoid installing with one Python or `pip` command and running the script with another Python environment.

### An image is not found

Check that the Markdown image path is correct and that the file exists beside the Markdown source or inside the supplied `--photos` folder. The script warns when it cannot locate an image and leaves that Markdown image reference unchanged.

### Batch mode reports a duplicate filename

Give the Markdown files unique first-level `#` headings, or change the source filenames so each one converts to a different HTML filename.
