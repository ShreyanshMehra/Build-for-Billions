"""Fourth simulator: market-day attendance, household returns and rotating crews."""
from datetime import date, datetime, timedelta
import random


def population(seed, assisted_share):
    rng = random.Random(seed)
    names = ("Leela", "Tara", "Manu", "Ira", "Ajay", "Mira", "Jai", "Bela")
    surnames = ("Kale", "Rao", "Dey", "Seth", "Lal", "Bose", "Soni")
    pins = ("412105", "431122", "721101", "683101", "572101", "788001")
    def token():
        return f"{rng.getrandbits(80):020x}"
    stalls = [[token() for _ in range(5)] for _ in pins]
    def person(site):
        return dict(name=rng.choice(names)+" "+rng.choice(surnames),
                    dob=str(date(1956,1,1)+timedelta(days=rng.randrange(18200))),
                    pin_code=pins[site],device_id=token(),sim_hash=token(),
                    payout_account_hash=token())
    rows, rings, assisted = [], {}, set()
    def visit(p, site, day, at_stall):
        row = p.copy()
        stall = rng.choice(stalls[site])
        if at_stall:
            row["device_id"] = stall
        style = rng.randrange(12)
        first,last = row["name"].split()
        if style == 0:
            row["name"] = first[0]+". "+last
        elif style == 1:
            row["name"] = last+", "+first
        time = datetime(2026,4,1,8)+timedelta(days=day,minutes=rng.randrange(600))
        k = token()
        rows.append(dict(row, application_id=k, ts=time.isoformat(), ifsc="BANK0"+pins[site],
                         amount=rng.randint(10,500)*100,channel=rng.choice(("web","android","ios"))))
        if at_stall:
            assisted.add(k)
        return k

    for i in range(24):
        site = i % len(pins)
        crew = [person(site) for _ in range(5)]
        start = rng.randrange(33)
        for j in range(10):
            p = person(site)
            family = i % 4
            if family == 0:  # successive waves share a different destination
                p["payout_account_hash"] = crew[j//3]["payout_account_hash"]
            elif family == 1:  # equipment is reassigned between returning members
                p = crew[j%5].copy()
                p["device_id"] = crew[(j//2)%5]["device_id"]
            elif family == 2:  # coordination is visible through SIM and device pools
                p["sim_hash"] = crew[j%3]["sim_hash"]
                p["device_id"] = crew[(j//3)%3]["device_id"]
            elif j%3:  # some members have no observable payout link
                p["payout_account_hash"] = crew[0]["payout_account_hash"]
            k = visit(p,site,start+(j//3)*7+rng.randrange(2), family==3)
            rings[k] = i

    while len(rows)<5000:
        site = rng.randrange(len(pins))
        start = 7*rng.randrange(6)+site
        house = [person(site) for _ in range(rng.choice((1,1,2,3)))]
        home = token()
        for p in house:
            if rng.random()<.6:
                p["device_id"] = home
            for n in range(rng.choices((1,2,3),weights=(70,25,5))[0]):
                visit(p,site,start+7*n+rng.randrange(2),rng.random()<assisted_share)
                if len(rows)==5000:
                    return rows,rings,assisted
