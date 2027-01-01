# isto pitanje kao preostalo.py, ali racunaju radnici preko mastera
# upotreba: python3 preostalo_master.py silverstone_2024 44 22
import json, sys, time
from urllib.request import Request, urlopen
from replay import stanja

ime, vozac, krug = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
sva = list(stanja(ime, vozac))
s = next(x for x in sva if x["krug"] == krug)
do_sad = [x for x in sva if x["krug"] <= krug]
koriscene = {x["guma"] for x in do_sad}
merenja = json.load(open(f"data/replay/{ime}.json"))["weather"]
temp = sum(m["air_temperature"] for m in merenja) / len(merenja)

mokro = 0
for x in reversed(do_sad):
    if not x["kisa"]:
        break
    mokro += 1

if s["kisa"]:
    if s["guma"] not in ("SOFT", "MEDIUM", "HARD"):
        sys.exit("vec je na gumama za kisu")
    planovi = [None] + list(range(krug, min(krug + 13, s["ukupno"])))
    ime_plana = lambda p: "ostani na suvim" if p is None else f"inter na krugu {p}"
else:
    planovi = [None] if len(koriscene) > 1 else []
    for g in ["soft", "medium", "hard"]:
        if len(koriscene | {g.upper()}) > 1:
            planovi += [(p, g) for p in range(krug, s["ukupno"] - 1)]
    ime_plana = lambda p: "ostani do kraja" if p is None else f"boks {p[0]} {p[1]}"

stavke = [{"id": ime_plana(p), "stanje": s, "p": p, "mokro": mokro, "vec_dve": len(koriscene) > 1} for p in planovi]
with open("data/replay/posao.json", "w") as f:
    json.dump(stavke, f)

posao = {"task_type": "preostalo", "strategies_path": "/data/replay/posao.json",
         "track_path": "/data/tracks/great_britain.json", "temperature_c": temp,
         "chunk_size": max(1, len(stavke) // 12)}
URL = "http://localhost:8000/jobs"
pocetak = time.time()
job_id = json.load(urlopen(Request(URL, data=json.dumps(posao).encode(), headers={"Content-Type": "application/json"})))["job_id"]
for _ in range(300):
    st = json.load(urlopen(f"{URL}/{job_id}"))
    if st["status"] == "done":
        print(f"krug {krug}: {st['best_strategy_id']} ({st['best_avg_time_loss_s']} s), trajalo {time.time() - pocetak:.0f}s")
        break
    time.sleep(1)
else:
    print("jos nije gotovo, pogledaj logove radnika")
