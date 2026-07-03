# -*- coding: utf-8 -*-
"""
PDF textbook watermark cleaner.
Drag files or paste paths, press Enter to start, Esc to abort.
"""

import sys, os, time, signal
import pikepdf

# ===== Config =====
PROGRESS_WIDTH = 40
pending_files = []
abort_flag = False


def signal_handler(sig, frame):
    global abort_flag
    abort_flag = True
    print('\n\n[ABORT] Finishing current file...')


signal.signal(signal.SIGINT, signal_handler)


def progress_bar(current, total, cleaned, force_newline=False):
    if total == 0:
        return
    ratio = current / total
    filled = int(ratio * PROGRESS_WIDTH)
    bar = '█' * filled + '░' * (PROGRESS_WIDTH - filled)
    pct = int(ratio * 100)
    end = '\n' if force_newline else '\r'
    print(f'  [{bar}] {pct}%  {current}/{total}  cleaned {cleaned}', end=end, flush=True)


def is_corner_stamp(obj):
    try:
        w = int(obj.get('/Width', 0))
        h = int(obj.get('/Height', 0))
        return 50 < w < 400 and 50 < h < 400
    except Exception:
        return False


def clean_pdf(inpath, outpath):
    global abort_flag
    pdf = pikepdf.open(inpath)
    total = len(pdf.pages)
    cleaned = 0
    watermark_images = set()

    for page in pdf.pages:
        res = page.get('/Resources')
        if not res:
            continue
        xobj = res.get('/XObject')
        if not xobj:
            continue
        for name in xobj:
            obj = xobj[name]
            if str(obj.get('/Subtype', '')) == '/Image' and is_corner_stamp(obj):
                watermark_images.add(str(name))

    wm_names = list(watermark_images)
    print(f'  Processing {total} pages...')
    progress_bar(0, total, 0, force_newline=True)
    last_log = -1

    for i, page in enumerate(pdf.pages):
        if abort_flag:
            print(f'\n  Aborting at page {i+1}...')
            pdf.close()
            if os.path.exists(outpath):
                try:
                    os.remove(outpath)
                except:
                    pass
            return -1, i  # signal abort

        annots = page.get('/Annots')
        if annots:
            to_keep = []
            for a in annots:
                rect = a.get('/Rect', None)
                keep = True
                if rect:
                    x0, y0, x1, y1 = [float(v) for v in rect]
                    if x0 > 300 and y1 < 100:
                        keep = False
                if keep:
                    to_keep.append(a)
            if len(to_keep) < len(annots):
                page.Annots = pdf.make_indirect(pikepdf.Array(to_keep))

        contents_obj = page.get('/Contents')
        if not contents_obj:
            progress_bar(i + 1, total, cleaned)
            continue

        try:
            raw = bytes(contents_obj)
        except Exception:
            progress_bar(i + 1, total, cleaned)
            continue

        content = raw.decode('utf-8', errors='ignore')
        original = content
        new_lines = []
        in_text = False
        skip_art = False
        art_q = 0

        for line in content.split('\n'):
            s = line.strip()
            if s == 'BT':
                in_text = True
                continue
            if s == 'ET':
                in_text = False
                continue
            if '/Artifact' in s and '/Watermark' in s:
                skip_art = True
                art_q = 1
                continue
            if skip_art:
                if s == 'q':
                    art_q += 1
                elif s == 'Q':
                    art_q -= 1
                    if art_q <= 0:
                        skip_art = False
                continue
            if any(w in s for w in wm_names) and 'Do' in s:
                continue
            if not in_text:
                new_lines.append(line)

        new_content = '\n'.join(new_lines)
        if new_content != original:
            page.Contents = pdf.make_stream(new_content.encode('utf-8'))
            cleaned += 1

        progress_bar(i + 1, total, cleaned)
        pct = (i + 1) * 100 // total
        if pct >= 10 and pct % 10 == 0 and pct != last_log:
            progress_bar(i + 1, total, cleaned, force_newline=True)
            last_log = pct

    print('  Saving output... (this may take a moment for large files)', flush=True)
    # Save: write to tmp then replace (avoids pikepdf rename issues)
    import tempfile, shutil, stat
    tmp = outpath + '.tmp_save'
    pdf.save(tmp, compress_streams=True)
    pdf.close()
    if os.path.exists(outpath):
        # Try to remove the old file (may be open in viewer)
        try:
            os.chmod(outpath, stat.S_IWRITE)
            os.remove(outpath)
        except PermissionError:
            # If locked, overwrite via temp
            tmp2 = outpath + '.new'
            shutil.copy2(tmp, tmp2)
            os.remove(tmp)
            os.replace(tmp2, outpath)
            return 0, cleaned
    shutil.move(tmp, outpath)
    return 0, cleaned


