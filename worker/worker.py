import os
import time
import subprocess
import socket
import json
import random
import requests

MASTER_URL = os.environ.get("MASTER_URL", "http://master:8000")
WORKER_ID = os.environ.get("WORKER_ID", "worker-unknown")

N_SIMULATIONS = 1000  # koliko puta simuliramo SVAKU strategiju (Monte Carlo) - Monako, fino za start

# koliko sekundi gube po krugu starosti gume - ovo su MOJE!!! radne procene, treba fino podesiti kasnije
DEGRADATION_PER_LAP = {"soft": 0.08, "medium": 0.05, "hard": 0.03}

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

def run_hashcat(handshake_path, wordlist_path, skip, limit):
    cmd = [
        "hashcat", "-m", "22000", "-a", "0",
        handshake_path, wordlist_path,
        "--skip", str(skip), "--limit", str(int(skip) + int(limit)),
        "--potfile-disable", "-o", "/tmp/found.txt",
    ]
    subprocess.run(cmd, check=False)
    if os.path.exists("/tmp/found.txt"):
        with open("/tmp/found.txt") as f:
            line = f.read().strip()
        os.remove("/tmp/found.txt")
        if line:
            password = line.split(":")[-1]
            return True, password
    return False, None

def run_portscan(input_list_path, skip, limit):
    with open(input_list_path) as f:
        lines = [l.strip() for l in f if l.strip()]
    my_targets = lines[int(skip):int(skip) + int(limit)]
    open_targets = []
    for target in my_targets:
        host, port_str = target.rsplit(":", 1)
        port = int(port_str)
        try:
            with socket.create_connection((host, port), timeout=3):
                open_targets.append(target)
                print(f"[{WORKER_ID}] {target} -> OTVOREN")
        except (socket.timeout, ConnectionRefusedError, OSError):
            print(f"[{WORKER_ID}] {target} -> zatvoren/nedostupan")
    found = len(open_targets) > 0
    details = json.dumps(open_targets) if found else None
    return found, details

def safety_car_chance(lap, total_laps):
    # vise sanse na samom pocetku trke (haos u prvoj krivini), opada posle toga, bazna sansa ostaje cele trke
    #osim ako Stroll ne uradi ono svoje ahahh
    base = 0.01
    first_lap_bonus = 0.15 if lap == 1 else 0.0
    early_laps_bonus = 0.03 if lap <= 5 else 0.0
    return min(base + first_lap_bonus + early_laps_bonus, 1.0)

def simulate_one_strategy(strategy, track, temperature_c, rain_probability):
    # vraca "izgubljeno vreme" u sekundama - NE punu duzinu trke, samo koliko je ova strategija losija od savrsene
    #ovde zapravo izbegavam potrebu da znam idealno vreme kruga za svaku stazu....JER GA NEMAM
    #jer ono zavisi od degradacije guma
    #a ona zavisi i od vremenskih uslova, tipa guma, krugova na toj komponenti, staze...... too many variables rn
    total_loss = 0.0
    lap_counter = 0
    temp_multiplier = temperature_c / 30.0            # toplije = brze trosenje guma (moja procena)
    abrasiveness_multiplier = track["track_abrasiveness"] / 3.0  # normalizovano oko srednje vrednosti 3

    for stint in strategy["stints"]:
        compound = stint["compound"]
        deg_rate = DEGRADATION_PER_LAP[compound] * temp_multiplier * abrasiveness_multiplier
        for tire_age in range(stint["laps"]):
            lap_counter += 1
            total_loss += deg_rate * tire_age  # starija guma = sporiji krug
            if random.random() < safety_car_chance(lap_counter, track["num_laps"]):
                total_loss += random.uniform(5, 15)  # bezbednosni automobil/incident
            if random.random() < rain_probability / track["num_laps"]:
                total_loss += random.uniform(2, 8)   # kisa ili greska vozaca u promenljivim uslovima
        total_loss += track["pit_loss_seconds"]  # svaki stint se (osim poslednjeg) zavrsava pit-stopom

    total_loss -= track["pit_loss_seconds"]  # poslednji stint NE zavrsava se pit-stopom, pa visak oduzimamo
    return total_loss

def run_strategy_sim(target_path, input_list_path, skip, limit, temperature_c, rain_probability):
    with open(target_path) as f:
        track = json.load(f)
    with open(input_list_path) as f:
        all_strategies = json.load(f)
    my_strategies = all_strategies[int(skip):int(skip) + int(limit)]

    results = []
    for strategy in my_strategies:
        losses = [simulate_one_strategy(strategy, track, temperature_c, rain_probability) for _ in range(N_SIMULATIONS)]
        avg_loss = sum(losses) / len(losses)
        results.append({"id": strategy["id"], "avg_time_loss_s": round(avg_loss, 2)})
        print(f"[{WORKER_ID}] {strategy['id']} -> prosecan gubitak {avg_loss:.2f}s (od {N_SIMULATIONS} simulacija)")

    return True, json.dumps(results)

def submit_result(chunk_id, found, details):
    try:
        requests.post(
            f"{MASTER_URL}/workers/{WORKER_ID}/result",
            json={"chunk_id": chunk_id, "found": found, "details": details},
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
        task_type = task.get("task_type", "wpa_crack")
        print(f"[{WORKER_ID}] dobio komad {task['chunk_id']} (tip: {task_type}), opseg {task['skip']}-{task['limit']}")
        if task_type == "port_scan":
            found, details = run_portscan(task["input_list_path"], task["skip"], task["limit"])
        elif task_type == "strategy_sim":
            found, details = run_strategy_sim(
                task["target_path"], task["input_list_path"], task["skip"], task["limit"],
                float(task.get("temperature_c", 25.0)), float(task.get("rain_probability", 0.0)),
            )
        else:
            found, details = run_hashcat(task["target_path"], task["input_list_path"], task["skip"], task["limit"])
        submit_result(task["chunk_id"], found, details)
        if found:
            print(f"[{WORKER_ID}] REZULTAT: {details}")
