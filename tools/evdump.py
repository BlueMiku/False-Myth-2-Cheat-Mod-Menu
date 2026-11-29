"""Readable dump of common events from a WolfTL dump: command names, variable names, condensed.
usage: python -I -X utf8 tools/evdump.py <dump dir> <event id> [--from N --to M] [--all]
Variables are shown as V<id>[name]; 160xxxx = self variable; strings are shortened. Without --all, only the commands that matter for logic are printed."""
import json, glob, os, re, sys

FM2 = r"F:\Personal Projjects\FM2"
dump = sys.argv[1]; eid = int(sys.argv[2])
args = sys.argv[3:]
lo = int(args[args.index("--from") + 1]) if "--from" in args else 0
hi = int(args[args.index("--to") + 1]) if "--to" in args else 10**9
show_all = "--all" in args

codes = {}
for m in re.finditer(r"^\s*(\w+)\s*=\s*(\d+),", open(FM2 + r"\work\wolftl-src\WolfTL\WolfRPG\Command.hpp", encoding="utf-8").read(), re.M):
    codes[int(m.group(2))] = m.group(1)

names = {}
for m in re.finditer(r"^\| (\d+) \| \d+ \| (.*?) \| \d+ \|", open(FM2 + r"\docs\variables.md", encoding="utf-8").read(), re.M):
    names[int(m.group(1))] = m.group(2)

# database names (UDB = user DB, CDB = runtime DB) for readable 250 commands
_db = os.path.join(dump, "db")
try:
    UDB = json.load(open(os.path.join(_db, "DataBase.json"), encoding="utf-8"))["types"]
    CDB = json.load(open(os.path.join(_db, "CDataBase.json"), encoding="utf-8"))["types"]
except Exception:
    UDB = CDB = []
def dbname(kind, t, f):
    tbl = {0: CDB, 2: UDB}.get(kind)
    try:
        T = tbl[t]; fn = T["data"][0]["data"][f]["name"] if T["data"] and T["data"][0].get("data") and isinstance(f, int) and f < len(T["data"][0]["data"]) else str(f)
        return "%s%d(%s).%s" % ("CDB" if kind == 0 else "UDB", t, T["name"][:10], fn)
    except Exception:
        return "?%d.%s" % (t, f)

def var(x):
    if not isinstance(x, int): return str(x)
    if 1600000 <= x < 1600100: return "c%d" % (x - 1600000)
    if 2000000 <= x < 3000000: return "V%d[%s]" % (x, names.get(x, "?")[:18])
    if 3000000 <= x < 3000100: return "S%d" % (x - 3000000)
    if 1000000000 <= x < 1300000000: return "DB*%d" % x
    return str(x)

skip = {99, 0, 401, 402, 498, 499, 420, 140, 150, 151, 152, 153, 180, 179, 213, 235, 230, 231}   # waits, branch markers, picture/effect noise
f = glob.glob(os.path.join(dump, "common", "%d_*.json" % eid))[0]
d = json.load(open(f, encoding="utf-8"))
print("event %d  %s  (%d commands)" % (eid, os.path.basename(f)[:60], len(d["commands"])))
for i, c in enumerate(d["commands"]):
    if i < lo or i > hi: continue
    code = c["code"]
    if not show_all and code in skip: continue
    a = c.get("intArgs") or []
    ss = [s for s in (c.get("stringArgs") or []) if s]
    ind = "  " * (c.get("indent") or 0)
    nm = codes.get(code, str(code))
    if code == 121: txt = "set %s <- %s  op=%s" % (var(a[0]), var(a[1]), hex(a[3]) if len(a) > 3 else "")
    elif code == 111: txt = "IF " + " ".join(var(x) for x in a)
    elif code == 112: txt = "IFSTR %s %s" % (a, ss[:2])
    elif code == 122: txt = "str %s = %s" % (var(a[0]), (ss[0] if ss else "")[:60])
    elif code == 250:
        pk = a[3]; kind = (pk >> 8) & 0xF; rd = (pk >> 12) & 0xF; opn = ["=", "+=", "-=", "*=", "/=", "%=", "max=", "min="]
        tconst = bool(pk >> 16 & 1)
        tname = dbname(kind, a[0], a[2]) if tconst and (pk >> 16) & 4 else "type%s.field%s" % (var(a[0]), a[2])
        if rd == 1: txt = "READ %s[item %s] -> %s" % (tname, var(a[1]), var(a[4]))
        else: txt = "WRITE %s[item %s] %s %s" % (tname, var(a[1]), opn[(pk >> 4) & 7] if ((pk >> 4) & 7) < 8 else "op%d" % ((pk >> 4) & 7), var(a[4]))
    elif code in (101, 102, 103): txt = "%s %s" % (nm, [s[:70] for s in ss][:3])
    elif code == 210: txt = "CALL %s %s" % (a[0] - 500000 if a and a[0] >= 500000 else a[0], [var(x) for x in a[1:6]])
    else: txt = "%s %s %s" % (nm, [var(x) for x in a][:10], [s[:40] for s in ss][:2])
    print("%4d %s%s" % (i, ind, txt))
