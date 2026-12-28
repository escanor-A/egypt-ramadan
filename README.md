# egypt-ramadan

When Ramadan and the two Eids fall this year, and how long each fast is in Cairo.

```bash
python ramadan.py 2027
```

```
2027
  Ramadan starts    08 Feb 2027  (1 Ramadan 1448)
  Eid al-Fitr       09 Mar 2027  (1 Shawwal 1448)
  Eid al-Adha       16 May 2027  (10 Dhul-Hijjah 1448)
  Islamic new year  06 Jun 2027  (1 Muharram 1449)
  Mawlid            14 Aug 2027  (12 Rabi al-Awwal 1449)
  calculated calendar: Egypt announces each month by sighting,
  so the announced first day can be one day either side.
```

```bash
python ramadan.py 2027 --fast-length
```

```
  29 fasting days, 08 Feb to 08 Mar 2027
  longest  08 Mar  13 h 12  (Fajr 04:47, Maghrib 17:59)
  shortest 08 Feb  12 h 25  (Fajr 05:13, Maghrib 17:38)
  08 Feb  Fajr 05:13  Maghrib 17:38  12 h 25
  ...
```

## The problem

Ramadan moves about eleven days earlier every year, so nobody remembers the date from last year, and the two Eids move with it. Anyone planning around it, whether that is working hours, an exam timetable, a wedding, a delivery schedule or simply when to book leave, needs three things: the first day, the day of the Eid, and how long the fast actually is, because the fast in February is more than half an hour shorter than the fast in August.

## What it does

- Prints the five dates Egyptians plan around for a given year: the start of Ramadan, Eid al-Fitr, Eid al-Adha, the Islamic new year and the Mawlid, each with its Hijri date.
- With `--fast-length`, prints every day of Ramadan with its Fajr, its Maghrib and the length of the fast, plus the longest and the shortest day.
- Takes `--latitude` and `--longitude` if you are not in Cairo. The prayer times, and so the fast length, change with the place.

## Where the numbers come from

Everything comes from the Aladhan API, `https://aladhan.com/prayer-times-api`, read on 2026-12-28:

- `https://api.aladhan.com/v1/hToG/DD-MM-YYYY` turns a Hijri date into a Gregorian one, and `/gToH/` does the reverse. The five key dates are converted this way, so no date is typed into the code by hand.
- `https://api.aladhan.com/v1/calendar/YYYY/M` returns the prayer times of a whole month. The fast is Fajr to Maghrib, and the method used is `method=5`, the Egyptian General Authority of Survey, which is the calculation Egyptian prayer timetables use.

The Islamic dates are therefore a **calculated calendar** (the API reports its method as HJCoSA), not the announcement of Dar al-Ifta al-Misriyyah, which confirms the start of each month by sighting the crescent. In practice the Egyptian first day can be one day before or after what this tool prints. Treat the output as the plan and the announcement as the decision. The tool says this on its own output too, in the README and in the Arabic explanation.

## What it does not do

- It does not announce anything, and it is not an authority on when Ramadan starts in Egypt.
- It does not print prayer times for a whole year, or the prayer times of the five daily prayers for their own sake; it uses them only to measure the fast.
- It does not give the official holiday calendar: which days are public holidays is a cabinet decision, not an astronomical one.
- The tests do not call the API. They run on two saved months (`tests/fixtures/`), so they work with no network.

## Files

- `ramadan.py` - the tool, standard library only.
- `test_ramadan.py` - 15 tests, offline.
- `tests/fixtures/` - two saved Aladhan months and one saved Hijri conversion, captured on 2026-12-28.

## Run the tests

```bash
python -m unittest -q test_ramadan
```
