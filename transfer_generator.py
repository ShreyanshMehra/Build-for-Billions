"""Independent household and resource-pool simulator for the PS-02 transfer test."""
import random
from datetime import date, datetime, timedelta

NAMES = ("Anita", "Ravi", "Aman", "Sneha", "Isha", "Veena", "Mohan", "Anil")
SURNAMES = ("Sen", "Rath", "Pal", "Nair", "Kadam", "Seth")
START = datetime(2026, 8, 1, 8)
FIELDS = ("application_id", "ts", "name", "dob", "pin_code", "device_id",
          "sim_hash", "payout_account_hash", "ifsc", "amount", "channel")


def token(rng):
    return f"{rng.getrandbits(96):024x}"


def profile(rng, surname, pin):
    return dict(name=rng.choice(NAMES) + " " + surname,
                dob=str(date(1960, 1, 1) + timedelta(days=rng.randrange(16500))),
                pin_code=pin, device_id=token(rng), sim_hash=token(rng),
                payout_account_hash=token(rng))


def application(rng, person, when):
    amount = max(1000, min(50000, round(rng.lognormvariate(9, .75) / 100) * 100))
    return dict(person, application_id=token(rng), ts=when.isoformat(timespec="seconds"),
                amount=amount, ifsc="TEST0" + person["payout_account_hash"][:6].upper(),
                channel=rng.choices(("android", "ios", "web"), (8, 1, 1))[0])


def generate(seed, sharing):
    # Split random streams so the exact same fraud events occur in paired scenarios.
    rng = random.Random(2 * seed)
    rows, truth = [], {}
    for ring in range(20):
        size = (12, 13)[ring % 2]
        family = ("pooled_payouts", "shared_devices", "rotating_pairs", "sparse_links")[ring % 4]
        devices = [token(rng) for _ in range(3)]
        accounts = [token(rng) for _ in range(3)]
        when = START + timedelta(days=rng.uniform(0, 40))
        previous = None
        for i in range(size):
            person = profile(rng, rng.choice(SURNAMES), str(rng.choice((682011, 781001, 492001))))
            if family == "pooled_payouts":
                person["payout_account_hash"] = rng.choice(accounts)
            elif family == "shared_devices":
                person["device_id"] = rng.choice(devices)
            elif family == "rotating_pairs" and previous:
                field = rng.choice(("payout_account_hash", "device_id", "sim_hash"))
                person[field] = previous[field]
            elif family == "sparse_links" and rng.random() < .55:
                person["device_id"] = rng.choice(devices)
            when += timedelta(seconds=min(120000, rng.expovariate(1 / 14000)))
            row = application(rng, person, when)
            rows.append(row)
            truth[row["application_id"]] = (f"R{ring}", family)
            previous = person

    rng = random.Random(2 * seed + 1)
    while len(rows) < 5000:
        surname = rng.choice(SURNAMES)
        pin = str(rng.choice((682011, 781001, 492001)))
        shared = token(rng)
        when = START + timedelta(days=rng.uniform(0, 50))
        for _ in range(rng.choice((1, 2, 2, 3, 4))):
            person = profile(rng, surname, pin)
            # Always draw the decision, keeping the other population attributes paired.
            if rng.random() < sharing:
                person["device_id"] = shared
            arrival = when + timedelta(hours=rng.uniform(0, 48))
            rows.append(application(rng, person, arrival))
            if len(rows) < 5000 and rng.random() < .20:
                retry = person.copy()
                if rng.random() < .35:
                    retry["name"] = surname + ", " + person["name"].split()[0]
                if rng.random() < .25:
                    retry["device_id"] = token(rng)
                rows.append(application(rng, retry, arrival + timedelta(minutes=rng.uniform(2, 720))))
            if len(rows) == 5000:
                break
    return sorted(rows, key=lambda r: (r["ts"], r["application_id"])), truth
