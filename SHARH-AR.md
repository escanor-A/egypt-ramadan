# شرح `egypt-ramadan` سطر بسطر

ملف واحد `ramadan.py`، بايثون عادي من غير أي package خارجي. الإنترنت مطلوب للتشغيل (بيجيب البيانات من Aladhan API)، لكن الاختبارات بتشتغل من غير إنترنت.

## الفكرة قبل الكود

رمضان بيتقدم حوالي حداشر يوم كل سنة، فمحدش فاكر تاريخه من السنة اللي فاتت، والعيدين بيمشوا معاه. واللي بيخطط (شغل، امتحانات، فرح، تسليم، أجازة) محتاج تلات حاجات: أول يوم، يوم العيد، وطول الصيام، لأن صيام فبراير أقصر من صيام أغسطس بأكتر من نص ساعة.

## الثوابت

```python
API = "https://api.aladhan.com/v1"
CAIRO = (Decimal("30.0444"), Decimal("31.2357"))
METHOD = 5  # Egyptian General Authority of Survey
```

- `API` هو العنوان الأساسي، فلو اتغير بيتغير في مكان واحد.
- `METHOD = 5` هو رقم طريقة الحساب المصرية عند Aladhan. الرقم ده هو اللي بيخلي مواقيت الصلاة قريبة من الجداول المصرية.
- إحداثيات القاهرة كـ `Decimal` مش `float`، عشان تتبعت في الـ URL زي ما هي.

```python
MONTHS = (("Muharram", 1), ("Safar", 2), ..., ("Dhul-Hijjah", 12))
MONTH_NUMBER = dict(MONTHS)
```

- الشهور الهجرية بترتيبها، والـ `dict` بتتحول من الاسم للرقم في سطر واحد. الشهور بتتحول لرقم لأن الـ API بيرجع الرقم جوه `month.number`.

```python
KEY_DAYS = (
    ("Ramadan starts", 9, 1),
    ("Eid al-Fitr", 10, 1),
    ("Eid al-Adha", 12, 10),
    ("Islamic new year", 1, 1),
    ("Mawlid", 3, 12),
)
```

- الخمس تواريخ اللي المصريين بيخططوا حواليها، كل واحد (الاسم، الشهر الهجري، اليوم). الأيام دي ثابتة في التقويم الهجري، اللي بيتغير هو مقابلها الميلادي.

## `get_json`

```python
def get_json(url):
    request = urllib.request.Request(url, headers={"User-Agent": "egypt-ramadan/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))
```

- `urllib.request` من الـ standard library، مفيش `requests`.
- `User-Agent` مكتوب بالاسم، لأن بعض الـ APIs بترفض الطلبات من غير اسم.
- `timeout=30` عشان الأداة متعلّقش لو الشبكة بطيئة، و`with` بتقفل الاتصال لوحدها.

## `hijri_to_gregorian` و`gregorian_to_hijri`

```python
    url = "%s/hToG/%02d-%02d-%d" % (API, day, month, year)
    payload = get_json(url)
    if payload.get("code") != 200:
        raise SystemExit("the Aladhan API answered %s for %s" % (payload.get("status"), url))
```

- الـ endpoint `/hToG/DD-MM-YYYY` بيحوّل من هجري لميلادي، و`/gToH/` العكس.
- فحص `code` قبل قراءة البيانات: الـ API بيرجع 200 في الحالة الناجحة، ولو رجع حاجة تانية بنوقف برسالة فيها الحالة والـ URL، بدل ما نقرا `data` مش موجودة ونطلع exception غامض.
- `%02d` بتضمن يوم وشهر برقمين، لأن الـ API بيفهم `1-9-1448` و`01-09-1448` بشكل مختلف.

```python
def parse_gregorian(text):
    day, month, year = (int(part) for part in text.split("-"))
    return datetime.date(year, month, day)
```

- الـ API بيكتب التاريخ `DD-MM-YYYY` (مش ISO). التحويل هنا في دالة واحدة، فلو الـ API غير الشكل بيتصلح في مكان واحد.
- `datetime.date` بتتحقق من صحة التاريخ بنفسها (مفيش 31 فبراير).

## `key_dates` — الخمس تواريخ في سنة ميلادية

```python
    first = gregorian_to_hijri(datetime.date(year, 1, 1))[2]
    last = gregorian_to_hijri(datetime.date(year, 12, 31))[2]
```

- أول حاجة: السنة الهجرية اللي فيها 1 يناير، واللي فيها 31 ديسمبر. السنة الميلادية بتلمس سنة هجرية أو اتنين (أحياناً تلاتة لو قصيرة).
- `[2]` بتاخد السنة من النتيجة (يوم، شهر، سنة).

```python
    for hijri_year in range(first, last + 1):
        for label, month, day in KEY_DAYS:
            when = hijri_to_gregorian(day, month, hijri_year)
            if when.year == year:
                found.append((when, label, day, month, hijri_year))
```

- بنجرب كل تاريخ في كل سنة هجرية ممكنة، ونحتفظ باللي مقابلها الميلادي جوه السنة المطلوبة. `if when.year == year` هي الفلتر اللي بيمنع دخول تاريخ من سنة تانية.

```python
    found.sort()
    return found
```

- الترتيب على الـ tuple بيبدأ بالتاريخ، فالناتج بيرجع من الأقدم للأحدث.

## `calendar` — مواقيت شهر كامل

