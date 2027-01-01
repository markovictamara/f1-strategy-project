# sta dalje od trenutnog kruga (za sad samo suvo, najvise jedan stop)
# upotreba: python3 preostalo.py silverstone_2024 44 15
import json, os, random, sys, types
sys.modules.setdefault("requests", types.ModuleType("requests"))  # worker.py ga uvozi, ovde mi ne treba
sys.path.insert(0, "worker")
import worker as w
from replay import stanja
from stanje_model import gubitak, gubitak_kisa

ime, vozac, krug = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
sva = list(stanja(ime, vozac))
s = next(x for x in sva if x["krug"] == krug)
koriscene = {x["guma"] for x in sva if x["krug"] <= krug}
staza = json.load(open("data/tracks/great_britain.json"))
merenja = json.load(open(f"data/replay/{ime}.json"))["weather"]
temp = sum(m["air_temperature"] for m in merenja) / len(merenja)
scenariji = w.make_scenarios(s["ukupno"], 0)

if s["kisa"] and s["guma"] in ("SOFT", "MEDIUM", "HARD"):
    mokro = 0
    for x in reversed([x for x in sva if x["krug"] <= krug]):
        if not x["kisa"]:
            break
        mokro += 1
    planovi = [None] + list(range(krug, min(krug + 13, s["ukupno"])))
    rez = []
    for p in planovi:
        g = [gubitak_kisa(p, s, staza, temp, sc, krug + random.Random(20000 + i).randint(3, 25), mokro, len(koriscene) > 1)
             for i, (sc, _) in enumerate(scenariji)]
        rez.append((sum(g) / len(g), str(p), p))
    print(f"krug {krug}, {s['guma'].lower()} stara {s['starost']}, KISA vec {mokro} kr.")
    for g, _, p in sorted(rez)[:3]:
        print(f"  {'ostani na suvim' if p is None else f'boks na krugu {p}, uzmi intermediate'}: {g:.2f} s")
    sys.exit()

# pravilo: na suvom moraju bar dve razlicite smese
planovi = [None] if len(koriscene) > 1 else []
for g in ["soft", "medium", "hard"]:
    if len(koriscene | {g.upper()}) > 1:
        planovi += [(p, g) for p in range(krug, s["ukupno"] - 1)]
s["guma"] = s["guma"].lower()

rez = sorted((sum(gubitak(p, s, staza, temp, sc) for sc, _ in scenariji) / len(scenariji), str(p), p) for p in planovi)
print(f"krug {krug}, {s['guma']} stara {s['starost']}, {temp:.1f} C")
for g, _, p in rez[:5]:
    print(f"  {'ostani do kraja' if p is None else f'boks na krugu {p[0]}, uzmi {p[1]}'}: {g:.2f} s")
