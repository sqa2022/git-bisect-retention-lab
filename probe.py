"""Check one revision of the small archive-retention CLI."""

from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys


def main() -> int:
    args = argparse.ArgumentParser()
    args.add_argument('--naive', action='store_true')
    options = args.parse_args()
    result = subprocess.run([sys.executable, str(Path('retention.py'))],
                            capture_output=True, text=True, check=False)
    if result.returncode:
        if options.naive:
            return 1
        if result.stderr.strip().splitlines()[-1:] == [
            "ModuleNotFoundError: No module named 'archive_compat'"
        ]:
            return 125
        print(result.stderr, file=sys.stderr)
        return 128
    return int(result.stdout.splitlines() != ['thu', 'fri', 'sat'])


if __name__ == '__main__':
    raise SystemExit(main())
