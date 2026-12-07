"""Plain-English analysis of ONE forecast, written only from that row's real numbers.

Nothing here is generated text from a model: every sentence is a template that is filled with the product's own
recent sales, discount, festival, stock and weekday figures, and a sentence is only included when it applies.
"""


def fmt(x: float) -> str:
    return f"{x:.1f}" if abs(x) < 10 else f"{x:,.0f}"


def _days(n: int) -> str:
    return f"{n} day" if n == 1 else f"{n} days"


def build_analysis(*, product: str, city: str, d, forecast: float, baseline: float, label: str, dev_pct: float,
                   lower: float | None, upper: float | None, actual: float | None, is_backtest: bool,
                   r: dict, fest_names: dict) -> dict:
    day = f"{d:%A} {d.day} {d:%B}"
    f, b = float(forecast), float(baseline)
    ratio = f / b if b > 0 else 1.0
    expect = "The model expected" if is_backtest else "We expect"
    normal = f"the {fmt(b)} it normally sells on a day like this"
    if label.endswith("SPIKE"):
        how = ("about double" if 1.9 <= ratio <= 2.1 else
               f"about {ratio:.1f} times" if ratio > 2.1 else f"{abs(dev_pct):.0f}% above")
        head = f"{expect} about {fmt(f)} of {product} in {city} on {day}. That is {how} {normal}."
    elif label.endswith("DROP"):
        how = "about half of" if ratio <= 0.55 else f"{abs(dev_pct):.0f}% below"
        head = f"{expect} about {fmt(f)} of {product} in {city} on {day}. That is {how} {normal}."
    else:
        head = f"{expect} about {fmt(f)} of {product} in {city} on {day}, close to {normal}."

    pts = []
    disc, dr7 = float(r["discount_pct"]), float(r["discount_roll_7"])
    if int(r["sale_event_active"]) == 1 and disc >= 5:
        pts.append(f"A store-wide sale is running and this product is {disc:.0f}% off, which normally lifts demand.")
    elif int(r["sale_event_active"]) == 1:
        pts.append("A store-wide sale is running, but this product is not discounted, so it gets little lift from it.")
    elif dr7 - disc >= 8:
        pts.append(f"The recent sale has ended: the discount is back to {disc:.0f}% from an average of {dr7:.0f}% "
                   f"last week, so demand should settle.")
    elif disc >= 10 and disc - dr7 >= 5:
        pts.append(f"It is discounted {disc:.0f}%, deeper than last week's average of {dr7:.0f}%, which lifts demand.")

    fi, fid = float(r["fest_intensity"]), int(r["fest_id"])
    name = fest_names.get(fid)
    if fi >= 0.3 and name:
        dtp = int(round(float(r["fest_days_to_peak"])))
        if dtp > 0:
            pts.append(f"{name} is {_days(dtp)} away and matters in {city}, so festival demand is building.")
        elif dtp == 0:
            pts.append(f"{name} falls on this day, which lifts demand in {city}.")
        else:
            pts.append(f"{name} was {_days(-dtp)} ago, so festival demand is easing off.")

    cover = float(r["inv_cover_days"]) if r["inv_cover_days"] == r["inv_cover_days"] else None
    if cover is not None and cover < 1:
        pts.append("Stock is almost out (less than a day left), so real sales could come in below the forecast.")
    elif float(r["lag_stockout_1"]) == 1:
        pts.append("It ran out of stock yesterday, which can hold sales back.")

    r7, r28, r56, wd = (float(r[k]) for k in ("roll_mean_7", "roll_mean_28", "roll_mean_56", "wd_mean_4w"))
    if r56 >= 1 and r7 > r56 * 1.2:
        pts.append(f"Sales have picked up: about {fmt(r7)} a day over the last week, against {fmt(r56)} a day over the last eight weeks.")
    elif r56 >= 1 and r7 < r56 * 0.8:
        pts.append(f"Sales have slowed: about {fmt(r7)} a day over the last week, against {fmt(r56)} a day over the last eight weeks.")
    else:
        pts.append(f"Sales have been steady at around {fmt(r7)} a day over the last week.")

    wdn = f"{d:%A}"
    if r28 >= 3 and wd > r28 * 1.12:
        pts.append(f"{wdn}s tend to be stronger for this product: it averaged {fmt(wd)} on the last four {wdn}s, against {fmt(r28)} a day overall.")
    elif r28 >= 3 and wd < r28 * 0.88:
        pts.append(f"{wdn}s tend to be weaker for this product: it averaged {fmt(wd)} on the last four {wdn}s, against {fmt(r28)} a day overall.")

    out = {"headline": head, "points": pts[:4], "range_note": None, "actual_note": None}
    if lower is not None and upper is not None:
        out["range_note"] = (f"Likely range: {fmt(lower)} to {fmt(upper)}. "
                             f"Single days are random, and about 8 in 10 land inside this range.")
    if actual is not None:
        inside = lower is not None and upper is not None and lower - 0.5 <= actual <= upper + 0.5
        miss = (actual - f) / f * 100 if f > 0 else 0
        out["actual_note"] = (f"It actually sold {fmt(actual)}, {abs(miss):.0f}% {'above' if miss >= 0 else 'below'} the "
                              f"forecast and {'inside' if inside else 'outside'} the likely range.")
    return out
