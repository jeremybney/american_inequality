"""Batch: Mon Jan 4 - Sun Jan 10, 2027. 14 notes, 2 per day (midday + evening).

Follows VOICE.md including the Dec 6 rules. Three detailed county maps (overcrowded homes, mobile homes,
adults without a high school diploma), counties compared only with counties. New 2025 ACS 1-year national
tables (earnings by occupation for full-time workers, income by tenure, earnings by disability, income shares by
quintile). Three Rattner reshares, no Aziz. One of Jeremy's own top-performer charts (philanthropy, older than
6 months).
"""
import json
import random
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pandas as pd

from aiq_notes import charts as C
from aiq_notes.acs import load_county, load_state, FIPS
from aiq_notes.fred import series as S
from aiq_notes.schedule import pick_time

BATCH = "2027-01-04"
START = date(2027, 1, 4)
OUT = ROOT / "charts" / BATCH
OUT.mkdir(parents=True, exist_ok=True)
P = lambda n: str(OUT / f"{n}.png")
BLUE, RED, GREY = C.BLUE, C.RED, C.GREY
ACS5 = "U.S. Census Bureau, American Community Survey 2020-2024 5-year estimates"
ACS1 = "U.S. Census Bureau, American Community Survey 2025 1-year estimates"
WARM = ["#1d81a2", "#7fb7cc", "#e8e8e8", "#e99a8f", "#c71e1d"]
K = {}

STATE = {"01": "Alabama", "02": "Alaska", "04": "Arizona", "05": "Arkansas", "06": "California", "08": "Colorado",
         "09": "Connecticut", "10": "Delaware", "12": "Florida", "13": "Georgia", "15": "Hawaii", "16": "Idaho",
         "17": "Illinois", "18": "Indiana", "19": "Iowa", "20": "Kansas", "21": "Kentucky", "22": "Louisiana",
         "23": "Maine", "24": "Maryland", "25": "Massachusetts", "26": "Michigan", "27": "Minnesota",
         "28": "Mississippi", "29": "Missouri", "30": "Montana", "31": "Nebraska", "32": "Nevada",
         "33": "New Hampshire", "34": "New Jersey", "35": "New Mexico", "36": "New York", "37": "North Carolina",
         "38": "North Dakota", "39": "Ohio", "40": "Oklahoma", "41": "Oregon", "42": "Pennsylvania",
         "44": "Rhode Island", "45": "South Carolina", "46": "South Dakota", "47": "Tennessee", "48": "Texas",
         "49": "Utah", "50": "Vermont", "51": "Virginia", "53": "Washington", "54": "West Virginia",
         "55": "Wisconsin", "56": "Wyoming"}


def _x(s):
    return [d.year + (d.month - 1) / 12 for d in s.index]


def _num(d, c):
    return pd.to_numeric(d[c], errors="coerce").where(lambda v: v >= 0)


def _counties(s):
    c = s.drop(0, errors="ignore")
    return c[(c.index < 72000)].dropna()


def cname(f, short=False):
    g = C._counties()
    r = g[g.fips == f].iloc[0]
    return f"{r.NAME}, {FIPS[r.STATEFP]}" if short else f"{r.NAMELSAD}, {STATE[r.STATEFP]}"


HH = _num(load_county("b25014", 2024), "B25014_E001")
BIG = set(HH[HH >= 40000].index)   # named counties must have 40,000+ households


def us(table, line):
    return float(_num(load_state(table, 2025), f"{table.upper()}_E{line:03d}").loc["US"])


# ---------- county maps ----------
def map_crowding():
    d = load_county("b25014", 2024)
    r = sum(_num(d, f"B25014_E{i:03d}") for i in (5, 6, 7, 11, 12, 13)) / _num(d, "B25014_E001") * 100
    c = _counties(r)
    big = c[c.index.isin(BIG)]
    K.update(cr_us=r.loc[0], cr_hi=big.idxmax(), cr_hi_v=big.max(), cr_n10=int((c >= 10).sum()),
             cr_lo=big.idxmin(), cr_lo_v=big.min())
    return C.county_map(P("county_overcrowding"), "Where families are packed into too little space",
                        "Share of homes with more than one person per room, 2020-2024", c.to_dict(),
                        f"{ACS5} (Table B25014)", bins=[1.5, 3, 5, 10],
                        labels=["Under 1.5%", "1.5-3%", "3-5%", "5-10%", "10%+"], colors=WARM,
                        callouts=[(f"{cname(big.idxmax(), True)}: {big.max():.0f}%", big.idxmax(), -2.5e5, -4.5e5)])


