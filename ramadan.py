#!/usr/bin/env python3
"""When Ramadan and the two Eids fall, and how long each fast is in Cairo.

    python ramadan.py 2027
    python ramadan.py 2027 --fast-length

Dates come from the Aladhan API (https://aladhan.com/prayer-times-api), which
converts with a calculated Islamic calendar. Egypt announces the start of the
month by sighting, so the real first day can be one day either side. See README.md.
"""

import argparse
import datetime
import json
import sys
import urllib.parse
import urllib.request
from decimal import Decimal

API = "https://api.aladhan.com/v1"
CAIRO = (Decimal("30.0444"), Decimal("31.2357"))
METHOD = 5  # Egyptian General Authority of Survey, the method Egypt uses

MONTHS = (
    ("Muharram", 1), ("Safar", 2), ("Rabi al-Awwal", 3), ("Rabi al-Thani", 4),
    ("Jumada al-Ula", 5), ("Jumada al-Akhira", 6), ("Rajab", 7), ("Shaban", 8),
    ("Ramadan", 9), ("Shawwal", 10), ("Dhul-Qadah", 11), ("Dhul-Hijjah", 12),
)
MONTH_NUMBER = dict(MONTHS)

# The days Egyptians plan around: (label, hijri month, hijri day).
KEY_DAYS = (
    ("Ramadan starts", 9, 1),
    ("Eid al-Fitr", 10, 1),
    ("Eid al-Adha", 12, 10),
    ("Islamic new year", 1, 1),
    ("Mawlid", 3, 12),
)


def get_json(url):
    request = urllib.request.Request(url, headers={"User-Agent": "egypt-ramadan/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def hijri_to_gregorian(day, month, year):
    """One Hijri date as a datetime.date, through the API's conversion."""
    url = "%s/hToG/%02d-%02d-%d" % (API, day, month, year)
    payload = get_json(url)
    if payload.get("code") != 200:
        raise SystemExit("the Aladhan API answered %s for %s" % (payload.get("status"), url))
    return parse_gregorian(payload["data"]["gregorian"]["date"])


def parse_gregorian(text):
    """The API writes dates as DD-MM-YYYY."""
    day, month, year = (int(part) for part in text.split("-"))
    return datetime.date(year, month, day)


def gregorian_to_hijri(date):
    url = "%s/gToH/%02d-%02d-%d" % (API, date.day, date.month, date.year)
    payload = get_json(url)
    if payload.get("code") != 200:
        raise SystemExit("the Aladhan API answered %s for %s" % (payload.get("status"), url))
    hijri = payload["data"]["hijri"]
    return int(hijri["day"]), int(hijri["month"]["number"]), int(hijri["year"])


def key_dates(year):
    """The dates of the year that fall inside this Gregorian year, oldest first."""
    first = gregorian_to_hijri(datetime.date(year, 1, 1))[2]
    last = gregorian_to_hijri(datetime.date(year, 12, 31))[2]

    found = []
    for hijri_year in range(first, last + 1):
        for label, month, day in KEY_DAYS:
            when = hijri_to_gregorian(day, month, hijri_year)
            if when.year == year:
                found.append((when, label, day, month, hijri_year))
    found.sort()
    return found


def calendar(year, month, latitude, longitude):
    query = urllib.parse.urlencode({"latitude": str(latitude), "longitude": str(longitude),
                                    "method": METHOD})
    return get_json("%s/calendar/%d/%d?%s" % (API, year, month, query))["data"]


def prayer_minutes(text):
    """'04:55 (EET)' -> 4 * 60 + 55."""
    clock = text.split(" ")[0]
    hours, minutes = clock.split(":")
    return int(hours) * 60 + int(minutes)


def fast_length(day):
    """Minutes between Fajr and Maghrib on one calendar day."""
    return prayer_minutes(day["timings"]["Maghrib"]) - prayer_minutes(day["timings"]["Fajr"])


def ramadan_days(year, latitude, longitude):
    """Every day of Ramadan that falls in this Gregorian year, with its fast length."""
    starts = [entry for entry in key_dates(year) if entry[1] == "Ramadan starts"]
    if not starts:
        return []
    start = starts[0][0]
    after = (start.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)

    payloads = [calendar(when[0], when[1], latitude, longitude)
                for when in ((start.year, start.month), (after.year, after.month))]
    return days_from_calendars(payloads)


def days_from_calendars(payloads):
    """The Ramadan days inside a list of calendar months, with their fast lengths."""
    days = []
    for payload in payloads:
        for day in payload:
            hijri = day["date"]["hijri"]
            if int(hijri["month"]["number"]) != MONTH_NUMBER["Ramadan"]:
                continue
            days.append({
                "date": parse_gregorian(day["date"]["gregorian"]["date"]),
                "fajr": day["timings"]["Fajr"].split(" ")[0],
                "maghrib": day["timings"]["Maghrib"].split(" ")[0],
                "minutes": fast_length(day),
            })
    days.sort(key=lambda entry: entry["date"])
    return days


def format_minutes(minutes):
    return "%d h %02d" % (minutes // 60, minutes % 60)


def describe_key_dates(year, dates):
    lines = [str(year)]
    if not dates:
        lines.append("  no key date falls in this year")
        return "\n".join(lines)
    for when, label, day, month, hijri_year in dates:
        lines.append("  %-17s %s  (%d %s %d)" % (label, when.strftime("%d %b %Y"),
                                                 day, MONTHS[month - 1][0], hijri_year))
    lines.append("  calculated calendar: Egypt announces each month by sighting,")
    lines.append("  so the announced first day can be one day either side.")
    return "\n".join(lines)


def describe_fast(days):
    if not days:
        return "  no Ramadan day falls in this year"
    longest = max(days, key=lambda entry: entry["minutes"])
    shortest = min(days, key=lambda entry: entry["minutes"])
    lines = ["  %d fasting days, %s to %s" % (len(days), days[0]["date"].strftime("%d %b"),
                                              days[-1]["date"].strftime("%d %b %Y"))]
    lines.append("  longest  %s  %s  (Fajr %s, Maghrib %s)"
                 % (longest["date"].strftime("%d %b"), format_minutes(longest["minutes"]),
                    longest["fajr"], longest["maghrib"]))
    lines.append("  shortest %s  %s  (Fajr %s, Maghrib %s)"
                 % (shortest["date"].strftime("%d %b"), format_minutes(shortest["minutes"]),
                    shortest["fajr"], shortest["maghrib"]))
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Ramadan and Eid dates, and how long the fast is.")
    parser.add_argument("year", nargs="?", type=int, default=datetime.date.today().year)
    parser.add_argument("--fast-length", action="store_true",
                        help="every Ramadan day in Cairo, with the length of the fast")
    parser.add_argument("--latitude", default=str(CAIRO[0]))
    parser.add_argument("--longitude", default=str(CAIRO[1]))
    args = parser.parse_args(argv)

    dates = key_dates(args.year)
    print(describe_key_dates(args.year, dates))

    if args.fast_length:
        days = ramadan_days(args.year, Decimal(args.latitude), Decimal(args.longitude))
        print(describe_fast(days))
        for entry in days:
            print("  %s  Fajr %s  Maghrib %s  %s"
                  % (entry["date"].strftime("%d %b"), entry["fajr"], entry["maghrib"],
                     format_minutes(entry["minutes"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
