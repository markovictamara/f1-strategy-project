# pusta snimljenu trku krug po krug
# upotreba: python3 replay.py silverstone_2024 44
import json, sys
from datetime import datetime

def vreme(t):
    return datetime.fromisoformat(t)

def stanja(ime, vozac):
    with open(f"data/replay/{ime}.json") as f:
        p = json.load(f)
    ukupno = max(l["lap_number"] for l in p["laps"])
    krugovi = sorted((l for l in p["laps"] if l["driver_number"] == vozac), key=lambda l: l["lap_number"])
    stintovi = [s for s in p["stints"] if s["driver_number"] == vozac]
    kisa, sc = False, False
    for l in krugovi:
        n = l["lap_number"]
        st = next((s for s in stintovi if s["lap_start"] <= n <= s["lap_end"]), None)
        if st is None:
            continue
        # kisa: poslednje merenje pre pocetka kruga
        if l["date_start"]:
            ranije = [w for w in p["weather"] if vreme(w["date"]) <= vreme(l["date_start"])]
            if ranije:
                kisa = bool(ranije[-1]["rainfall"])
        for m in p["race_control"]:
            if m["category"] == "SafetyCar" and m["lap_number"] == n:
                sc = "DEPLOYED" in m["message"]
        yield {"krug": n, "ukupno": ukupno, "guma": st["compound"],
               "starost": (st["tyre_age_at_start"] or 0) + n - st["lap_start"],
               "kisa": kisa, "sc": sc}

if __name__ == "__main__":
    for s in stanja(sys.argv[1], int(sys.argv[2])):
        print(f"krug {s['krug']:2}/{s['ukupno']}  {s['guma']:12} starost {s['starost']:2}"
              f"{'  KISA' if s['kisa'] else ''}{'  SC' if s['sc'] else ''}")
