"""Batch: Mon Dec 21 - Sun Dec 27, 2026. 14 notes, 2 per day (midday + evening).

Follows VOICE.md including the Dec 6 rules: four detailed county maps (ACS 5-year and Zillow, counties
compared only with counties), no DC-vs-state comparisons, no Aziz reshares, comparisons on the same
definitions. Three Rattner reshares. Christmas week hooks: toy prices, grocery prices, coffee.
"""
import json
import random
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import geopandas as gpd
import pandas as pd

from aiq_notes import charts as C
from aiq_notes.acs import load_county
from aiq_notes.fred import series as S
from aiq_notes.schedule import pick_time

BATCH = "2026-12-21"
START = date(2026, 12, 21)
OUT = ROOT / "charts" / BATCH
OUT.mkdir(parents=True, exist_ok=True)
EXT = ROOT / "data" / "ext"
P = lambda n: str(OUT / f"{n}.png")
BLUE, RED, GREY = C.BLUE, C.RED, C.GREY
ACS5 = "U.S. Census Bureau, American Community Survey 2020-2024 5-year estimates"
K = {}


def _x(s):
    return [d.year + (d.month - 1) / 12 for d in s.index]


def _num(d, c):
    return pd.to_numeric(d[c], errors="coerce").where(lambda v: v >= 0)


def _counties(s):
    c = s.drop(0, errors="ignore")
    return c[(c.index < 72000)].dropna()


# ---------- county maps ----------
def map_income():
    c = _counties(_num(load_county("b19013", 2024), "B19013_E001"))
    K.update(inc_sc=c.loc[6085], inc_ow=c.loc[21189], inc_low=int((c < 50000).sum()))
    return C.county_map(P("county_median_income"), "Median household income, county by county",
                        "Median household income, 2020-2024 (in 2024 dollars)", c.to_dict(), f"{ACS5} (Table B19013)",
                        bins=[50000, 65000, 80000, 100000],
                        labels=["Under $50K", "$50-65K", "$65-80K", "$80-100K", "$100K+"],
                        callouts=[("Santa Clara, CA: $164K", 6085, -3.5e5, -3.5e5),
                                  ("Owsley, KY: $22K", 21189, 5.5e5, -4.5e5)])


def map_child_poverty():
    d = load_county("b17020", 2024)
    kids = sum(_num(d, f"B17020_E00{i}") for i in (3, 4, 5))
    allk = kids + sum(_num(d, f"B17020_E0{i}") for i in (11, 12, 13))
    c = _counties(kids / allk * 100)
    K.update(cp_mck=c.loc[35031], cp_dou=c.loc[8035], cp_hi=int((c > 30).sum()), cp_us=float((kids / allk * 100).loc[0]))
    return C.county_map(P("county_child_poverty"), "Where children grow up in poverty",
                        "Share of children under 18 living below the poverty line, 2020-2024", c.to_dict(),
                        f"{ACS5} (Table B17020)", bins=[8, 14, 20, 30],
                        labels=["Under 8%", "8-14%", "14-20%", "20-30%", "30%+"],
                        colors=["#1d81a2", "#7fb7cc", "#e8e8e8", "#e99a8f", "#c71e1d"],
                        callouts=[("McKinley, NM: 43%", 35031, -2.5e5, -4.0e5),
                                  ("Douglas, CO: 3%", 8035, 4.5e5, 3.5e5)])


def map_rent():
    c = _counties(_num(load_county("b25064", 2024), "B25064_E001"))
    K.update(rent_sm=c.loc[6081], rent_low=int((c < 800).sum()), rent_n=len(c))
    return C.county_map(P("county_median_rent"), "What rent costs, county by county",
                        "Median gross rent (rent plus utilities), 2020-2024", c.to_dict(), f"{ACS5} (Table B25064)",
                        bins=[800, 1000, 1300, 1700], labels=["Under $800", "$800-1,000", "$1,000-1,300", "$1,300-1,700", "$1,700+"],
                        colors=["#1d81a2", "#7fb7cc", "#e8e8e8", "#e99a8f", "#c71e1d"],
                        callouts=[("San Mateo, CA: $2,922", 6081, -3.5e5, -3.5e5)])


