# skida prave podatke jedne trke sa OpenF1 (besplatno od 2023)
# upotreba: python3 replay_preuzmi.py 2024 "United Kingdom" silverstone_2024
import json, os, sys, time
from urllib.request import urlopen
from urllib.parse import urlencode

def uzmi(sta, **filteri):
    time.sleep(1)  # da ne zatrpam server
    return json.load(urlopen(f"https://api.openf1.org/v1/{sta}?{urlencode(filteri)}", timeout=30))

godina, drzava, ime = sys.argv[1:4]
trka = uzmi("sessions", year=godina, country_name=drzava, session_name="Race")[0]
kljuc = trka["session_key"]
podaci = {"trka": trka}
for sta in ["drivers", "laps", "stints", "pit", "weather", "race_control"]:
    podaci[sta] = uzmi(sta, session_key=kljuc)
    print(sta, len(podaci[sta]))

os.makedirs("data/replay", exist_ok=True)
with open(f"data/replay/{ime}.json", "w") as f:
    json.dump(podaci, f)

print("stintovi vozaca 44:")
for s in podaci["stints"]:
    if s["driver_number"] == 44:
        print(" ", s["compound"], s["lap_start"], "-", s["lap_end"])
