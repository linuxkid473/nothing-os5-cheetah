"""The two merge conflicts, resolved the way the original build resolved them.

  resolve.py vibrator FILE   Nothing moved the method the port patched elsewhere: keep Nothing's side
  resolve.py seapp FILE      both sides appended lines at the end: keep both
"""
import re, sys
kind, path = sys.argv[1:]
keep = {"vibrator": r"\1", "seapp": r"\1\2"}[kind]
s = open(path).read()
s, n = re.subn(r"(?ms)^<<<<<<< [^\n]*\n(.*?)^\|\|\|\|\|\|\| [^\n]*\n.*?^=======\n(.*?)^>>>>>>> [^\n]*\n", keep, s)
assert n == 1, f"expected one conflict in {path}, found {n}"
open(path, "w").write(s)
