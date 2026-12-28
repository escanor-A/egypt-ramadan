import datetime
import json
import os
import unittest

import ramadan

HERE = os.path.dirname(os.path.abspath(__file__))


def fixture(name):
    with open(os.path.join(HERE, "tests", "fixtures", name), encoding="utf-8") as handle:
        return json.load(handle)


class ReadingTheApi(unittest.TestCase):
    def test_a_gregorian_date(self):
        self.assertEqual(ramadan.parse_gregorian("24-06-2026"), datetime.date(2026, 6, 24))

    def test_a_prayer_time_with_a_zone(self):
        self.assertEqual(ramadan.prayer_minutes("04:55 (EET)"), 4 * 60 + 55)

    def test_a_prayer_time_without_a_zone(self):
        self.assertEqual(ramadan.prayer_minutes("17:38"), 17 * 60 + 38)

    def test_the_fixture_says_ramadan_starts_on_the_eighth_of_february(self):
        saved = fixture("htog-01-09-1448.json")["data"]
        self.assertEqual(saved["hijri"]["day"], "1")
        self.assertEqual(saved["hijri"]["month"]["number"], 9)
        self.assertEqual(ramadan.parse_gregorian(saved["gregorian"]["date"]),
                         datetime.date(2027, 2, 8))


class TheFastLength(unittest.TestCase):
    def test_one_day(self):
        day = {"timings": {"Fajr": "05:13 (EET)", "Maghrib": "17:38 (EET)"}}
        self.assertEqual(ramadan.fast_length(day), 12 * 60 + 25)

    def test_a_fast_that_crosses_noon_only(self):
        day = {"timings": {"Fajr": "04:47", "Maghrib": "17:59"}}
        self.assertEqual(ramadan.fast_length(day), 13 * 60 + 12)

    def test_reading_it_back(self):
        self.assertEqual(ramadan.format_minutes(792), "13 h 12")
        self.assertEqual(ramadan.format_minutes(745), "12 h 25")


class TheSavedMonth(unittest.TestCase):
    """Two saved Aladhan months, so the parsing is tested without the network."""

    def setUp(self):
        self.payloads = [fixture("calendar-2027-02.json")["data"],
                         fixture("calendar-2027-03.json")["data"]]
        self.days = ramadan.days_from_calendars(self.payloads)

    def test_ramadan_1448_has_29_days(self):
        self.assertEqual(len(self.days), 29)

    def test_it_runs_from_the_eighth_of_february(self):
        self.assertEqual(self.days[0]["date"], datetime.date(2027, 2, 8))
        self.assertEqual(self.days[-1]["date"], datetime.date(2027, 3, 8))

    def test_every_day_has_a_fajr_and_a_maghrib(self):
        for day in self.days:
            self.assertRegex(day["fajr"], r"^\d\d:\d\d$")
            self.assertRegex(day["maghrib"], r"^\d\d:\d\d$")
            self.assertTrue(12 * 60 < day["minutes"] < 14 * 60, day)

    def test_the_longest_and_the_shortest(self):
        self.assertEqual(max(day["minutes"] for day in self.days), 792)
        self.assertEqual(min(day["minutes"] for day in self.days), 745)

    def test_the_days_are_in_order(self):
        dates = [day["date"] for day in self.days]
        self.assertEqual(dates, sorted(dates))

    def test_the_summary_names_both_ends(self):
        text = ramadan.describe_fast(self.days)
        self.assertIn("29 fasting days", text)
        self.assertIn("13 h 12", text)
        self.assertIn("12 h 25", text)


class TheSummary(unittest.TestCase):
    def test_the_key_dates_of_2027(self):
        dates = [
            (datetime.date(2027, 2, 8), "Ramadan starts", 1, 9, 1448),
            (datetime.date(2027, 3, 9), "Eid al-Fitr", 1, 10, 1448),
            (datetime.date(2027, 5, 16), "Eid al-Adha", 10, 12, 1448),
        ]
        text = ramadan.describe_key_dates(2027, dates)
        self.assertIn("2027", text)
        self.assertIn("Ramadan starts", text)
        self.assertIn("08 Feb 2027", text)
        self.assertIn("1 Ramadan 1448", text)

    def test_a_year_with_nothing_says_so(self):
        self.assertIn("no key date", ramadan.describe_key_dates(2027, []))


if __name__ == "__main__":
    unittest.main()
