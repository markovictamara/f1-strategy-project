# pravi sve strategije sa 1, 2 i 3 pit stopa i upisuje ih u data/strategies_all.json
# upotreba: python3 generate.py
import json
from itertools import product, combinations

STEP = 5       # korak u procentima trke
MIN_STINT = 10  # kraci stint od 10% trke nema smisla
SHORT = {"soft": "S", "medium": "M", "hard": "H"}

strategies = []
for stops in (1, 2, 3):
    for cuts in combinations(range(STEP, 100, STEP), stops):  # u kom procentu trke je svaki stop
        edges = (0, *cuts, 100)
        lengths = [b - a for a, b in zip(edges, edges[1:])]
        if min(lengths) < MIN_STINT:
            continue
        for compounds in product(SHORT, repeat=stops + 1):
            if len(set(compounds)) < 2:  # pravilo F1: bar dve razlicite smese
                continue
            strategies.append({
                "id": "-".join(f"{SHORT[c]}{n}" for c, n in zip(compounds, lengths)),
                "stints": [{"compound": c, "share": n / 100} for c, n in zip(compounds, lengths)],
            })

with open("data/strategies_all.json", "w") as f:
    json.dump(strategies, f)
print(f"napravljeno {len(strategies)} strategija")
