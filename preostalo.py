# sta dalje od trenutnog kruga (za sad samo suvo, najvise jedan stop)
# upotreba: python3 preostalo.py silverstone_2024 44 15
import json, sys, types
sys.modules.setdefault("requests", types.ModuleType("requests"))  # worker.py ga uvozi, ovde mi ne treba
sys.path.insert(0, "worker")
import worker as w
from replay import stanja

def gubitak(plan, s, staza, temp, sc):
    toplina = temp / 30.0
    habanje = staza["track_abrasiveness"] / 3.0
    wear = 0.5 + 0.5 * toplina * habanje
    guma, starost, ukupno = s["guma"], s["starost"], 0.0
    stop = plan
    for krug in range(s["krug"], s["ukupno"] + 1):
        ukupno += w.PACE_DELTA[guma] + w.DEGRADATION_PER_LAP[guma] * toplina * habanje * starost
        preko = starost - w.CLIFF_LAP[guma] / wear
        if preko > 0:
            ukupno += w.CLIFF_PENALTY * preko
        starost += 1
        if stop and (krug == stop[0] or (krug in sc and krug >= stop[0] - w.SC_WINDOW)):
            ukupno += staza["pit_loss_seconds"] * (w.SC_PIT_FACTOR if krug in sc else 1)
            guma, starost, stop = stop[1], 0, None
    return ukupno

ime, vozac, krug = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
sva = list(stanja(ime, vozac))
s = next(x for x in sva if x["krug"] == krug)
koriscene = {x["guma"] for x in sva if x["krug"] <= krug}
staza = json.load(open("data/tracks/great_britain.json"))
merenja = json.load(open(f"data/replay/{ime}.json"))["weather"]
temp = sum(m["air_temperature"] for m in merenja) / len(merenja)
scenariji = w.make_scenarios(s["ukupno"], 0)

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
