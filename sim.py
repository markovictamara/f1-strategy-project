# upotreba: python3 sim.py staza [temperatura] [sansa_kise]
# npr:      python3 sim.py monaco 28 0.2
#           python3 sim.py monaco 28 0.2 sve   (sve strategije iz generate.py)
import sys, json, time
from urllib.request import Request, urlopen

URL = "http://localhost:8000/jobs"

if len(sys.argv) < 2:
    sys.exit("fali staza, npr: python3 sim.py monaco 28 0.2")

sve = "sve" in sys.argv
brojevi = [a for a in sys.argv[2:] if a not in ("sve", "uzivo")]
posao = {
    "strategies_path": "/data/strategies_all.json" if sve else "/data/strategies_example.json",
    "chunk_size": 200 if sve else 1,  # koliko strategija radnik uzima odjednom
    "track_path": f"/data/tracks/{sys.argv[1]}.json",
    "temperature_c": float(brojevi[0]) if brojevi else 25,
    "rain_probability": float(brojevi[1]) if len(brojevi) > 1 else 0,
}
if "uzivo" in sys.argv:
    from vreme import vreme
    posao["temperature_c"], posao["rain_probability"] = vreme(sys.argv[1])
    print("vreme na stazi:", posao["temperature_c"], posao["rain_probability"])
zahtev = Request(URL, data=json.dumps(posao).encode(), headers={"Content-Type": "application/json"})
job_id = json.load(urlopen(zahtev))["job_id"]
print("poslato, cekam radnike...")

pocetak = time.time()
for _ in range(900):  # najvise oko 15 minuta, da ne visi zauvek
    try:
        stanje = json.load(urlopen(f"{URL}/{job_id}"))
    except OSError:
        time.sleep(1)  # master ili redis se jos dizu, probaj opet
        continue
    if stanje["status"] == "done":
        print(f"najbolja: {stanje['best_strategy_id']} (gubitak {stanje['best_avg_time_loss_s']}s), trajalo {time.time() - pocetak:.0f}s")
        break
    time.sleep(1)
else:
    print("jos nije gotovo, pogledaj dashboard i logove radnika")
