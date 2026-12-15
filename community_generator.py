"""Third transfer population: repeat visits, local service desks and mixed-use devices."""
import random
from datetime import date, datetime, timedelta

START = datetime(2026, 6, 1)
PINS = ("781005", "682016", "493221", "413501", "802101", "632001")


def population(seed, desk_share):
    rng = random.Random(seed)

    def token():
        return f"{rng.getrandbits(80):020x}"

    desks = [[token() for _ in range(6)] for _ in PINS]
    branches = ["BANK0" + f"{i:06d}" for i in range(len(PINS))]

    def new_person(area):
        first = rng.choice(("Anju", "Deepa", "Amar", "Tarun", "Nila", "Ritu", "Ajit", "Indu"))
        last = rng.choice(("Roy", "Saha", "Dey", "Rai", "Patel", "Soni", "Basu"))
        return dict(name=f"{first} {last}", dob=str(date(1959, 1, 1) + timedelta(days=rng.randrange(17000))),
                    pin_code=PINS[area], ifsc=branches[area], device_id=token(),
                    sim_hash=token(), payout_account_hash=token())

    rows, labels = [], {}

    def visit(person, day):
        observed = person.copy()
        # Occasional omissions and case differences affect both classes.
        style = rng.random()
        if style < .05:
            observed["name"] = observed["name"].split()[0]
        elif style < .20:
            observed["name"] = observed["name"].upper()
        when = START + timedelta(days=day, hours=rng.uniform(9, 20))
        key = token()
        rows.append(dict(observed, application_id=key, ts=when.isoformat(timespec="seconds"),
                         channel=rng.choice(("android", "android", "ios", "web")),
                         amount=rng.choice((1500, 3500, 8000, 14500, 22000, 45000))))
        return key

    for ring in range(20):
        area = rng.randrange(len(PINS))
        members = [new_person(area) for _ in range(10)]
        start = rng.randrange(30)
        family = ("two_crews", "returning_profiles", "account_pairs", "mixed_desks")[ring % 4]
        for i, member in enumerate(members):
            p = member.copy()
            if family == "two_crews":
                p["device_id"] = members[i % 2]["device_id"]
                if i % 3 == 0:
                    p["payout_account_hash"] = members[0]["payout_account_hash"]
            elif family == "returning_profiles":
                p = members[i % 4].copy()
                p["sim_hash"] = member["sim_hash"]
                if i >= 4:
                    p["device_id"] = members[0]["device_id"]
            elif family == "account_pairs":
                p["payout_account_hash"] = members[(i // 2) * 2]["payout_account_hash"]
                p["sim_hash"] = members[(i + 1) // 2]["sim_hash"]
            else:
                p["device_id"] = desks[area][i % 3]
                if i % 2:
                    p["payout_account_hash"] = members[0]["payout_account_hash"]
            key = visit(p, start + i + rng.randrange(3))
            labels[key] = (f"R{ring}", family)

    # Draw entire visit choices regardless of scenario to keep the pair matched.
    while len(rows) < 5000:
        area = rng.randrange(len(PINS))
        person = new_person(area)
        first_day = rng.randrange(42)
        count = rng.choices((1, 2, 3), weights=(72, 22, 6))[0]
        for i in range(min(count, 5000 - len(rows))):
            p = person.copy()
            alternate = rng.choice(desks[area])
            if rng.random() < desk_share:
                p["device_id"] = alternate
            visit(p, first_day + i * rng.randrange(1, 8))
    return sorted(rows, key=lambda r: (r["ts"], r["application_id"])), labels
