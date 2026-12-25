"""How often do the regex rules agree with the reviewer? Usage: python compare.py pages [region ...]

The rules say yes / check / no, or elsewhere: a yes or check, but the website names no address in the region.
The reviewer (data/review.csv) says yes / unsure / no / unknown.
"""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

import rules

DATA = Path(__file__).resolve().parent.parent / "data"


def main():
    folder, regions = Path(sys.argv[1]), sys.argv[2:]
    cities = json.loads((DATA / "catalog.json").read_text("utf-8"))["cities"]
    postcodes = {city["id"]: city["postcodes"] for city in cities}
    tables = {"dexa": Counter(), "blood": Counter()}
    with (DATA / "review.csv").open(encoding="utf-8") as file:
        reviews = [r for r in csv.DictReader(file) if r["dexa"] != "unknown" and r["region"] in (regions or postcodes)]
    for review in reviews:
        region = review["region"]
        site = json.loads((folder / region / f"{review['site']}.json").read_text("utf-8"))
        here = rules.in_region(site["pages"] + site["contact"], postcodes[region])
        for service, rule in (("dexa", rules.dexa), ("blood", rules.blood)):
            answer = rule(site["pages"])[0]
            if answer != "no" and not here:
                answer = "elsewhere"
            tables[service][answer, review[service]] += 1
            if review[service] == "yes" and answer != "yes":
                print(f"  missed: {service}, {region}, {review['site']}, the rules say {answer}")
    for service, table in tables.items():
        print(f"{service}: {sum(table.values())} websites")
        for answer in ("yes", "check", "elsewhere", "no"):
            counts = ", ".join(f"{verdict} {table[answer, verdict]}" for verdict in ("yes", "unsure", "no"))
            print(f"  rules say {answer:9} -> reviewer says {counts}")


if __name__ == "__main__":
    main()