def map_mobile():
    d = load_county("b25024", 2024)
    r = _num(d, "B25024_E010") / _num(d, "B25024_E001") * 100
    c = _counties(r)
    big = c[c.index.isin(BIG)]
    K.update(mh_us=r.loc[0], mh_n=float(_num(d, "B25024_E010").loc[0]), mh_hi=c.idxmax(), mh_hi_v=c.max(),
             mh_big=big.idxmax(), mh_big_v=big.max(), mh_n25=int((c >= 25).sum()))
    return C.county_map(P("county_mobile_homes"), "Where mobile homes are a big part of the housing",
                        "Share of all homes that are mobile homes, 2020-2024", c.to_dict(), f"{ACS5} (Table B25024)",
                        bins=[3, 8, 15, 25], labels=["Under 3%", "3-8%", "8-15%", "15-25%", "25%+"], colors=WARM,
                        callouts=[(f"{cname(big.idxmax(), True)}: {big.max():.0f}%", big.idxmax(), 3.0e5, -4.0e5)])


def map_no_hs():
    d = load_county("b15003", 2024)
    r = sum(_num(d, f"B15003_E{i:03d}") for i in range(2, 17)) / _num(d, "B15003_E001") * 100
    c = _counties(r)
    big = c[c.index.isin(BIG)]
    K.update(hs_us=r.loc[0], hs_hi=big.idxmax(), hs_hi_v=big.max(), hs_lo=big.idxmin(), hs_lo_v=big.min(),
             hs_n20=int((c >= 20).sum()), hs_tx=int(((c >= 20) & (c.index // 1000 == 48)).sum()))
    return C.county_map(P("county_no_high_school"), "Where adults never finished high school",
                        "Share of adults 25 and older without a high school diploma, 2020-2024", c.to_dict(),
                        f"{ACS5} (Table B15003)", bins=[6, 9, 13, 20],
                        labels=["Under 6%", "6-9%", "9-13%", "13-20%", "20%+"], colors=WARM,
                        callouts=[(f"{cname(big.idxmax(), True)}: {big.max():.0f}%", big.idxmax(), -3.0e5, -3.5e5)])


# ---------- 2025 ACS national ----------
OCC = [(23, "Food prep and serving"), (25, "Personal care"), (24, "Cleaning and grounds"), (19, "Healthcare support"),
       (28, "Office and admin support"), (13, "Teachers and librarians"), (32, "Mechanics and repair"),
       (16, "Doctors, nurses and other\nhealth practitioners"), (7, "Computer and math"), (12, "Legal")]


def occupations():
    vals = [us("b24021", i) for i, _ in OCC]
    K.update(occ=dict(zip([l for _, l in OCC], vals)), occ_all=us("b24021", 1))
    return C.hbars(P("earnings_by_occupation"), "What full-time workers earn, by type of job",
                   "Median earnings of full-time, year-round workers, 2025",
                   [l for _, l in OCC], vals, f"{ACS1} (Table B24021). Selected occupation groups",
                   highlight=(0,), fmt="${:,.0f}", xlim=(0, 135000))


def tenure_income():
    own, rent = us("b25119", 2), us("b25119", 3)
    K.update(own=own, rent=rent)
    return C.big_stat(P("stat_owner_renter_income"), f"${own / 1000:.0f}K",
                      "Median income of households that own their home",
                      f"For households that rent, it's ${rent / 1000:.0f}K.", f"{ACS1} (Table B25119)",
                      kicker="Housing", compare=(f"${rent / 1000:.0f}K", "Households that rent"))


def disability_earnings():
    w, wo = us("b18140", 2), us("b18140", 5)
    K.update(dw=w, dwo=wo)
    return C.bars(P("earnings_by_disability"), "Workers with a disability earn about 30% less",
                  "Median earnings of people with any earnings in the past year, 2025",
                  ["With a disability", "No disability"], [w, wo],
                  f"{ACS1} (Table B18140). Includes part-time and part-year workers",
                  highlight=(0,), fmt="${:,.0f}", ylim=(0, 60000), yfmt="${:,.0f}")


def quintiles():
    labs = ["Bottom 20%", "Second 20%", "Middle 20%", "Fourth 20%", "Top 20%", "Top 5%"]
    vals = [us("b19082", i) for i in range(1, 7)]
    K.update(q=dict(zip(labs, vals)))
    return C.hbars(P("income_shares_by_quintile"), "The top 20% of households take in half of all income",
                   "Share of all U.S. household income, by income group, 2025", labs, vals,
                   f"{ACS1} (Table B19082). The top 5% is part of the top 20%",
                   highlight=(4,), grey=(5,), fmt="{:.1f}%", xlim=(0, 60))


# ---------- FRED ----------
def federal_jobs():
    f = S("CES9091000001")
    a = S("PAYEMS")
    sh = f / a * 100
    prior = f[:-1]
    K.update(fed=f.iloc[-1], fed_m=f.index[-1], fed_since=prior[prior <= f.iloc[-1]].index[-1].year,
             fed_jan25=f["2025-01-01"], fed_sh=sh.iloc[-1], fed_sh_rec=bool(sh.iloc[-1] <= sh[:-1].min()),
             fed_start=f.index[0].year)
    f = f[f.index >= "1960-01-01"]
    return C.lines(P("federal_workforce"), f"The federal workforce is the smallest since {K['fed_since']}",
                   "Federal government employees, millions",
                   [dict(x=_x(f), y=list(f.values / 1000), color=RED)],
                   f"U.S. Bureau of Labor Statistics via FRED (CES9091000001), through {f.index[-1]:%B %Y}. Spikes are temporary Census hires",
                   end_labels=False, yfmt="{:.1f}M", xfmt="{:.0f}", ylim=(2.0, 3.6),
                   notes=[dict(text=f"{f.index[-1]:%b %Y}: {f.iloc[-1] / 1000:.2f}M", xy=(_x(f)[-1], f.iloc[-1] / 1000),
                               xytext=(_x(f)[-1] - 9, 2.25), color=RED, bold=True)])


def customs():
    c, r = S("B235RC1Q027SBEA"), S("FGRECPT")
    s = (c / r * 100).dropna()
    prior = s[:-1]
    pk = s.idxmax()
    K.update(cu=s.iloc[-1], cu_q=s.index[-1], cu_pk=s.max(), cu_pk_q=pk, cu_amt=c.iloc[-1], cu_19=s["2019"].mean(),
             cu_start=s.index[0].year)
    q = lambda d: f"Q{(d.month - 1) // 3 + 1} {d.year}"
    return C.lines(P("customs_share_of_revenue"), "Tariffs have become a much bigger source of federal revenue",
                   "Customs duties as a share of federal government current receipts, quarterly",
                   [dict(x=_x(s), y=list(s.values), color=RED)],
                   f"U.S. Bureau of Economic Analysis via FRED (B235RC1Q027SBEA, FGRECPT), {s.index[0].year} to {q(s.index[-1])}",
                   end_labels=False, yfmt="{:.0f}%", xfmt="{:.0f}", ylim=(0, 6),
                   notes=[dict(text=f"{q(s.index[-1])}: {s.iloc[-1]:.1f}%", xy=(_x(s)[-1], s.iloc[-1]),
                               xytext=(_x(s)[-1] - 14, 5.4), color=RED, bold=True)])


def employment():
    e = S("LNS12300060")
    prior = e[e.index < "2023-01-01"]   # it has hovered near this level since 2023
    K.update(ep=e.iloc[-1], ep_m=e.index[-1], ep_since=prior[prior >= e.iloc[-1]].index[-1].year,
             ep_19=e["2019"].max(), ep_max=e.max(), ep_max_y=e.idxmax().year)
    e = e[e.index >= "1975-01-01"]
    return C.lines(P("prime_age_employment"), f"Prime-age employment has held near its highest level since {K['ep_since']}",
                   "Share of Americans aged 25 to 54 with a job, monthly", [dict(x=_x(e), y=list(e.values), color=BLUE)],
                   f"U.S. Bureau of Labor Statistics via FRED (LNS12300060), through {e.index[-1]:%B %Y}",
                   end_labels=False, yfmt="{:.0f}%", xfmt="{:.0f}", ylim=(68, 84),
                   notes=[dict(text=f"{e.index[-1]:%b %Y}: {e.iloc[-1]:.1f}%", xy=(_x(e)[-1], e.iloc[-1]),
                               xytext=(_x(e)[-1] - 14, 82.8), color=BLUE, bold=True)])


def build():
    return dict(tar=str(OUT / "reshare_rattner_tariffs_by_income.png"), occ=occupations(),
                ten=tenure_income(), crowd=map_crowding(),
                fed=federal_jobs(), dis=disability_earnings(),
                perm=str(OUT / "reshare_rattner_permits.png"), mob=map_mobile(),
                cus=customs(), quin=quintiles(),
                hs=map_no_hs(), intr=employment(),
                debt=str(OUT / "reshare_rattner_household_debt.png"), give=str(OUT / "individual_donations_share.png"))


def notes(ch):
    k = K
    N = []
    add = lambda pillar, chart, text, why, kind: N.append(dict(pillar=pillar, chart=chart, text=text.strip(),
                                                               why_now=why, source_kind=kind))
    o, q = k["occ"], k["q"]
    q_ = lambda d: f"{['first', 'second', 'third', 'fourth'][(d.month - 1) // 3]} quarter of {d.year}"
    # Mon Jan 4
    add("Incomes", ch["tar"], """
Tariffs cost the poorest 10% of households about 1.3% of their income, in this chart from @[Steve Rattner](1658881), three times the 0.4% hit for the richest 10%.

The richest households pay more in dollars, but for a family living paycheck to paycheck, $470 a year is a lot harder to absorb.""",
        "Reshare: Rattner (Dec 22), 151 likes / 81 restacks, his top note of the week. Yale Budget Lab data.",
        "reshare: Steve Rattner")
    add("Employment", ch["occ"], f"""
Full-time food prep and serving workers earn a median of ${o['Food prep and serving']:,.0f} a year. Full-time workers in legal jobs earn ${o['Legal']:,.0f}, and in computer and math jobs ${o['Computer and math']:,.0f}.

Those are people working the same full-time, year-round schedule, per new Census data.""",
        "ACS 2025 1-year, full-time year-round workers only so hours don't drive the gap.", "new chart: ACS 2025")
    # Tue Jan 5
    add("Housing", ch["ten"], f"""
The median household that owns its home earns ${k['own']:,.0f} a year. The median household that rents earns ${k['rent']:,.0f}.""",
        "ACS 2025 1-year; single-number housing stat; owners vs renters.", "big stat: ACS 2025")
    add("Housing", ch["crowd"], f"""
In {cname(k['cr_hi'])}, {k['cr_hi_v']:.0f}% of homes have more than one person per room. Nationally it's {k['cr_us']:.1f}%.

I think overcrowding is one of the most overlooked signs of high housing costs, since it never shows up in a rent statistic.""",
        "County map; ACS 5-year occupants per room.", "map: ACS 5-year counties")
    # Wed Jan 6
    add("Employment", ch["fed"], f"""
The federal government now employs {k['fed'] / 1000:.2f} million people, the fewest since {k['fed_since']}. In January 2025 it was {k['fed_jan25'] / 1000:.2f} million.

Federal workers are now {k['fed_sh']:.2f}% of all American jobs, the smallest share in BLS data going back to {k['fed_start']}.""",
        "BLS CES federal employment; record low share of payrolls.", "new chart: BLS")
    add("Mobility", ch["dis"], f"""
Workers with a disability earn a median of ${k['dw']:,.0f} a year, compared with ${k['dwo']:,.0f} for workers without one, per new Census data.

The numbers include part-time workers, and a disability often limits how many hours someone can work.""",
        "ACS 2025 1-year; disability is a top article topic; part-time included and labeled.", "new chart: ACS 2025")
    # Thu Jan 7
    add("Housing", ch["perm"], """
Permits for new homes fell to 1.19 million a year in November, the lowest since the Covid lockdowns, in this chart from @[Steve Rattner](1658881).

Fewer permits now means fewer homes for sale and rent in a year or two, when the country is already short on housing.""",
        "Reshare: Rattner (Dec 22); housing.", "reshare: Steve Rattner")
    add("Housing", ch["mob"], f"""
About {k['mh_n'] / 1e6:.0f} million homes in America are mobile homes, {k['mh_us']:.0f}% of all housing. In {cname(k['mh_big'])}, it's {k['mh_big_v']:.0f}%, and in {k['mh_n25']} counties it's at least 1 in 4.

I think mobile homes get left out of most conversations about affordable housing.""",
        "County map; ACS 5-year units in structure.", "map: ACS 5-year counties")
    # Fri Jan 8
    add("Incomes", ch["cus"], f"""
Tariffs brought in {k['cu']:.1f}% of all federal revenue in the {q_(k['cu_q'])}, about double the {k['cu_19']:.1f}% in 2019. At the peak, at the end of 2025, it was {k['cu_pk']:.1f}%, the most in data going back to {k['cu_start']}.""",
        "BEA NIPA; pairs with the Rattner tariff reshare on Monday.", "new chart: BEA")
    add("Incomes", ch["quin"], f"""
The top 20% of American households took in {q['Top 20%']:.1f}% of all household income in 2025, per new Census data. The bottom 20% took in {q['Bottom 20%']:.1f}%.

The top 5% alone got {q['Top 5%']:.1f}%, more than the bottom 40% combined.""",
        "ACS 2025 1-year income shares; owners-vs-workers adjacent.", "new chart: ACS 2025")
    # Sat Jan 9
    add("Mobility", ch["hs"], f"""
In {cname(k['hs_hi'])}, {k['hs_hi_v']:.0f}% of adults never finished high school. Nationally it's {k['hs_us']:.0f}%.

In {k['hs_n20']} counties, at least 1 in 5 adults doesn't have a diploma. Texas alone has {k['hs_tx']} of them.""",
        "County map; ACS 5-year educational attainment.", "map: ACS 5-year counties")
    add("Employment", ch["intr"], f"""
In some good news, {k['ep']:.1f}% of Americans aged 25 to 54 have a job, and it's been around that level since 2023. Before that, the last time it was this high was {k['ep_since']}.

The record is {k['ep_max']:.1f}% in {k['ep_max_y']}, so there's still some room to grow.""",
        "BLS prime-age employment rate; replaces the non-mortgage interest note, which repeated the Dec 20 note.",
        "new chart: BLS")
    # Sun Jan 10
    add("Incomes", ch["debt"], """
Household debt is the smallest share of the economy since 1998, in this chart from @[Steve Rattner](1658881), mostly because incomes and prices have grown faster than borrowing.

A smaller total doesn't help much if you're one of the families paying 21% on a credit card balance.""",
        "Reshare: Rattner (Dec 21).", "reshare: Steve Rattner")
    add("Incomes", ch["give"], """
In 1984, individuals gave 80% of all the money donated to charity in America and foundations gave 7%. By 2024, individuals gave 66% and foundations 19%.

More and more of American charity now runs through foundations instead of everyday donors.""",
        "Jeremy's own chart from his top-performing philanthropy article (older than 6 months); new year giving.",
        "own chart: philanthropy")
    return N


X_TEXT = {
    "20270104-2": "Tariffs cost the poorest 10% of households about 1.3% of their income, three times the 0.4% hit for the richest 10%, in this chart from @SteveRattner.\n\nFor a family living paycheck to paycheck, $470 a year is a lot harder to absorb.",
    "20270110-2": "Household debt is the smallest share of the economy since 1998, in this chart from @SteveRattner, mostly because incomes and prices have grown faster than borrowing.\n\nA smaller total doesn't help much if you're paying 21% on a credit card balance.",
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
    print({a: (round(b, 2) if isinstance(b, float) else b) for a, b in K.items()})
    for c in cal:
        print(c["id"], c["time_et"], len(c["text"]), "|", c["text"].replace("\n", " / "))


if __name__ == "__main__":
    main()