def map_home_values():
    z = pd.read_csv(EXT / "County_zhvi.csv")
    z["fips"] = z.StateCodeFIPS * 1000 + z.MunicipalCodeFIPS
    col = [c for c in z.columns if c[:2] == "20"][-1]
    v = z.set_index("fips")[col].dropna()
    K.update(hv_low=int((v < 150000).sum()), hv_n=len(v), hv_mcd=v.loc[54047], hv_nan=v.loc[25019])
    return C.county_map(P("county_home_values"), "What a typical home is worth, county by county",
                        "Zillow Home Value Index, typical home, October 2026", v.to_dict(),
                        "Zillow Home Value Index (ZHVI), all homes, mid-tier, October 2026",
                        bins=[150000, 250000, 400000, 700000],
                        labels=["Under $150K", "$150-250K", "$250-400K", "$400-700K", "$700K+"],
                        colors=["#1d81a2", "#7fb7cc", "#e8e8e8", "#e99a8f", "#c71e1d"],
                        note="Grey: no Zillow estimate",
                        callouts=[("McDowell, WV: $43K", 54047, 5.5e5, -4.0e5)])


# ---------- other charts ----------
def top1_vs_middle():
    t, m = S("WFRBST01134", refresh=True), S("WFRBSN40188", refresh=True)
    K.update(t1=t.iloc[-1], t1_89=t.iloc[0], m40=m.iloc[-1], m40_89=m.iloc[0], dfa_q=f"Q{(t.index[-1].month - 1) // 3 + 1} {t.index[-1].year}")
    cross = t[t > m].index
    K["cross"] = cross[0].year if len(cross) else None
    return C.lines(P("top1_vs_middle40_wealth"), "The top 1% now hold more wealth than the middle 40%",
                   "Share of total household net worth", [
                       dict(x=_x(t), y=list(t.values), color=RED, label="Top 1%"),
                       dict(x=_x(m), y=list(m.values), color=BLUE, label="50th-90th\npercentiles", label_dy=-1.2)],
                   f"Federal Reserve, Distributional Financial Accounts via FRED (WFRBST01134, WFRBSN40188), through {K['dfa_q']}",
                   yfmt="{:.0f}%", xfmt="{:.0f}", ylim=(15, 40), label_fmt="{:.1f}%")


def groceries():
    items = [("Beef", "APU0000703112"), ("Eggs", "APU0000708111"), ("Bread", "APU0000702111"),
             ("Chicken", "APU0000FF1101"), ("Milk", "APU0000709112")]
    rows = []
    for lab, sid in items:
        s = S(sid)
        rows.append((lab, (s.iloc[-1] / s["2020-01-01"] - 1) * 100))
    cpi = S("CPIAUCSL")
    rows.append(("All prices", (cpi.iloc[-1] / cpi["2020-01-01"] - 1) * 100))
    K.update(gro={l: v for l, v in rows}, cpi_yoy=(cpi.iloc[-1] / cpi.iloc[-13] - 1) * 100)
    return C.hbars(P("grocery_prices_since_2020"), "Beef prices have outrun everything else at the store",
                   "Change in average U.S. retail price since January 2020, through October 2026",
                   [r[0] for r in rows], [r[1] for r in rows],
                   "U.S. Bureau of Labor Statistics average price data via FRED (APU series) and CPI-U (CPIAUCSL). Not adjusted for inflation",
                   highlight=(0,), grey=(len(rows) - 1,), fmt="+{:.0f}%", xlim=(0, 90))


def coffee_stat():
    s = S("APU0000717311")
    K.update(cof=s.iloc[-1], cof20=s["2020-01-01"])
    return C.big_stat(P("stat_coffee_price"), f"${s.iloc[-1]:.2f}", "Average price of a pound of ground coffee",
                      f"In January 2020 it was ${s['2020-01-01']:.2f}.",
                      "U.S. Bureau of Labor Statistics average price data via FRED (APU0000717311), October 2026",
                      kicker="Prices")


