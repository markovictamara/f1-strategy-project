# ucenje preko mastera: svaki radnik jedna trka
# upotreba: python3 uci_master.py bahrain_2024 spain_2024 hungary_2024 japan_2024
import json, sys, time
from urllib.request import Request, urlopen

with open("data/replay/trke.json", "w") as f:
    json.dump(sys.argv[1:], f)
URL = "http://localhost:8000/jobs"
posao = {"task_type": "uci", "strategies_path": "/data/replay/trke.json", "track_path": "/data/tracks/bahrain.json"}
pocetak = time.time()
job_id = json.load(urlopen(Request(URL, data=json.dumps(posao).encode(), headers={"Content-Type": "application/json"})))["job_id"]
for _ in range(300):
    st = json.load(urlopen(f"{URL}/{job_id}"))
    if st["status"] == "done":
        for k, v in json.loads(st["naucene"]).items():
            print(f"  {k:28} {v:+.3f} s")
        print(f"trajalo {time.time() - pocetak:.0f}s")
        break
    time.sleep(1)
else:
    print("jos nije gotovo, pogledaj logove radnika")
