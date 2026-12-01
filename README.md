# When `git bisect` blames the missing dependency

An archive tool is supposed to keep the last three backups. Revision 7 starts keeping two. A different revision cannot start without a historical Python module. Watch how changing the test command changes the commit Git names.

Run `python3 lab.py` with Python 3.10+ and Git on the path. On Windows, use `python lab.py`. The experiment creates two nine-commit histories in a temporary directory. It uses the local Git binary, requires no network, and leaves your current repository alone.

| Experiment | Git's result |
| --- | --- |
| Treat any error as a failed retention check. Revision 5 cannot import its helper. | Revision 5 |
| Exit 125 for that specific missing helper. | Revision 7 |
| Put the missing helper at revision 6, directly before the faulty change. | Either revision 6 or revision 7 |
| Supply the missing helper outside the checkout and repeat. | Revision 7 |

`probe.py` checks the actual output of the checked-out program. Exit 0 means the expected three filenames appeared. Exit 1 means the program ran but returned the wrong filenames. Exit 125 marks the known missing dependency. Any other startup failure stops the run with exit 128 so the operator can inspect it.

The helper in this fixture is only an import marker. For a real history, supply the compatible release of the missing tool or library before trusting the final boundary. Git explains the exit-code protocol and the ambiguity caused by a skipped neighbor in its [bisect manual](https://git-scm.com/docs/git-bisect).