def price_to_income():
    z = pd.read_csv(EXT / "Metro_zhvi.csv")
    us = z[z.RegionName == "United States"].iloc[0]
    cols = [c for c in z.columns if c[:2] == "20"]
    yr = lambda y: us[[c for c in cols if c.startswith(str(y))]].astype(float).mean()
    inc = S("MEHOINUSA646N")
    r_now, r_00 = yr(2025) / inc["2025-01-01"], yr(2000) / inc["2000-01-01"]
    K.update(pti=r_now, pti00=r_00)
    return C.big_stat(P("stat_price_to_income"), f"{r_now:.1f}x", "Typical home value, in years of household income",
                      f"In 2000 it was {r_00:.1f}x.",
                      "Zillow Home Value Index (annual average) and Census median household income (MEHOINUSA646N), 2025 vs. 2000",
                      kicker="Housing")


def toys():
    t = S("CUSR0000SERE01")
    y = ((t / t.shift(12) - 1) * 100).dropna()
    y = y[y.index >= "1995-01-01"]
    prior = y[(y >= y.iloc[-1]) & (y.index < y.index[-1])]
    full = ((t / t.shift(12) - 1) * 100).dropna()
    K.update(toy=y.iloc[-1], toy_since=full[(full >= y.iloc[-1]) & (full.index < full.index[-1])].index[-1].year)
    return C.lines(P("toy_prices"), "Toy prices are rising at the fastest pace since 1981",
                   "Consumer price index for toys, change from a year earlier",
                   [dict(x=_x(y), y=list(y.values), color=RED)],
                   "U.S. Bureau of Labor Statistics via FRED (CUSR0000SERE01), through October 2026",
                   end_labels=False, yfmt="{:+.0f}%", xfmt="{:.0f}", ylim=(-12, 12),
                   notes=[dict(text=f"Oct 2026: +{y.iloc[-1]:.1f}%", xy=(_x(y)[-1], y.iloc[-1]), xytext=(_x(y)[-1] - 8, 10.5),
                               color=RED, bold=True)])


def wage_quartiles():
    lo, hi = S("FRBATLWGT12MMUMHWGWD1WP"), S("FRBATLWGT12MMUMHWGWD76WP")
    lo, hi = lo[lo.index >= "2015-01-01"], hi[hi.index >= "2015-01-01"]
    K.update(wlo=lo.iloc[-1], whi=hi.iloc[-1], wlo22=lo["2022"].max(), whi22=hi["2022"].max())
    return C.lines(P("wage_growth_low_vs_high"), "The lowest-paid workers are no longer getting the biggest raises",
                   "Median hourly wage growth from a year earlier, 12-month average, by wage level", [
                       dict(x=_x(lo), y=list(lo.values), color=RED, label="Lowest-paid 25%"),
                       dict(x=_x(hi), y=list(hi.values), color=BLUE, label="Highest-paid 25%", label_dy=0.35)],
                   "Federal Reserve Bank of Atlanta Wage Growth Tracker via FRED, through September 2026",
                   yfmt="{:.0f}%", xfmt="{:.0f}", ylim=(0, 8), label_fmt="{:.1f}%")


def switchers():
    a, b = S("FRBATLWGT12MMUMHWGJSW"), S("FRBATLWGT12MMUMHWGJST")
    a, b = a[a.index >= "2015-01-01"], b[b.index >= "2015-01-01"]
    x = (a - b).dropna()
    K.update(sw=a.iloc[-1], st=b.iloc[-1], prem=x.iloc[-1], prem_pk=x.max())
    return C.lines(P("job_switcher_raises"), "Switching jobs doesn't pay like it did in 2022",
                   "Median hourly wage growth from a year earlier, 12-month average", [
                       dict(x=_x(a), y=list(a.values), color=RED, label="Job switchers"),
                       dict(x=_x(b), y=list(b.values), color=BLUE, label="Job stayers", label_dy=-0.3)],
                   "Federal Reserve Bank of Atlanta Wage Growth Tracker via FRED, through September 2026",
                   yfmt="{:.0f}%", xfmt="{:.0f}", ylim=(0, 9), label_fmt="{:.1f}%")


