"""Build two disposable Git histories and check four bisect verdicts."""

from __future__ import annotations

import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


PROBE = Path(__file__).resolve().with_name('probe.py')
GIT_ENV = dict(os.environ, LC_ALL='C', LANG='C', GIT_CONFIG_NOSYSTEM='1',
               GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT='0',
               PYTHONDONTWRITEBYTECODE='1')


def git(repo: Path, *args: str, check: bool = True, env=None):
    result = subprocess.run(['git', *args], cwd=repo, env=env or GIT_ENV,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, errors='replace', check=False)
    if check and result.returncode:
        raise RuntimeError(f'git {args[0]} exited {result.returncode}\n{result.stdout}')
    return result


def history(repo: Path, missing_at: int) -> dict[str, int]:
    repo.mkdir()
    git(repo, 'init', '-q')
    revisions = {}
    for number in range(1, 10):
        dependency = 'import archive_compat\n' if number == missing_at else ''
        window = 'keep' if number < 7 else 'keep - 1'
        (repo / 'retention.py').write_text(
            dependency + 'archives = ["mon", "tue", "wed", "thu", "fri", "sat"]\n'
            + f'keep = 3\nprint(*archives[-({window}):], sep="\\n")\n',
            encoding='utf-8')
        (repo / 'VERSION').write_text(f'{number}\n', encoding='utf-8')
        git(repo, 'add', 'VERSION', 'retention.py')
        date = f'2001-01-{number:02d}T12:00:00+00:00'
        git(repo, '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
            'commit', '-qm', f'revision {number}',
            env=dict(GIT_ENV, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date))
        revisions[git(repo, 'rev-parse', 'HEAD').stdout.strip()] = number
    return revisions


def verdict(repo: Path, revisions: dict[str, int], *, naive: bool = False,
            helper: Path | None = None) -> tuple[str, list[int]]:
    by_number = {number: sha for sha, number in revisions.items()}
    git(repo, 'bisect', 'start', by_number[9], by_number[1])
    env = dict(GIT_ENV, PYTHONPATH=str(helper) if helper else '')
    try:
        command = [sys.executable, str(PROBE)] + (['--naive'] if naive else [])
        run = git(repo, 'bisect', 'run', *command, env=env, check=False)
        found = re.search(r"^([0-9a-f]{40,64}) is the first '?bad'? commit", run.stdout, re.M)
        if run.returncode == 0 and found:
            return 'first bad', [revisions[found.group(1)]]
        if run.returncode == 2 and re.search(r"first '?bad'? commit could be any of", run.stdout):
            candidates = re.findall(r'^([0-9a-f]{40,64})\s*$', run.stdout, re.M)
            return 'ambiguous', sorted({revisions[sha] for sha in candidates})
        raise RuntimeError(f'Unexpected bisect result ({run.returncode})\n{run.stdout}')
    finally:
        git(repo, 'bisect', 'reset')


def check(label: str, actual: tuple[str, list[int]], expected: tuple[str, list[int]]) -> None:
    if actual != expected:
        raise AssertionError(f'{label}: expected {expected}, got {actual}')
    print(f'{label}: {actual[0]} {", ".join(f"r{i}" for i in actual[1])}')


def main() -> None:
    with tempfile.TemporaryDirectory(prefix='bisect-retention-') as tmp:
        root = Path(tmp)
        early = root / 'early-missing'
        versions = history(early, missing_at=5)
        check('All errors mean bad', verdict(early, versions, naive=True), ('first bad', [5]))
        check('Missing dependency means skip', verdict(early, versions), ('first bad', [7]))

        adjacent = root / 'adjacent-missing'
        versions = history(adjacent, missing_at=6)
        check('Skip the adjacent revision', verdict(adjacent, versions), ('ambiguous', [6, 7]))
        helper = root / 'compatibility-package'
        helper.mkdir()
        (helper / 'archive_compat.py').write_text('# Fixture import marker.\n', encoding='utf-8')
        check('Make the adjacent revision testable', verdict(adjacent, versions, helper=helper),
              ('first bad', [7]))


if __name__ == '__main__':
    main()
