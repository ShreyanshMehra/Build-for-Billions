"""Seeded synthetic PS-02 populations. Evaluator files must stay outside detector inputs."""
import argparse
import csv
import hashlib
import json
import random
from datetime import datetime, timedelta, date
from pathlib import Path

FIELDS = "application_id ts name dob pin_code device_id sim_hash payout_account_hash ifsc amount channel".split()
FAMILIES = ["payout_convergence", "shared_handset", "overlapping_links", "late_connection"]
SETTINGS = {
    "development": (200, 750, 4050, False),
    "validation": (200, 750, 4050, False),
    "submission": (250, 750, 4000, True),
    "lower": (100, 250, 4650, True),
    "higher": (100, 1500, 3400, True),
}
SEEDS = dict(development=1201, validation=2401, submission=3601, lower=4801, higher=4801)

def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

def generate(split, root):
    seed = SEEDS[split]
    ring_n, honest_n, ordinary_n, heldout = SETTINGS[split]
    # Separate streams keep paired ring records identical as honest mix changes.
    rng = random.Random(seed)
    rows = []
    meta = {}
    first = ["Asha", "Rupali", "Nitin", "Meera", "Farhan", "Pooja", "Vikram", "Neha", "Sanjay", "Kavita", "Arun", "Zoya"]
    last = ["Das", "Patil", "Shah", "Rao", "Khan", "Yadav", "Mishra", "Naik", "Saini", "Jain"]
    pins = ["781039", "440012", "492001", "302015", "641001", "800014", "160022", "380015"]
    counter = 0
    def token(kind):
        return hashlib.sha256(f"{seed}:{kind}:{rng.getrandbits(128)}".encode()).hexdigest()[:16]
    def person():
        return dict(name=rng.choice(first)+" "+rng.choice(last),
                    dob=str(date(1965, 1, 1)+timedelta(days=rng.randrange(13000))),
                    pin_code=rng.choice(pins), device_id="d_"+token("device"),
                    sim_hash=token("sim"), payout_account_hash=token("account"))
    def add(p, seconds, journey, family="", ring=""):
        nonlocal counter
        counter += 1
        aid = f"A{counter:05d}"
        row = dict(p, application_id=aid, ts=(datetime(2026, 10, 1)+timedelta(seconds=seconds)).isoformat(),
                   ifsc=rng.choice(["SBIN0001234", "HDFC0002345", "IDIB0283478"]),
                   amount=rng.randrange(1, 51)*1000, channel=rng.choice(["android","ios","web"]))
        rows.append(row)
        meta[aid] = dict(application_id=aid, journey=journey, family=family, ring_id=ring,
                         latent_profile=p["name"]+"|"+p["dob"])
    # Five applications per ring in development, validation and paired tests.
    ring_count = 20
    families = FAMILIES if heldout else FAMILIES[:3]
    sizes = [ring_n//ring_count]*ring_count
    for i in range(ring_n % ring_count):
        sizes[i] += 1
    for i, size in enumerate(sizes):
        family = families[i % len(families)]
        ring = f"R{i+1:03d}"
        base = rng.randrange(0, 54*86400)
        people = [person() for _ in range(size)]
        if family == "payout_convergence":
            for p in people: p["payout_account_hash"] = people[0]["payout_account_hash"]
        elif family == "shared_handset":
            for p in people: p["device_id"] = people[0]["device_id"]
        elif family == "overlapping_links":
            for j in range(1, size):
                key = "device_id" if j % 2 else "payout_account_hash"
                people[j][key] = people[j-1][key]
        else:
            for j, p in enumerate(people):
                if j == size-1:
                    p["device_id"] = people[0]["device_id"]
                    p["payout_account_hash"] = people[size//2]["payout_account_hash"]
                elif j < size//2:
                    p["payout_account_hash"] = people[0]["payout_account_hash"]
                else:
                    p["payout_account_hash"] = people[size//2]["payout_account_hash"]
        for j,p in enumerate(people):
            delay = j*120 if family != "late_connection" else (5*86400 if j == size-1 else j*120)
            add(p, base+delay, "ring", family, ring)
    # Independent honest stream; all honest journeys use the same field generators.
    rng = random.Random(seed+100000)
    used = 0
    borrowed_handsets = []
    while used < honest_n:
        p = person()
        borrowed_handsets.append(p["device_id"])
        t = rng.randrange(0, 59*86400)
        kind = ["borrowed_phone", "sim_change", "payout_change", "name_variation", "timing"][used % 5]
        add(p, t, kind)
        used += 1
        if used >= honest_n: break
        q = p.copy()
        if kind == "borrowed_phone":
            q["device_id"] = rng.choice(borrowed_handsets[:-1]) if len(borrowed_handsets) > 1 else person()["device_id"]
        elif kind == "sim_change": q["sim_hash"] = token("sim")
        elif kind == "payout_change": q["payout_account_hash"] = token("account")
        elif kind == "name_variation": q["name"] = p["name"][0]+". "+p["name"].split()[-1]
        add(q, t+rng.randrange(20, 900), kind)
        used += 1
    for _ in range(ordinary_n):
        add(person(), rng.randrange(60*86400), "ordinary")
    rows.sort(key=lambda r:(r["ts"],r["application_id"]))
    folder = root / split
    folder.mkdir(parents=True, exist_ok=True)
    write_csv(folder/"applications.csv", FIELDS, rows)
    write_csv(folder/"labels.csv", ["application_id","ring_id"],
              [dict(application_id=r["application_id"],ring_id=meta[r["application_id"]]["ring_id"]) for r in rows if meta[r["application_id"]]["ring_id"]])
    write_csv(folder/"journeys.csv", ["application_id","journey","family","ring_id","latent_profile"],
              [meta[r["application_id"]] for r in rows])
    manifest = dict(split=split, seed=seed, generator_version="1.0", settings=dict(ring=ring_n, lookalike=honest_n, ordinary=ordinary_n, days=60),
                    row_count=len(rows), ring_count=ring_count, allowed_families=families,
                    paired_population_id="sharing-pair" if split in ("lower","higher") else None,
                    hashes={name:hashlib.sha256((folder/name).read_bytes()).hexdigest() for name in ["applications.csv","labels.csv","journeys.csv"]})
    (folder/"manifest.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=[*SETTINGS,"all"], default="development")
    parser.add_argument("--output", type=Path, default=Path("populations"))
    args = parser.parse_args()
    for split in SETTINGS if args.split == "all" else [args.split]:
        generate(split, args.output)

