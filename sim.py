# upotreba: python3 sim.py staza [temperatura] [sansa_kise]
# npr:      python3 sim.py monaco 28 0.2
import sys, json, time
from urllib.request import Request, urlopen

URL = "http://localhost:8000/jobs"

if len(sys.argv) < 2:
    sys.exit("fali staza, npr: python3 sim.py monaco 28 0.2")

posao = {
    "strategies_path": "/data/strategies_example.json",
    "track_path": f"/data/tracks/{sys.argv[1]}.json",
    "temperature_c": float(sys.argv[2]) if len(sys.argv) > 2 else 25,
    "rain_probability": float(sys.argv[3]) if len(sys.argv) > 3 else 0,
}
zahtev = Request(URL, data=json.dumps(posao).encode(), headers={"Content-Type": "application/json"})
job_id = json.load(urlopen(zahtev))["job_id"]
print("poslato, cekam radnike...")

for _ in range(60):  # najvise minut, da ne visi zauvek
    stanje = json.load(urlopen(f"{URL}/{job_id}"))
    if stanje["status"] == "done":
        print(f"najbolja: {stanje['best_strategy_id']} (gubitak {stanje['best_avg_time_loss_s']}s)")
        break
    time.sleep(1)
else:
    print("jos nije gotovo, pogledaj dashboard i logove radnika")