def process_file(fp):
    global abort_flag
    abort_flag = False

    if not os.path.exists(fp) or not fp.lower().endswith('.pdf'):
        print(f'\n  [SKIP] Not a PDF: {os.path.basename(fp)}')
        return

    base, ext = os.path.splitext(fp)
    out = base + '_clean' + ext

    print(f'\n>>> {os.path.basename(fp)}')
    print(f'    Size: {os.path.getsize(fp)/1024/1024:.0f} MB')

    try:
        result, cleaned = clean_pdf(fp, out)
        if result == -1:
            print(f'    [ABORTED] Partial output deleted.')
            return
        mb = os.path.getsize(out) / 1024 / 1024
        print(f'    Done: {cleaned} pages  ->  {os.path.basename(out)} ({mb:.0f} MB)')
    except Exception as e:
        print(f'    [ERROR] {e}')


# ===== Main =====
if __name__ == '__main__':
    # Collect files from command line
    if len(sys.argv) > 1:
        # CLI mode: process directly, no interaction
        files = sys.argv[1:]
        total = len(files)
        success = 0
        for idx, f in enumerate(files):
            print(f'--- [{idx+1}/{total}] ---')
            process_file(f)
            if abort_flag:
                break
            success += 1
        print(f'\nDone. {success}/{total} files processed.')
        sys.exit(0)

    pending_files = []
    print('=' * 55)
    print('  PDF Watermark Cleaner')
    print('  Step 1: Drag a PDF onto window -> Enter  (quote wraps path)')
    print('  Step 2: Repeat step 1 for more files (optional).')
    print('  Step 3: Press Enter (empty) to start batch processing.')
    print('  Tip: paste path with quotes if Chinese chars fail.')
    print('  Ctrl+C to abort  |  "exit" to quit.')
    print('=' * 55)

    while True:
        if pending_files:
            print(f'\n{pending_files} file(s) queued.')
            for i, f in enumerate(pending_files):
                print(f'  [{i+1}] {os.path.basename(f)}')
        else:
            print('\nWaiting for files...')

        inp = input('\n> ').strip()

        if inp == 'exit' or inp == 'quit':
            print('Bye.')
            break

        if not inp:
            if not pending_files:
                continue  # empty Enter + no files = keep waiting
            # empty Enter + has files = start processing
            pass

        if inp:
            added = 0
            # Try raw path first (simple drag / paste)
            raw = inp.strip('"\'')
            if os.path.exists(raw) and raw.lower().endswith('.pdf'):
                pending_files.append(raw)
                added += 1
            else:
                # Multi-file drag: shlex handles quoted paths with spaces
                import shlex
                try:
                    for c in shlex.split(inp):
                        c2 = c.strip('"\'')
                        if os.path.exists(c2) and c2.lower().endswith('.pdf'):
                            pending_files.append(c2)
                            added += 1
                except:
                    pass
            if added == 0:
                print(f'  Not found or not PDF: {inp[:80]}')
            continue

        if not pending_files:
            continue

        # User pressed Enter - start processing
        total = len(pending_files)
        success = 0
        for idx, f in enumerate(pending_files):
            print(f'\n--- [{idx+1}/{total}] ---')
            process_file(f)
            if abort_flag:
                print(f'\nAborted by user. {success}/{idx+1} files completed.')
                break
            success += 1

        pending_files = []
        print('\n' + '=' * 50)
        print('All done! Drag more files or close the window.')
        print('=' * 50)