def build():
    return dict(top1=top1_vs_middle(), health=str(OUT / "reshare_rattner_health_jobs.png"),
                hv=map_home_values(), gro=groceries(), pti=price_to_income(), inc=map_income(),
                toys=toys(), cpov=map_child_poverty(), cof=coffee_stat(), sales=str(OUT / "reshare_rattner_home_sales.png"),
                wq=wage_quartiles(), sw=switchers(), rent=map_rent(), wage=str(OUT / "reshare_rattner_wage_growth.png"))


def notes(ch):
    k, g = K, K.get("gro", {})
    N = []
    add = lambda pillar, chart, text, why, kind: N.append(dict(pillar=pillar, chart=chart, text=text.strip(),
                                                               why_now=why, source_kind=kind))
    # Mon Dec 21
    add("Incomes", ch["top1"], f"""
The top 1% of American households now hold {k['t1']:.1f}% of all the wealth in the country. Everyone between the 50th and 90th percentiles, the 40% of households most people would call the middle class, holds {k['m40']:.1f}%.

In 1989 the middle 40% held {k['m40_89']:.1f}% and the top 1% held {k['t1_89']:.1f}%.""",
        "Fed DFA; wealth-record notes are the top performers.", "new chart: Fed DFA")
    add("Employment", ch["health"], """
Health care has added more than 1 million jobs since January 2025, while the rest of the economy has lost 115,000, in this chart from @[Steve Rattner](1658881). Outside of health care, the economy has fewer jobs today than it did when 2025 began.""",
        "Reshare: Rattner (Dec 7), 85 likes / 39 restacks.", "reshare: Steve Rattner")
    # Tue Dec 22
    add("Housing", ch["hv"], f"""
The typical home in McDowell County, West Virginia, is worth about ${k['hv_mcd'] / 1000:,.0f},000, per Zillow. In {k['hv_low']} counties, the typical home is worth less than $150,000, while along the coasts it's often more than $700,000.

I like this map because the national median home value hides how different the housing market looks from one county to the next.""",
        "County map; Zillow October 2026.", "map: Zillow counties")
    add("Incomes", ch["gro"], f"""
The average price of a pound of ground beef is up {g['Beef']:.0f}% since January 2020, and eggs are up {g['Eggs']:.0f}%, while overall prices are up {g['All prices']:.0f}% over the same period. A lot of families are going to notice that at the store this week as they shop for holiday dinners.""",
        "BLS average prices October 2026; holiday grocery week.", "new chart: BLS average prices")
    # Wed Dec 23
    add("Housing", ch["pti"], f"""
A typical home in America now costs about {k['pti']:.1f} years of the typical household's income. In 2000 it cost {k['pti00']:.1f} years.""",
        "Zillow + Census income; same measures in both years; single-number housing stats score well.", "big stat: Zillow + Census")
    add("Incomes", ch["inc"], f"""
The median household in Santa Clara County, California, earns ${k['inc_sc']:,.0f} a year. In Owsley County, Kentucky, it's ${k['inc_ow']:,.0f}, and {k['inc_low']} counties have a median household income under $50,000.

The national median of about $80,000 doesn't describe life in most of the counties on this map.""",
        "County map; ACS 5-year.", "map: ACS 5-year counties")
    # Thu Dec 24
    add("Incomes", ch["toys"], f"""
Toy prices are up {k['toy']:.1f}% from a year ago, the fastest increase since {k['toy_since']}. Most toys sold in America are imported, which makes them especially exposed to tariffs, and parents are seeing it right in the middle of holiday shopping.""",
        "CPI toys October 2026; Christmas Eve.", "new chart: BLS CPI")
    add("Mobility", ch["cpov"], f"""
In McKinley County, New Mexico, {k['cp_mck']:.0f}% of children are growing up below the poverty line. In Douglas County, Colorado, it's {k['cp_dou']:.0f}%.

Across {k['cp_hi']} counties, more than 3 in 10 kids live in poverty, and I'm thinking about those families a lot this Christmas Eve.""",
        "County map; ACS 5-year; Christmas Eve.", "map: ACS 5-year counties")
    # Fri Dec 25
    add("Incomes", ch["cof"], f"""
Merry Christmas. If the coffee this morning felt expensive, the average pound of ground coffee now costs ${k['cof']:.2f}, up from ${k['cof20']:.2f} in January 2020.""",
        "BLS average price October 2026; light Christmas note.", "big stat: BLS")
    add("Housing", ch["sales"], """
Home sales in November fell to their lowest level since 2010, in this chart from @[Steve Rattner](1658881). With mortgage rates above 7%, a lot of owners who locked in a low rate a few years ago aren't selling, and first-time buyers are left competing for very few homes.""",
        "Reshare: Rattner (Dec 9); single-number housing notes perform.", "reshare: Steve Rattner")
    # Sat Dec 26
    add("Employment", ch["wq"], f"""
In 2022, the lowest-paid quarter of American workers got bigger raises than anyone else, with wage growth near {k['wlo22']:.0f}%. Today their raises are running at {k['wlo']:.1f}%, below the {k['whi']:.1f}% for the highest-paid quarter.""",
        "Atlanta Fed Wage Growth Tracker; owners-vs-workers theme.", "new chart: Atlanta Fed")
    add("Employment", ch["sw"], f"""
Workers who switch jobs are getting raises of about {k['sw']:.1f}%, compared with {k['st']:.1f}% for people who stay put. In 2022 the gap was more than {k['prem_pk']:.0f} percentage points.

The extra bump from changing jobs has mostly disappeared, which is one more sign the job market has cooled for workers.""",
        "Atlanta Fed Wage Growth Tracker; labor market softening.", "new chart: Atlanta Fed")
    # Sun Dec 27
    add("Housing", ch["rent"], f"""
The median rent in San Mateo County, California, is ${k['rent_sm']:,.0f} a month, including utilities. In {k['rent_low']:,} counties, it's under $800.""",
        "County map; ACS 5-year; rent is Jeremy's strongest topic.", "map: ACS 5-year counties")
    add("Employment", ch["wage"], f"""
Wage growth has slowed to 3%, the weakest since 2021, in this chart from @[Steve Rattner](1658881). Prices are up {k['cpi_yoy']:.1f}% over the past year, so for a lot of workers, a 3% raise means falling a little further behind going into the new year.""",
        "Reshare: Rattner (Dec 8), 54 likes / 31 restacks; closes a week on prices and pay.", "reshare: Steve Rattner")
    return N


