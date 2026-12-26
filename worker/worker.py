import os
import time
import json
import random
import requests

MASTER_URL = os.environ.get("MASTER_URL", "http://f1-master:8000")
WORKER_ID = os.environ.get("WORKER_ID", "worker-unknown")

N_SIMULATIONS = 1000  # koliko puta simuliramo SVAKU strategiju (Monte Carlo) - Monako, fino za start

# koliko sekundi gube po krugu starosti gume - ovo su MOJE!!! radne procene, treba fino podesiti kasnije
DEGRADATION_PER_LAP = {"soft": 0.08, "medium": 0.05, "hard": 0.03}

# koliko je smesa sporija po krugu od soft gume kad su sve nove (sekunde) - isto moje procene
PACE_DELTA = {"soft": 0.0, "medium": 0.5, "hard": 1.0}

SC_WINDOW = 5        # koliko krugova pre planiranog stopa se isplati uci ako je safety car
SC_PIT_FACTOR = 0.5  # pit pod safety carom kosta otprilike upola (moja procena)

def register():
    while True:
        try:
            requests.post(f"{MASTER_URL}/workers/register", params={"worker_id": WORKER_ID}, timeout=5)
            return
        except requests.exceptions.RequestException:
            print(f"[{WORKER_ID}] registracija nije uspela, pokušavam ponovo za 5s...")
            time.sleep(5)

def get_task():
    try:
        resp = requests.get(f"{MASTER_URL}/workers/{WORKER_ID}/task", timeout=10)
        return resp.json()
    except requests.exceptions.RequestException:
        print(f"[{WORKER_ID}] greška pri traženju posla, pokušavam ponovo za 5s...")
        time.sleep(5)
        return {"task": None}

def safety_car_chance(lap, total_laps):
    # vise sanse na samom pocetku trke (haos u prvoj krivini), opada posle toga, bazna sansa ostaje cele trke
    #osim ako Stroll ne uradi ono svoje ahahh
    base = 0.01
    first_lap_bonus = 0.15 if lap == 1 else 0.0
    early_laps_bonus = 0.03 if lap <= 5 else 0.0
    return min(base + first_lap_bonus + early_laps_bonus, 1.0)

def stint_laps(stints, total_laps):
    # pretvara udele (0.4 = 40% trke) u krugove za konkretnu stazu
    # zaokruzujem zbir do tog stinta a ne svaki stint posebno, da ukupno uvek bude tacno total_laps
    laps, share_sum, done = [], 0.0, 0
    for stint in stints:
        share_sum += stint["share"]
        end = round(share_sum * total_laps)
        laps.append(end - done)
        done = end
    return laps

def safety_car_laps(total_laps):
    # koji krugovi su pod safety carom u jednoj simuliranoj trci, svaki traje 1 ili 2 kruga
    laps = set()
    for lap in range(1, total_laps + 1):
        if lap not in laps and random.random() < safety_car_chance(lap, total_laps):
            laps.update(range(lap, lap + random.randint(1, 2)))
    return laps

def simulate_one_strategy(strategy, track, temperature_c, rain_probability):
    # vraca "izgubljeno vreme" u sekundama - NE punu duzinu trke, samo koliko je ova strategija losija od savrsene
    #ovde zapravo izbegavam potrebu da znam idealno vreme kruga za svaku stazu....JER GA NEMAM
    #jer ono zavisi od degradacije guma
    #a ona zavisi i od vremenskih uslova, tipa guma, krugova na toj komponenti, staze...... too many variables rn
    temp_multiplier = temperature_c / 30.0            # toplije = brze trosenje guma (moja procena)
    abrasiveness_multiplier = track["track_abrasiveness"] / 3.0  # normalizovano oko srednje vrednosti 3
    total_laps = track["num_laps"]
    stints = strategy["stints"]

    stop_laps, lap_sum = [], 0  # planirani krug za svaki pit stop
    for n in stint_laps(stints, total_laps)[:-1]:
        lap_sum += n
        stop_laps.append(lap_sum)

    safety_car = safety_car_laps(total_laps)
    total_loss, stint, tire_age = 0.0, 0, 0
    for lap in range(1, total_laps + 1):
        compound = stints[stint]["compound"]
        deg_rate = DEGRADATION_PER_LAP[compound] * temp_multiplier * abrasiveness_multiplier
        total_loss += PACE_DELTA[compound] + deg_rate * tire_age  # tvrdja guma je sporija, a starija jos sporija
        tire_age += 1
        if random.random() < rain_probability / total_laps:
            total_loss += random.uniform(2, 8)   # kisa ili greska vozaca u promenljivim uslovima

        if stint < len(stop_laps):
            under_sc = lap in safety_car
            # u boks po planu, ili ranije ako je safety car unutar prozora
            if lap == stop_laps[stint] or (under_sc and lap >= stop_laps[stint] - SC_WINDOW):
                total_loss += track["pit_loss_seconds"] * (SC_PIT_FACTOR if under_sc else 1)
                stint += 1
                tire_age = 0
    return total_loss

def run_strategy_sim(track_path, strategies_path, skip, limit, temperature_c, rain_probability):
    with open(track_path) as f:
        track = json.load(f)
    with open(strategies_path) as f:
        all_strategies = json.load(f)
    my_strategies = all_strategies[int(skip):int(skip) + int(limit)]

    results = []
    for strategy in my_strategies:
        losses = [simulate_one_strategy(strategy, track, temperature_c, rain_probability) for _ in range(N_SIMULATIONS)]
        avg_loss = sum(losses) / len(losses)
        # plan po krugovima saljem uz rezultat, da dashboard moze da kaze mehanicarima kad je pit
        plan, lap_sum = [], 0
        for s, n in zip(strategy["stints"], stint_laps(strategy["stints"], track["num_laps"])):
            lap_sum += n
            # sc_from = od kog kruga ekipa mora da bude spremna ako izadje safety car
            plan.append({"compound": s["compound"], "laps": n, "sc_from": max(lap_sum - SC_WINDOW, 1)})
        results.append({"id": strategy["id"], "avg_time_loss_s": round(avg_loss, 2), "plan": plan})
        print(f"[{WORKER_ID}] {strategy['id']} -> prosecan gubitak {avg_loss:.2f}s (od {N_SIMULATIONS} simulacija)")

    return json.dumps(results)

def submit_result(chunk_id, details):
    try:
        requests.post(
            f"{MASTER_URL}/workers/{WORKER_ID}/result",
            json={"chunk_id": chunk_id, "details": details},
            timeout=10,
        )
    except requests.exceptions.RequestException:
        print(f"[{WORKER_ID}] slanje rezultata nije uspelo, komad {chunk_id} će se smatrati nezavršenim")

if __name__ == "__main__":
    register()
    print(f"[{WORKER_ID}] registrovan, čekam poslove...")
    while True:
        task = get_task()
        if task.get("task") is None and "chunk_id" not in task:
            time.sleep(10)
            continue
        print(f"[{WORKER_ID}] dobio komad {task['chunk_id']}, opseg od {task['skip']}, komada {task['limit']}")
        details = run_strategy_sim(
            task["track_path"], task["strategies_path"], task["skip"], task["limit"],
            float(task["temperature_c"]), float(task["rain_probability"]),
        )
        submit_result(task["chunk_id"], details)
        print(f"[{WORKER_ID}] REZULTAT: {details}")
