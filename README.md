# textbook-pdf-cleaner

Remove watermark layers from scanned PDF textbooks.  
Designed for Chinese exam-prep PDFs shared via cloud drives.

## What it can do

| Supported | Not supported |
|-----------|---------------|
| ✅ BT...ET footer text ("共享资料", "bilibili.com") | ❌ Watermark burned into the scanned image itself |
| ✅ Artifact / Watermark tagged form layers | ❌ Watermark as background image / tiled pattern |
| ✅ Corner QR code / logo (50-400px at page edges) | ❌ Watermark drawn with vector paths |
| ✅ Clickable annotation links over QR area | ❌ Watermark embedded in /BG or /SMask |

The tool parses the PDF content stream per page and removes specific drawing commands.
If the watermark is part of the original scanned image (not a separate layer), it cannot be removed.

## How it works

```
Page content stream:
  q ... cm /ContentImage Do Q    ← scanned textbook (keep)
  BT ... ET                      ← footer watermark text (remove)
  /Artifact /Watermark ...       ← watermark form layer (remove)
```

Uses `pikepdf` for low-level PDF manipulation. No OCR, no image recognition.
~2 minutes for a 316-page textbook (188 MB input).

## Usage

### One-shot (drag onto run.bat)

Drag a PDF file onto `run.bat` and release.  
Output: `{original_name}_clean.pdf` in the same folder.

```bash
python cleaner.py "path/to/file.pdf"
```

### Interactive mode (queue multiple files)

```bash
pip install pikepdf
python cleaner.py
```

```
  PDF Watermark Cleaner
  Step 1: Drag a PDF onto window -> Enter  (quote wraps path)
  Step 2: Repeat step 1 for more files (optional).
  Step 3: Press Enter (empty) to start batch processing.
  Tip: paste path with quotes if Chinese chars fail.
  Ctrl+C to abort  |  "exit" to quit.
```

Output progresses as:

```
  [░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░] 0%   0/316  cleaned 0
  [████████████████████░░░░░░░░░░░░░░░░░░░░] 50%  158/316 cleaned 158
  [████████████████████████████████████████] 100% 316/316 cleaned 316
  Saving output... (this may take a moment for large files)
  Done! 316 pages -> xxx_clean.pdf (188 MB)
```

The progress bar tracks page cleaning. "Saving output..." appears during PDF write,
which can take tens of seconds for large files.

## Requirements

- Python 3.8+
- `pip install pikepdf`

## Files

| File | Purpose |
|------|---------|
| `cleaner.py` | Core script |
| `run.bat` | Windows launcher (passes args to cleaner.py) |
| `requirements.txt` | pikepdf dependency |

## License

MIT