```python
    query = urllib.parse.urlencode({"latitude": str(latitude), "longitude": str(longitude),
                                    "method": METHOD})
    return get_json("%s/calendar/%d/%d?%s" % (API, year, month, query))["data"]
```

- `urlencode` بتبني الـ query string وتعمل encode صح، بدل ما نجمع نصوص بإيدنا.
- `["data"]` بترجع الليست بس؛ الباقي (`code`, `status`) مش محتاجينه هنا.

## `prayer_minutes` و`fast_length`

```python
def prayer_minutes(text):
    clock = text.split(" ")[0]
    hours, minutes = clock.split(":")
    return int(hours) * 60 + int(minutes)
```

- الـ API بيرجع الوقت زي `"04:55 (EET)"`. `split(" ")[0]` بتاخد الوقت وبتسيب المنطقة الزمنية.
- التحويل لدقائق من نص الليل بيسهل الطرح، ومن غير مشاكل في التحويل بين نصين.

```python
def fast_length(day):
    return prayer_minutes(day["timings"]["Maghrib"]) - prayer_minutes(day["timings"]["Fajr"])
```

- الصيام من الفجر للمغرب. الطرح المباشر شغال لأن الاتنين في نفس اليوم ومفيش فجر بعد المغرب.

## `ramadan_days` — أيام رمضان وطول كل صيام

```python
    starts = [entry for entry in key_dates(year) if entry[1] == "Ramadan starts"]
    if not starts:
        return []
```

- بنعرف أول رمضان من `key_dates` بدل ما نخمن الشهر.
- لو السنة مفيهاش رمضان (بيحصل في سنة قصيرة) بنرجع ليستة فاضية، والطباعة بتقول كده.

```python
    after = (start.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
```

- حساب أول الشهر اللي بعد شهر البداية: بنروح لليوم 28 ونضيف 4 أيام (يعني دخلنا الشهر الجديد) وبعدين `replace(day=1)`. الحيلة دي بتشتغل مع ديسمبر كمان من غير شروط زيادة.

```python
    payloads = [calendar(when[0], when[1], latitude, longitude) for when in ((start.year, start.month), (after.year, after.month))]
```

- طلبين بس، مش اتناشر. رمضان 29 أو 30 يوم، فمستحيل يعدي شهرين.

```python
def days_from_calendars(payloads):
```

- الفصل ده مقصود: الدالة دي بتشتغل على بيانات جاهزة، فبتتقدر تتختبر من غير إنترنت (وبتستخدمها الاختبارات مع الملفات المحفوظة).

## `describe_fast` و`describe_key_dates`

```python
    longest = max(days, key=lambda entry: entry["minutes"])
    shortest = min(days, key=lambda entry: entry["minutes"])
```

- `max` و`min` مع `key` بيقارنوا على الدقائق بس، ويرجعوا السطر كامل، مش الرقم. كده بنطبع اليوم نفسه مش بس طوله.

```python
        lines.append("  %-17s %s  (%d %s %d)" % (label, when.strftime("%d %b %Y"), ...))
```

- `%-17s` بتحاذي الاسم شمال على 17 حرف، فالعمود اللي بعده ثابت مهما اختلف طول الاسم.

## `main`

```python
    parser.add_argument("year", nargs="?", type=int, default=datetime.date.today().year)
```

- السنة اختيارية؛ من غيرها الأداة بتاخد السنة الحالية. `type=int` بيخلي argparse يرفض "abc" لوحده.

```python
    if args.fast_length:
```

- الوضع التاني (`--fast-length`) بيطبع الأيام كلها بعد الخمس تواريخ، فالمستخدم عنده الصورة كاملة في أمر واحد.

## الـ tests

`test_ramadan.py` فيه 15 اختبار **بدون إنترنت**:

- **قراءة**: تحويل التاريخ من `DD-MM-YYYY`، وقراءة الوقت بالمنطقة الزمنية ومن غيرها.
- **حساب الصيام**: يوم واحد، ويوم تاني، وطباعة المدة.
- **شهر محفوظ**: شهرين محفوظين من الـ API (فبراير ومارس 2027) بيتفلتروا: 29 يوم، من 8 فبراير لـ 8 مارس، الأطول 13 ساعة 12، الأقصر 12 ساعة 25، والترتيب تصاعدي.
- **الملخص**: إن النص فيه عدد الأيام والرقمين، وإن سنة مفيهاش تواريخ بتقول كده.

الملفات المحفوظة في `tests/fixtures/` هي ردود حقيقية من الـ API يوم 2026-12-28، مش أرقام مكتوبة بإيد.

## الفقرة اللي تقولها بصوت عالي

> رمضان بيتقدم حداشر يوم كل سنة، فمحدش فاكر تاريخه من السنة اللي فاتت، والعيدين بيمشوا معاه، واللي بيخطط لشغل أو امتحانات محتاج يعرف أول يوم وكام ساعة الصيام. الأداة دي بتجيب الخمس تواريخ المهمة لأي سنة من الـ API وتحوّلها من الهجري للميلادي، وبتطلع كل أيام رمضان بالفجر والمغرب وطول الصيام، والأطول والأقصر. وفيها خيار إنك تحدد مكان غير القاهرة لأن طول الصيام بيتغير بالموقع، وفيه خمسطاشر اختبار بيشتغلوا على بيانات محفوظة من غير إنترنت. وبتقول صريح إن التواريخ دي تقويم محسوب، وإن دار الإفتاء هي اللي بتعلن اليوم الأول بالرؤية، فالفارق ممكن يكون يوم.
