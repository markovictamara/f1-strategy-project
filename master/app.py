from fastapi import FastAPI
from pydantic import BaseModel
from contextlib import asynccontextmanager
from fastapi.staticfiles import StaticFiles
import redis
import math
import time
import uuid
import asyncio
import json
import os
from statistics import median

r = redis.Redis(host="f1-redis", port=6379, decode_responses=True)
HEARTBEAT_TIMEOUT = 30  # sekundi
REAP_INTERVAL = 5  # sekundi

async def reap_dead_workers():
    while True:
        await asyncio.sleep(REAP_INTERVAL)
        now = time.time()
        for chunk_key in r.scan_iter("chunk:*"):
            chunk = r.hgetall(chunk_key)
            if chunk.get("status") != "assigned":
                continue
            worker_id = chunk.get("assigned_to")
            worker = r.hgetall(f"worker:{worker_id}")
            last_seen = float(worker.get("last_seen", 0))
            if now - last_seen > HEARTBEAT_TIMEOUT:
                chunk_id = chunk_key.split(":", 1)[1]
                job_id = chunk["job_id"]
                print(f"[master] radnik {worker_id} nije javljao > {HEARTBEAT_TIMEOUT}s, "
                      f"vraćam komad {chunk_id} u red čekanja")
                r.hset(chunk_key, mapping={"status": "pending"})
                r.rpush(f"queue:{job_id}", chunk_id)

@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(reap_dead_workers())
    yield
    task.cancel()

app = FastAPI(lifespan=lifespan)

class NewJob(BaseModel):
    task_type: str = "strategy_sim"    # zasad jedini tip, ostavljam polje ako dodam jos neki
    strategies_path: str               # JSON niz strategija
    track_path: str                    # JSON sa parametrima staze
    chunk_size: int = 1                # 1 = svaka strategija je svoj komad, da se radnici stvarno podele
    temperature_c: float = 25.0
    rain_probability: float = 0.0

def count_items(strategies_path: str) -> int:
    with open(strategies_path) as f:
        return len(json.load(f)) #rekla sam broj elemente niza ucitanog JSONa
        #sto? jer je strategies_example.json =1 json niz sa 3 objekta

@app.post("/jobs")
def create_job(job: NewJob):
    job_id = str(uuid.uuid4())
    total_items = count_items(job.strategies_path)
    num_chunks = math.ceil(total_items / job.chunk_size)
    for i in range(num_chunks):
        chunk_id = f"{job_id}:{i}"
        r.hset(f"chunk:{chunk_id}", mapping={
            "job_id": job_id,
            "task_type": job.task_type,
            "track_path": job.track_path,
            "strategies_path": job.strategies_path,
            "skip": i * job.chunk_size,
            "limit": job.chunk_size,
            "temperature_c": job.temperature_c, #putuje kroz ceo lanac
            #od POST/jobs (new job) pa upise svaki chunk pa vrati radniku kroz get task pa prosledjuje u run_strategy_sim
            "rain_probability": job.rain_probability,
            "status": "pending",
        })
        r.rpush(f"queue:{job_id}", chunk_id)
    r.hset(f"job:{job_id}", mapping={
        "status": "running", "task_type": job.task_type,
        "num_chunks": num_chunks, "done_chunks": 0,
        # ovo je samo za dashboard, da znam koji je posao koji bez pamcenja job_id
        "track": os.path.basename(job.track_path).removesuffix(".json"),
        "temperature_c": job.temperature_c, "rain_probability": job.rain_probability,
        "created": time.time(),
        "num_strategies": total_items,
    })
    return {"job_id": job_id, "num_chunks": num_chunks}

@app.get("/jobs/{job_id}")
def get_job(job_id: str):
    job = r.hgetall(f"job:{job_id}")
    if job:
        job["findings"] = r.lrange(f"job:{job_id}:findings", 0, -1)
    return job

@app.get("/jobs")
def list_jobs():
    jobs = []
    for job_key in r.scan_iter("job:*"):
        if job_key.endswith(":findings"):
            continue  # ovo je lista rezultata a ne posao, hgetall na njoj puca i rusi ceo dashboard
        job_id = job_key.split(":", 1)[1]
        job = r.hgetall(job_key)
        job["job_id"] = job_id
        jobs.append(job)
    jobs.sort(key=lambda j: float(j.get("created", 0)), reverse=True)  # najnoviji gore
    return jobs

