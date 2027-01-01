# za svaki krug prave trke izracuna savet i snimi ga za dashboard
# upotreba: python3 replay_pripremi.py silverstone_2024 44
import json, subprocess, sys
from replay import stanja

ime, vozac = sys.argv[1], int(sys.argv[2])
sva = list(stanja(ime, vozac))
for i, s in enumerate(sva):
    if s["guma"] in ("INTERMEDIATE", "WET"):
        # ovo je obicno pravilo, model ovo ne racuna
        savet = "ostani dok pada" if s["kisa"] else "boks, vrati gume za suvo"
        s["u_boks"] = not s["kisa"]
    else:
        izlaz = subprocess.run([sys.executable, "preostalo.py", ime, str(vozac), str(s["krug"])],
                               capture_output=True, text=True, check=True).stdout.splitlines()
        savet = izlaz[1].strip().rsplit(":", 1)[0]
        s["u_boks"] = f"na krugu {s['krug']}," in savet
    s["savet"] = savet
    s["stvarno_boks"] = i + 1 < len(sva) and sva[i + 1]["guma"] != s["guma"]
    print(s["krug"], savet)
with open("master/static/replay.json", "w") as f:
    json.dump({"trka": ime, "vozac": vozac, "krugovi": sva}, f)
