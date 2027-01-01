# uci trosenje guma iz pravih vremena krugova (linearna regresija)
# upotreba: python3 uci.py bahrain_2024
import json, sys
from statistics import median

def krugovi(ime):
    with open(f"data/replay/{ime}.json") as f:
        p = json.load(f)
    sc, aktivan = set(), False
    for n in range(1, max(l["lap_number"] for l in p["laps"]) + 1):
        for m in p["race_control"]:
            if m["category"] == "SafetyCar" and m["lap_number"] == n:
                aktivan = "DEPLOYED" in m["message"]
                sc.add(n)
        if aktivan:
            sc.add(n)
    for vozac in {l["driver_number"] for l in p["laps"]}:
        st = [s for s in p["stints"] if s["driver_number"] == vozac]
        red = []
        for l in p["laps"]:
            n, t = l["lap_number"], l["lap_duration"]
            if l["driver_number"] != vozac or not t or n == 1 or n in sc or l["is_pit_out_lap"]:
                continue
            s = next((s for s in st if s["lap_start"] <= n <= s["lap_end"]), None)
            if s is None or n == s["lap_end"] or s["compound"] not in ("SOFT", "MEDIUM", "HARD"):
                continue  # n == lap_end je krug ulaska u boks
            red.append((n, s["compound"], (s["tyre_age_at_start"] or 0) + n - s["lap_start"], t))
        if red:
            granica = 1.07 * median(r[3] for r in red)  # izbacujem spore krugove (gust saobracaj, greske)
            yield [r for r in red if r[3] < granica]

def resi(A, b):
    n = len(b)
    for i in range(n):
        for j in range(i + 1, n):
            k = A[j][i] / A[i][i]
            A[j] = [x - k * y for x, y in zip(A[j], A[i])]
            b[j] -= k * b[i]
    x = [0.0] * n
    for i in reversed(range(n)):
        x[i] = (b[i] - sum(A[i][j] * x[j] for j in range(i + 1, n))) / A[i][i]
    return x

vozaci = list(krugovi(sys.argv[1]))
smese = sorted({r[1] for v in vozaci for r in v})
imena = ["krug trke (gorivo i staza)"] + [f"{s} po krugu starosti" for s in smese] + [f"{s} naspram {smese[0]}" for s in smese[1:]]
X, y = [], []
for v in vozaci:
    redovi = [[r[0]] + [r[2] if r[1] == s else 0 for s in smese] + [1 if r[1] == s else 0 for s in smese[1:]] for r in v]
    # oduzimam prosek vozaca, da brzina bolida ne utice na rezultat
    sr = [sum(k) / len(v) for k in zip(*redovi)]
    sy = sum(r[3] for r in v) / len(v)
    X += [[a - b for a, b in zip(red, sr)] for red in redovi]
    y += [r[3] - sy for r in v]
k = len(imena)
b = resi([[sum(r[i] * r[j] for r in X) for j in range(k)] for i in range(k)],
         [sum(r[i] * t for r, t in zip(X, y)) for i in range(k)])
print(f"iskorisceno krugova: {len(y)}, vozaca: {len(vozaci)}")
for ime, v in zip(imena, b):
    print(f"  {ime:28} {v:+.3f} s")
