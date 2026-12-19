"""Auto-detect OCR problems in a receipt and build a corrected .txt sidecar.

Used by receipts.scan_receipts: after OCR + parse, if the result looks wrong
(items do not add up to the printed subtotal, no items, missing date/store,
many unmatched items), the best OCR reading is repaired line by line and
re-parsed. Only if the repaired text parses *better* is it written next to
the photo as <name>.txt, which then overrides OCR on every future scan.
A hand-written .txt is never overwritten (scan only calls this when the
source was OCR/cache, and write_sidecar refuses to replace a file that
does not carry our marker).
"""
import os
import re

MARKER = '# auto-repaired OCR text (delete this file to re-read the photo)'

MERGED_RE = re.compile(
    r'^(?P<w>\d+[.,]\d{2})\s*(?:lb|1b|ib|lbs?)\s*@\s*'
    r'(?P<name>[A-Za-z][A-Za-z /&\'-]*?)\s+'
    r'(?:1\s*(?:lb|1b|ib)|11b|1lb)\b'
    r'(?P<rest>.*?)\s*[A-Za-z]?$')


def _merged_parts(m):
    """From a merged line pull (weight, name, rate, code, total) or None.
    Rate/code order varies; rate is the decimal that weight x rate = total."""
    decs = re.findall(r'\d*[.,]\d{2}', m.group('rest'))
    codes = re.findall(r'\b\d{4,}\b', m.group('rest'))
    if len(decs) < 2:
        return None
    w = float(m.group('w').replace(',', '.'))
    total = decs[-1]
    num = lambda d: float(('0' if d.startswith(('.', ',')) else '') + d.replace(',', '.'))
    rate = next((d for d in decs[:-1] if abs(w * num(d) - num(total)) < 0.05), decs[0])
    return m.group('w'), m.group('name').strip(), rate, (codes[0] if codes else ''), total


def diagnose(parsed, texts):
    """Return list of issue strings; empty means the OCR result looks fine."""
    issues = []
    items = parsed.get('items') or []
    ref = parsed.get('subtotal') or parsed.get('total')
    got = sum(i.get('paid') or 0 for i in items)
    if not items:
        issues.append('no items parsed')
    elif ref and abs(got - ref) / ref > 0.012:
        issues.append(f'items sum {got:.2f} != printed {ref:.2f}')
    if not parsed.get('date'):
        issues.append('no date read')
    if not parsed.get('store') or parsed.get('store') == 'Unknown store':
        issues.append('no store read')
    if items:
        unmatched = [i for i in items if not i.get('matched')]
        if len(unmatched) > max(2, len(items) // 3):
            issues.append(f'{len(unmatched)}/{len(items)} items unmatched')
    best = texts[0] if texts else ''
    if best and sum(1 for ln in best.splitlines() if MERGED_RE.match(ln.strip())) >= 2:
        issues.append('weight and item name merged on same line')
    return issues


def score(parsed):
    """Lower is better: subtotal gap dominates, then missing items."""
    items = parsed.get('items') or []
    ref = parsed.get('subtotal') or parsed.get('total')
    got = sum(i.get('paid') or 0 for i in items)
    gap = abs(got - ref) / ref if ref else 1.0
    unmatched = sum(1 for i in items if not i.get('matched'))
    return gap * 100 - len(items) + unmatched * 0.5


def repair_text(text):
    """Fix the common OCR layout slips and return clean receipt text."""
    lines = [re.sub(r'\s+', ' ', ln).strip() for ln in text.splitlines()]
    lines = [ln for ln in lines if ln and not ln.startswith('#w=')]

    # Merged lines: "2.69lb@ GRANNY SMITH 11b 3.99 4017 10.73 F"
    # On these receipts the weight/rate/code/total belong to the item whose
    # name OCR merged into the *next* such line, so names rotate forward.
    merged_idx = [i for i, ln in enumerate(lines) if MERGED_RE.match(ln)]
    if len(merged_idx) >= 2:
        parts = [_merged_parts(MERGED_RE.match(lines[i])) for i in merged_idx]
        names = [p[1] for p in parts]
        rotated = names[1:] + names[:1]
        for i, p, name in zip(merged_idx, parts, rotated):
            if p:
                lines[i] = f"{p[0]} lb @ 1 lb / {p[2]}\n{name} {p[3]} {p[4]} F".replace('  ', ' ')

    out = []
    for ln in lines:
        for part in ln.split('\n'):
            part = re.sub(r'(?<=\d)(?:1b|ib)\b', 'lb', part)
            part = re.sub(r'\b11b\b', '1 lb', part)
            part = re.sub(r'(?<=[A-Za-z])(\d{4,})\b', r' \1', part)
            out.append(part)
    return '\n'.join(out) + '\n'


def maybe_repair(path, texts, parsed, parse_fn):
    """If OCR looks wrong, repair + re-parse; write sidecar only if better.

    Returns (parsed, issues, wrote_sidecar)."""
    issues = diagnose(parsed, texts)
    if not issues or not texts:
        return parsed, issues, False
    best = re.sub(r'^#w=\d+\n', '', texts[0])
    repaired = repair_text(best)
    if repaired.strip() == best.strip():
        return parsed, issues, False
    reparsed = parse_fn([repaired], path)
    if score(reparsed) >= score(parsed):
        return parsed, issues, False
    sidecar = os.path.splitext(path)[0] + '.txt'
    if os.path.exists(sidecar):
        with open(sidecar, encoding='utf-8', errors='replace') as f:
            if MARKER not in f.read(200):
                return reparsed, issues, False  # hand-written: use, never overwrite
    with open(sidecar, 'w', encoding='utf-8') as f:
        f.write(MARKER + '\n' + repaired)
    reparsed.setdefault('warnings', []).append(
        'OCR looked wrong (' + '; '.join(issues) + '); auto-repaired text saved as '
        + os.path.basename(sidecar))
    return reparsed, issues, True
