#!/usr/bin/env python3
"""Scan receipts/, report OCR issues, auto-write repaired .txt sidecars.

Usage: python fix_receipts.py [receipts-folder]
The web app also does this on every scan; this script is for checking
from the terminal without starting the server.
"""
import os
import sys

import receipts
from ocr_repair import diagnose, maybe_repair


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), 'receipts')
    cache = os.path.join(folder, '.cache')
    for root, dirs, names in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        for name in sorted(names):
            path = os.path.join(root, name)
            if os.path.splitext(name)[1].lower() not in receipts.IMAGE_EXT:
                continue
            if os.path.exists(os.path.splitext(path)[0] + '.txt'):
                print(f'{name}: has .txt sidecar, skipped')
                continue
            texts, source, warn = receipts.read_variants(path, cache)
            if warn:
                print(f'{name}: {warn}')
                continue
            parsed = receipts.parse_variants(texts, path)
            issues = diagnose(parsed, texts)
            if not issues:
                print(f'{name}: OK ({len(parsed["items"])} items)')
                continue
            _p, _i, wrote = maybe_repair(path, texts, parsed, receipts.parse_variants)
            print(f"{name}: issues [{'; '.join(issues)}] -> "
                  + ('repaired .txt written' if wrote else 'repair did not improve, left as is'))


if __name__ == '__main__':
    main()
