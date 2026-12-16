"""Fifth synthetic population: mobile enrollment teams rotating among catchments."""
import random
from datetime import date, datetime, timedelta

ORIGIN = datetime(2026, 1, 5, 8)
PINS = ("342006", "621001", "833101", "585401", "761001", "815301")


def population(seed, stall_probability):
    rng = random.Random(seed)

    def token():
        return f"{rng.getrandbits(96):024x}"

    # One team moves between two catchments; a replacement handset starts mid-period.
    phones = [[token(), token()] for _ in range(3)]
    def borrower(zone):
        first = rng.choice(("Anita", "Maya", "Vimal", "Vasu", "Jaya", "Prem", "Amin", "Rani"))
        last = rng.choice(("Dev", "Nayak", "Devi", "Joshi", "Ali", "Saha", "Paul"))
        return dict(name=first+" "+last, dob=str(date(1955,1,1)+timedelta(days=rng.randrange(19000))),
                    pin_code=PINS[zone], device_id=token(), sim_hash=token(), payout_account_hash=token())

    rows, truth, users, stalls = [], {}, {}, set()
    def emit(person, day, zone, assisted):
        row = person.copy()
        if assisted:
            row["device_id"] = phones[(zone//2 + day//14) % 3][int(day>=28)]
        hour = rng.choices((1, 5, 9), (5, 3, 2))[0]
        when = ORIGIN + timedelta(days=day,hours=hour,minutes=rng.randrange(120))
        k = token()
        rows.append(dict(row,application_id=k,ts=when.isoformat(),ifsc="SYNB0"+PINS[zone],
                         channel=rng.choice(("android","ios","web")),amount=rng.randint(10,500)*100))
        if assisted:
            stalls.add(k)
        return k

    for ring in range(20):
        zone = rng.randrange(6)
        people = [borrower(zone) for _ in range(4)]
        start = rng.randrange(25)
        size = 6 + 2*(ring % 5)
        for j in range(size):
            p = borrower(zone)
            family = ring % 4
            if family == 0:  # rolling beneficiary pool with occasional returning members
                p["payout_account_hash"] = people[(j//3)%4]["payout_account_hash"]
                if j%3 == 2:
                    p["device_id"] = people[0]["device_id"]
            elif family == 1:  # four profiles circulate between two handsets
                p = people[j%4].copy()
                p["device_id"] = people[(j//3)%2]["device_id"]
            elif family == 2:  # linked batches switch between SIMs and accounts
                if j%3:
                    p["sim_hash"] = people[(j//3)%4]["sim_hash"]
                if j%2 == 0:
                    p["payout_account_hash"] = people[(j//4)%4]["payout_account_hash"]
            elif j%3 != 0:
                p["payout_account_hash"] = people[1]["payout_account_hash"]
            k = emit(p,start+(j//2)*2+rng.randrange(2),zone,family==3)
            truth[k] = ring

    for n in range(4000):
        zone = rng.randrange(6)
        p = borrower(zone)
        start = rng.randrange(45)
        for visit in range(1 + int(n%5==0)):
            observed = p.copy()
            if visit and rng.random()<.30:
                observed["name"] = p["name"].split()[0]
            if visit and rng.random()<.18:
                observed["sim_hash"] = token()
            day = start + visit*rng.randrange(1,12)
            k = emit(observed,day,zone,rng.random()<stall_probability)
            users[k] = n
    return rows, truth, users, stalls
