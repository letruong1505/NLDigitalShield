"""Diem vao cho PyInstaller."""
import os
import sys

# Tu 1.5 exe duoc build khong co cua so dong lenh (--noconsole): stdout/stderr la None,
# print() se loi. Chuyen sang devnull de cac lenh van chay binh thuong.
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

from shield.__main__ import main  # noqa: E402

if __name__ == "__main__":
    main()
