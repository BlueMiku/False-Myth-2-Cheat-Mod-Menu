"""Indented, annotated listing of a common event read from a CommonEvent.dat (so block structure is visible).
usage: python -I -X utf8 tools/evtree.py <CommonEvent.dat> <event id> [--from N --to M] [--all]
Variables get names from docs/variables.md, database cells get table/field names from the patched dump (work/full_unpack/dump/dump/db)."""
import json, os, re, subprocess, sys

FM2 = r"F:\Personal Projjects\FM2"
DBDIR = FM2 + r"\work\full_unpack\dump\dump\db"
dat, eid = sys.argv[1], int(sys.argv[2])
args = sys.argv[3:]
lo = int(args[args.index("--from") + 1]) if "--from" in args else 0
hi = int(args[args.index("--to") + 1]) if "--to" in args else 10**9
show_all = "--all" in args

codes = {int(m.group(2)): m.group(1) for m in re.finditer(r"^\s*(\w+)\s*=\s*(\d+),", open(FM2 + r"\work\wolftl-src\WolfTL\WolfRPG\Command.hpp", encoding="utf-8").read(), re.M)}
names = {int(m.group(1)): m.group(2) for m in re.finditer(r"^\| (\d+) \| \d+ \| (.*?) \| \d+ \|", open(FM2 + r"\docs\variables.md", encoding="utf-8").read(), re.M)}
UDB = json.load(open(DBDIR + r"\DataBase.json", encoding="utf-8"))["types"]
CDB = json.load(open(DBDIR + r"\CDataBase.json", encoding="utf-8"))["types"]
SDB = json.load(open(DBDIR + r"\SysDatabase.json", encoding="utf-8"))["types"]

def sgn(x): return x - (1 << 32) if x >= 1 << 31 else x

def var(x):
    if 1600000 <= x < 1600100: return "c%d" % (x - 1600000)
    if 1000000 <= x < 1000100: return "self%d" % (x - 1000000)
    if 2000000 <= x < 3000000: return "V%d{%s}" % (x, names.get(x, "?")[:16])
    if 3000000 <= x < 3000100: return "S%d" % (x - 3000000)
    if 9000000 <= x < 9100000: return "sys%d" % x
    if x >= 1000000000 and x < 1300000000: return "DB*%d" % x
    return str(sgn(x))

def tfield(tbl, t, f):
    try:
        T = tbl[t]
        return "%s.%s" % (T["name"][:12] or ("t%d" % t), T["data"][0]["data"][f]["name"] if isinstance(f, int) else f)
    except Exception:
        return "t%s.f%s" % (t, f)

def fmt(code, a, nstr):
    nm = codes.get(code, str(code))
    if code == 0: return "."
    if code == 121:
        op = a[3]; rt = op & 0xF; o = (op >> 8) & 0xF; extra = op >> 12
        opn = {0: "=", 1: "+=", 2: "-=", 3: "*=", 4: "/=", 5: "%=", 6: "max=", 7: "min=", 8: "rand/ceil"}.get(o, "op%d" % o)
        return "%s %s %s%s  [%s]" % (var(a[0]), opn, var(a[1]), (" .. " + var(a[2])) if rt == 0 and (extra & 0x6) and False else "", hex(op))
    if code == 111: return "IF/%d " % (a[0] & 0xF) + " ".join(var(x) for x in a[1:])
    if code in (401, 402, 420, 498, 499): return {401: "then", 402: "case", 420: "else", 498: "endif?", 499: "end-if"}.get(code, nm)
    if code == 250:
        pk = a[3]; kind = (pk >> 8) & 0xF; rd = (pk >> 12) & 0xF; o = (pk >> 4) & 7
        opn = ["=", "+=", "-=", "*=", "/=", "%=", "max=", "min="][o]
        unk = pk >> 16
        tbl = {0: CDB, 1: SDB, 2: UDB}.get(kind, UDB)
        t = a[0]; f = a[2]
        tn = tfield(tbl, t, f) if (unk & 1) and (unk & 4) else "type%s.f%s" % (var(t), f)
        kn = {0: "CDB", 1: "SYS", 2: "UDB"}.get(kind, "k%d" % kind)
        if (pk >> 12) & 1: return "%s %s READ %s %s[%s]" % (var(a[4]), opn, kn, tn, var(a[1]))
        return "WRITE %s %s[%s] %s %s" % (kn, tn, var(a[1]), opn, var(a[4]))
    if code == 210: return "CALL %s(%s)" % (a[0] - 500000 if a and a[0] >= 500000 else a[0], ", ".join(var(x) for x in a[1:6]))
    return "%s %s" % (nm, [var(x) for x in a][:9])

out = subprocess.run([FM2 + r"\tools\fm2mod\fm2mod.exe", "show-event", dat, str(eid), "100000"], capture_output=True, text=True, encoding="utf-8").stdout.splitlines()
print(out[0])
skip = {99, 180, 150, 151, 140, 213, 212, 235, 230, 231, 179, 0, 401, 402, 420, 498, 499}
for l in out[1:]:
    m = re.match(r"(\d+) code=(\d+) indent=(\d+) args=\[(.*?)\] strs=(\d+)", l)
    if not m: continue
    i, code, ind = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if i < lo or i > hi: continue
    if not show_all and (code in skip or code in (123,) and False): continue
    a = [int(x) for x in m.group(4).split(",") if x]
    print("%5d %s%s" % (i, "  " * ind, fmt(code, a, int(m.group(5)))))