@app.get("/workers")
def list_workers():
    workers = []
    for worker_key in r.scan_iter("worker:*"):
        worker_id = worker_key.split(":", 1)[1]
        worker = r.hgetall(worker_key)
        last_seen = float(worker.get("last_seen", 0))
        worker["worker_id"] = worker_id
        worker["alive"] = (time.time() - last_seen) < HEARTBEAT_TIMEOUT
        workers.append(worker)
    return workers

@app.post("/workers/register")
def register_worker(worker_id: str):
    r.hset(f"worker:{worker_id}", mapping={"last_seen": time.time(), "status": "idle"})
    # radnik se tek prijavio = restartovan je i ne drzi vise nista
    # sta god je ostalo "assigned" na njemu vracam u red, inace visi zauvek
    for chunk_key in r.scan_iter("chunk:*"):
        chunk = r.hgetall(chunk_key)
        if chunk.get("status") == "assigned" and chunk.get("assigned_to") == worker_id:
            r.hset(chunk_key, "status", "pending")
            r.rpush(f"queue:{chunk['job_id']}", chunk_key.split(":", 1)[1])
            print(f"[master] {worker_id} se ponovo prijavio, vracam {chunk_key} u red", flush=True)
    return {"ok": True}

@app.get("/workers/{worker_id}/task")
def get_task(worker_id: str):
    r.hset(f"worker:{worker_id}", "last_seen", time.time())  # heartbeat
    for job_key in r.scan_iter("queue:*"):
        job_id = job_key.split(":", 1)[1]
        chunk_id = r.lpop(job_key)
        if chunk_id:
            chunk = r.hgetall(f"chunk:{chunk_id}")
            chunk["status"] = "assigned"
            chunk["assigned_to"] = worker_id
            chunk["assigned_at"] = time.time()
            r.hset(f"chunk:{chunk_id}", mapping=chunk)
            return {
                "chunk_id": chunk_id,
                "task_type": chunk["task_type"],
                "track_path": chunk["track_path"],
                "strategies_path": chunk["strategies_path"],
                "skip": chunk["skip"],
                "limit": chunk["limit"],
                "temperature_c": chunk.get("temperature_c", 25.0),
                "rain_probability": chunk.get("rain_probability", 0.0),
            }
    return {"task": None}

class Result(BaseModel):
    chunk_id: str
    details: str | None = None

@app.post("/workers/{worker_id}/result")
def submit_result(worker_id: str, result: Result):
    chunk = r.hgetall(f"chunk:{result.chunk_id}")
    claimed = r.hsetnx(f"chunk:{result.chunk_id}", "claimed", "1")
    if not claimed:
        return {"ok": True, "note": "already recorded, ignored"}
    job_id = chunk["job_id"]
    task_type = chunk.get("task_type", "strategy_sim")
    r.hset(f"chunk:{result.chunk_id}", "status", "done")
    r.hincrby(f"job:{job_id}", "done_chunks", 1)
    if task_type in ("strategy_sim", "preostalo"):
        if result.details:
            r.rpush(f"job:{job_id}:findings", result.details)
        job = r.hgetall(f"job:{job_id}")
        if int(job.get("done_chunks", 0)) >= int(job.get("num_chunks", 0)):
            # svi delovi gotovi - prodji kroz SVE prijavljene strategije i nadji najbrzu (najmanji gubitak)
            all_entries = r.lrange(f"job:{job_id}:findings", 0, -1)
            best = None
            for entry in all_entries:
                for strat in json.loads(entry):
                    if best is None or strat["avg_time_loss_s"] < best["avg_time_loss_s"]:
                        best = strat #najbolja je ona najbrza tj ssa min gubitkom i upisujem je dole u best str id
            r.hset(f"job:{job_id}", mapping={
                "status": "done",
                "best_strategy_id": best["id"] if best else "",
                "best_avg_time_loss_s": best["avg_time_loss_s"] if best else -1,
                "best_plan": json.dumps(best.get("plan", []) if best else []),
            })
    elif task_type == "uci":
        r.rpush(f"job:{job_id}:findings", result.details)
        job = r.hgetall(f"job:{job_id}")
        if int(job["done_chunks"]) >= int(job["num_chunks"]):
            svi = [t for e in r.lrange(f"job:{job_id}:findings", 0, -1) for t in json.loads(e)]
            naucene = {k: round(median([t["b"][k] for t in svi if k in t["b"]]), 3)
                       for k in sorted({k for t in svi for k in t["b"]})}
            r.hset(f"job:{job_id}", mapping={"status": "done", "naucene": json.dumps(naucene),
                   "best_strategy_id": "naucene gume", "best_avg_time_loss_s": 0, "best_plan": "[]"})
    return {"ok": True}

app.mount("/dashboard", StaticFiles(directory="static", html=True), name="dashboard")