X_TEXT = {
    "20261222-2": "The typical home in McDowell County, West Virginia, is worth about $43,000, per Zillow. In 556 counties, the typical home is worth less than $150,000, while along the coasts it's often more than $700,000.\n\nThe national median hides how different each county looks.",
}


def main():
    ch = build()
    items = notes(ch)
    assert len(items) == 14, len(items)
    rng = random.Random(BATCH)
    cal = []
    for i, it in enumerate(items):
        day = START + timedelta(days=i // 2)
        block = (["midday", "evening"] if day.weekday() >= 5 else ["midday", "afternoon"])[i % 2]
        t = pick_time(day, block, rng)
        cal.append(dict(id=f"{t:%Y%m%d}-{i % 2 + 2}", scheduled_et=t.isoformat(), day=f"{t:%a %b %-d}",
                        time_et=f"{t:%-I:%M %p}", block=block, status="Scheduled", pillar=it["pillar"],
                        text=it["text"], chart=str(Path(it["chart"]).relative_to(ROOT)), why_now=it["why_now"],
                        source_kind=it["source_kind"]))
        if cal[-1]["id"] in X_TEXT:
            cal[-1]["x_text"] = X_TEXT[cal[-1]["id"]]
    (ROOT / "calendar" / f"{BATCH}.json").write_text(json.dumps(cal, indent=1))
    print(f"wrote {len(cal)} notes", K)
    for c in cal:
        print(c["id"], c["time_et"], len(c["text"]), "|", c["text"].replace("\n", " / "))


if __name__ == "__main__":
    main()
