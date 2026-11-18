import re, sys, json
from collections import OrderedDict
STATES = "BOOT INTRO TITLE MAIN_MENU TRACK_SELECT DIFFICULTY ASSISTS RACE_LOADING RACE_INTRO RACE RACE_FINISH RESULTS REWIND_OFFER REWIND_PLAY REWIND_SAVE REWIND_LIBRARY PAUSE HELP RECONNECT SETTINGS CREDITS CAREER CHAMPIONSHIP_SETUP CHAMPIONSHIP_STANDINGS CHAMPIONSHIP_CEREMONY COOP_LOBBY COOP_SELECT".split()
text = open(sys.argv[1]).read()
CH_SUB = {"setup","confirm","driver","world"}
def names(s, ch=False):
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"\[[^\]]*\]", " ", s)
    found = []
    ALIAS={"CEREMONY":"CHAMPIONSHIP_CEREMONY","STANDINGS":"CHAMPIONSHIP_STANDINGS"}
    for tok in re.findall(r"[A-Za-z_]+", s):
        tok = ALIAS.get(tok, tok)
        if tok in STATES and tok not in found: found.append(tok)
        elif ch and tok in CH_SUB and "CHAMPIONSHIP_SETUP" not in found: found.append("CHAMPIONSHIP_SETUP")
    return found
edges = []
for line in text.splitlines():
    m = re.match(r"^\* (E\d+) (.+?) -> (.+?) : (.*)$", line)
    if not m: continue
    eid, src, dst, rest = m.groups()
    n = int(eid[1:])
    ch = 88 <= n <= 98 or n in (89,90,91,92,93,94,95,102,103)
    if eid == "E04": srcs, dsts = ["BOOT"], ["RACE_LOADING"]
    elif eid == "E116": continue
    else: srcs, dsts = names(src, ch), names(dst, ch)
    if eid in ("E17","E115"): dsts = []      # process exit / engine reboot
    trig = rest.split(" : ")[0]
    for a in srcs:
        for b in dsts:
            edges.append((eid, a, b, trig))
# extra: E04 second leg and pseudo targets
edges.append(("E04","RACE_LOADING","RACE","dev boot_mode=race"))
adj = OrderedDict((s, OrderedDict()) for s in STATES)
for eid, a, b, trig in edges:
    adj[a].setdefault(b, []).append(eid)
idx = {s:i+1 for i,s in enumerate(STATES)}
out = []
out.append("| # | Von \\ Nach | " + " | ".join(str(i+1) for i in range(len(STATES))) + " | Σ |")
out.append("|--:|---|" + "|".join([":-:"]*len(STATES)) + "|--:|")
for s in STATES:
    row = ["●" if t in adj[s] else "" for t in STATES]
    out.append("| %d | `%s` | %s | %d |" % (idx[s], s, " | ".join(row), len(adj[s])))
cols = [sum(1 for s in STATES if t in adj[s]) for t in STATES]
out.append("| | **Σ eingehend** | " + " | ".join(str(c) for c in cols) + " | %d |" % sum(cols))
open(sys.argv[2], "w").write("\n".join(out) + "\n")
lst = []
for s in STATES:
    if adj[s]:
        lst.append("| `%s` | %s |" % (s, ", ".join("`%s` (%s)" % (b, "+".join(e for e in es)) for b, es in adj[s].items())))
    else:
        lst.append("| `%s` | – (kein ausgehender Zustandswechsel; siehe Hinweis) |" % s)
open(sys.argv[3], "w").write("\n".join(lst) + "\n")
print("edges parsed:", len(edges), "distinct pairs:", sum(len(v) for v in adj.values()))
nin = {t: cols[i] for i,t in enumerate(STATES)}
print("no incoming:", [t for t in STATES if nin[t]==0])
print("no outgoing:", [s for s in STATES if not adj[s]])
