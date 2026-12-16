"""Batch: Mon Dec 28, 2026 - Sun Jan 3, 2027. 14 notes, 2 per day (midday + evening).

Follows VOICE.md including the Dec 6 rules. Three detailed county maps (homeownership, women's full-time
earnings vs men's, working-age disability), counties compared only with counties. Wealth comparisons use fixed
groups from the Fed's Distributional Financial Accounts (generations at the same average age, income fifths,
race of householder). Three Rattner reshares, no Aziz.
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
from aiq_notes.acs import load_county, load_state
from aiq_notes.fred import series as S
from aiq_notes.schedule import pick_time

BATCH = "2026-12-28"
START = date(2026, 12, 28)
OUT = ROOT / "charts" / BATCH
OUT.mkdir(parents=True, exist_ok=True)
EXT = ROOT / "data" / "ext"
DFA = EXT / "dfa"   # federalreserve.gov/releases/z1/dataviz/download/zips/dfa.zip, unzipped
P = lambda n: str(OUT / f"{n}.png")
BLUE, RED, GREY = C.BLUE, C.RED, C.GREY
ACS5 = "U.S. Census Bureau, American Community Survey 2020-2024 5-year estimates"
DFA_SRC = "Federal Reserve, Distributional Financial Accounts"
K = {}


def _x(s):
    return [d.year + (d.month - 1) / 12 for d in s.index]


def _num(d, c):
    return pd.to_numeric(d[c], errors="coerce").where(lambda v: v >= 0)


def _counties(s):
    c = s.drop(0, errors="ignore")
    return c[(c.index < 72000)].dropna()


def _q(d):   # "2026:Q2" -> 2026.375 (mid-quarter)
    y, q = d.split(":Q")
    return int(y) + (int(q) - 1) / 4 + 0.125


def _dfa(name, cat, col="Net worth"):
    d = pd.read_csv(DFA / f"dfa-{name}-shares.csv")
    return d[d.Category == cat].set_index("Date")[col]


HH = _num(load_county("b25003", 2024), "B25003_E001")
BIG = set(HH[HH >= 40000].index)   # callouts only for counties with 40,000+ households


# ---------- county maps ----------
def map_homeownership():
    d = load_county("b25003", 2024)
    r = _num(d, "B25003_E002") / _num(d, "B25003_E001") * 100
    c = _counties(r)
    big = c[c.index.isin(BIG)]
    K.update(own_us=r.loc[0], own_bx=c.loc[36005], own_hi=big.idxmax(), own_hi_v=big.max(),
             own_low=int((c < 60).sum()), own_n=len(c))
    return C.county_map(P("county_homeownership"), "Where people own their homes, and where they rent",
                        "Share of households that own their home, 2020-2024", c.to_dict(), f"{ACS5} (Table B25003)",
                        bins=[55, 65, 72, 80], labels=["Under 55%", "55-65%", "65-72%", "72-80%", "80%+"],
                        callouts=[(f"Bronx, NY: {c.loc[36005]:.0f}%", 36005, 5.0e5, -3.0e5),
                                  (f"{cname(big.idxmax(), True)}: {big.max():.0f}%", big.idxmax(), -1.0e5, 5.0e5)])


def map_women_earnings():
    d = load_county("b20017", 2024)
    men, women = _num(d, "B20017_E003"), _num(d, "B20017_E006")
    r = women / men * 100
    c = _counties(r)
    big = c[c.index.isin(BIG)]
    K.update(w_us=r.loc[0], w_men=men.loc[0], w_women=women.loc[0], w_lo=big.idxmin(), w_lo_v=big.min(),
             w_hi=big.idxmax(), w_hi_v=big.max(), w_70=int((c < 70).sum()), w_big100=int((big >= 100).sum()))
    K["w_callouts"] = [(f"{cname(big.idxmin(), True)}: {big.min():.0f}¢", big.idxmin(), 4.5e5, -4.0e5),
                       (f"{cname(big.idxmax(), True)}: {big.max():.0f}¢", big.idxmax(), -4.5e5, -4.0e5)]
    return C.county_map(P("county_women_earnings"), "What women earn for every dollar men earn, county by county",
                        "Women's median earnings as a share of men's, full-time year-round workers, 2020-2024",
                        c.to_dict(), f"{ACS5} (Table B20017)", bins=[70, 77, 84, 92],
                        labels=["Under 70¢", "70-77¢", "77-84¢", "84-92¢", "92¢+"],
                        note="Counties with small samples are noisier", callouts=K.get("w_callouts", []))


def map_disability():
    d = load_county("b18101", 2024)
    w = sum(_num(d, f"B18101_E0{i:02d}") for i in (10, 13, 29, 32))
    t = sum(_num(d, f"B18101_E0{i:02d}") for i in (9, 12, 28, 31))
    r = w / t * 100
    c = _counties(r)
    big = c[c.index.isin(BIG)]
    K.update(dis_us=r.loc[0], dis_mcd=c.loc[54047], dis_hi=big.idxmax(), dis_hi_v=big.max(),
             dis_lo=big.idxmin(), dis_lo_v=big.min(), dis_20=int((c >= 20).sum()),
             dis_ky=int(((c >= 20) & (c.index // 1000 == 21)).sum()))
    return C.county_map(P("county_working_age_disability"), "Where working-age adults live with a disability",
                        "Share of adults ages 18 to 64 with a disability, 2020-2024", c.to_dict(),
                        f"{ACS5} (Table B18101)", bins=[8, 11, 14, 20],
                        labels=["Under 8%", "8-11%", "11-14%", "14-20%", "20%+"],
                        colors=["#1d81a2", "#7fb7cc", "#e8e8e8", "#e99a8f", "#c71e1d"],
                        callouts=[(f"McDowell, WV: {c.loc[54047]:.0f}%", 54047, 5.5e5, -4.0e5)])


# ---------- wealth (Fed DFA) ----------
def generations():
    ser, mid = [], {"BabyBoom": 1955, "GenX": 1972.5, "Millennial": 1988.5}
    for cat, lab, col, dy in [("BabyBoom", "Baby boomers", BLUE, 0), ("GenX", "Gen X", GREY, 0),
                              ("Millennial", "Millennials", RED, 1.6)]:
        s = _dfa("generation", cat)
        age = [_q(i) - mid[cat] for i in s.index]
        keep = [i for i, a in enumerate(age) if 25 <= a <= 40.5]
        ser.append(dict(x=[age[i] for i in keep], y=[s.iloc[i] for i in keep], color=col, label=lab, label_dy=dy))
    m = _dfa("generation", "Millennial")
    age_now = _q(m.index[-1]) - mid["Millennial"]
    b = _dfa("generation", "BabyBoom")
    bq = min(b.index, key=lambda i: abs(_q(i) - mid["BabyBoom"] - age_now))
    g = _dfa("generation", "GenX")
    gq = min(g.index, key=lambda i: abs(_q(i) - mid["GenX"] - age_now))
    K.update(gen_age=age_now, gen_mil=m.iloc[-1], gen_boom=b[bq], gen_boom_q=bq, gen_x=g[gq], gen_x_q=gq,
             gen_mil_q=m.index[-1], gen_boom_now=b.iloc[-1])
    return C.lines(P("wealth_by_generation_same_age"), "Millennials hold less than half the wealth boomers had at their age",
                   "Share of all U.S. household wealth, by the generation's average age", ser,
                   f"{DFA_SRC}, 1989 to {m.index[-1].replace(':', ' ')} (boomer data starts at age 34). Average age from birth-year midpoints",
                   yfmt="{:.0f}%", xfmt="{:.0f}", ylim=(0, 35), label_fmt="{:.1f}%",
                   notes=[dict(text=f"Boomers at {age_now:.0f}: {b[bq]:.1f}%", xy=(age_now, b[bq]),
                               xytext=(age_now - 6, 31), color=BLUE, bold=True)])


def black_wealth():
    b = _dfa("race", "Black")
    hh = load_state("b25003b", 2025)
    tot = load_state("b25003", 2025)
    share = float(_num(hh, "B25003B_E001").loc["US"] / _num(tot, "B25003_E001").loc["US"] * 100)
    K.update(bw=b.iloc[-1], bw_q=b.index[-1], bw_pk=b.max(), bw_pk_q=b.idxmax(), bw_89=b.iloc[0],
             bw_min=b.min(), bw_is_min=bool(b.iloc[-1] <= b.min()), bw_hh=share)
    return C.lines(P("black_household_wealth_share"), "Black households' share of U.S. wealth is the lowest on record",
                   "Share of all U.S. household wealth held by Black households", [
                       dict(x=[_q(i) for i in b.index], y=list(b.values), color=RED, label="Black\nhouseholds", label_dy=-0.6)],
                   f"{DFA_SRC}, 1989 to {b.index[-1].replace(':', ' ')}. About {share:.0f}% of households are Black (ACS 2025)",
                   yfmt="{:.0f}%", xfmt="{:.0f}", ylim=(0, 6), label_fmt="{:.1f}%",
                   notes=[dict(text=f"2016: {b.max():.1f}%", xy=(_q(b.idxmax()), b.max()), xytext=(_q(b.idxmax()) - 3, 5.5),
                               color=INK_, bold=True)])


INK_ = "#333333"


def middle_fifth():
    m = _dfa("income", "pct40to60")
    pts = {q: m[q] for q in ["1989:Q3", "2000:Q1", "2010:Q1", m.index[-1]]}
    K.update(mid_pts=pts, mid_q=m.index[-1])
    return C.lines(P("middle_income_wealth_share"), "Middle-income households hold a shrinking slice of the wealth",
                   "Share of all U.S. household wealth held by the middle 20% of households by income",
                   [dict(x=[_q(i) for i in m.index], y=list(m.values), color=RED, label="Middle 20%\nby income", label_dy=-1.5)],
                   f"{DFA_SRC} (households ranked by income, 40th-60th percentile), 1989 to {m.index[-1].replace(':', ' ')}",
                   yfmt="{:.0f}%", xfmt="{:.0f}", ylim=(0, 15), label_fmt="{:.1f}%")


# ---------- housing ----------
def new_home_price():
    p, ms = S("MSPNHSUS"), S("MSACSR")
    prior = ms[:-1]
    K.update(nh=p.iloc[-1], nh_m=p.index[-1], nh_pk=p.max(), nh_pk_m=p.idxmax(), ms=ms.iloc[-1],
             ms_lo=ms.min(), ms_lo_m=ms.idxmin())
    return C.big_stat(P("stat_new_home_price"), f"${p.iloc[-1] / 1000:,.0f}K",
                      "Median sale price of a new home in America",
                      f"Down from ${p.max() / 1000:,.0f}K at the peak in {p.idxmax():%B %Y}. Not adjusted for inflation.",
                      f"U.S. Census Bureau and HUD via FRED (MSPNHSUS), {p.index[-1]:%B %Y}", kicker="Housing")


def metros_falling():
    z = pd.read_csv(EXT / "Metro_zhvi.csv")
    cols = [c for c in z.columns if c[:2] == "20"]
    us = z[z.RegionName == "United States"].iloc[0]
    top = z[(z.SizeRank >= 1) & (z.SizeRank <= 100)]
    chg = (top[cols[-1]] / top[cols[-13]] - 1) * 100
    n = int((chg < 0).sum())
    K.update(mf=n, mf_us=(us[cols[-1]] / us[cols[-13]] - 1) * 100, mf_m=pd.Timestamp(cols[-1]))
    return C.big_stat(P("stat_metros_falling"), f"{n} of 100",
                      "Big metros where homes lost value this year",
                      f"Nationally, the typical home is worth {K['mf_us']:.1f}% more than a year ago, before inflation.",
                      f"Zillow Home Value Index, typical home, {K['mf_m']:%B %Y} vs. a year earlier", kicker="Housing")


def rental_vacancy():
    v = S("RRVRUSQ156N")
    v = v[v.index >= "2000-01-01"]
    prior = v[:-1]
    K.update(vac=v.iloc[-1], vac_since=prior[prior >= v.iloc[-1]].index[-1].year, vac_q=v.index[-1])
    return C.lines(P("rental_vacancy"), f"More rentals are sitting empty than at any time since {K['vac_since']}",
                   "Rental vacancy rate, quarterly", [dict(x=_x(v), y=list(v.values), color=RED)],
                   f"U.S. Census Bureau, Housing Vacancies and Homeownership survey, via FRED (RRVRUSQ156N), through Q{(v.index[-1].month - 1) // 3 + 1} {v.index[-1].year}",
                   end_labels=False, yfmt="{:.0f}%", xfmt="{:.0f}", ylim=(4, 12),
                   notes=[dict(text=f"{v.iloc[-1]:.1f}%", xy=(_x(v)[-1], v.iloc[-1]), xytext=(_x(v)[-1] - 1.2, v.iloc[-1] + 1.6),
                               color=RED, bold=True)])


# ---------- jobs ----------
def weeks_unemployed():
    s = S("UEMPMED")
    s = s[s.index >= "2000-01-01"]
    prior = s[:-1]
    K.update(wk=s.iloc[-1], wk_yr=s.iloc[-13], wk_since=prior[prior >= s.iloc[-1]].index[-1], wk_m=s.index[-1],
             u=S("UNRATE").iloc[-1])
    return C.lines(P("weeks_unemployed"), "Finding a job is taking longer",
                   "Median number of weeks unemployed Americans have been looking for work",
                   [dict(x=_x(s), y=list(s.values), color=RED)],
                   f"U.S. Bureau of Labor Statistics via FRED (UEMPMED), through {s.index[-1]:%B %Y}",
                   end_labels=False, yfmt="{:.0f}", xfmt="{:.0f}", ylim=(0, 30),
                   notes=[dict(text=f"{s.index[-1]:%b %Y}: {s.iloc[-1]:.1f} weeks", xy=(_x(s)[-1], s.iloc[-1]),
                               xytext=(_x(s)[-1] - 3, s.iloc[-1] + 9), color=RED, bold=True)])


def hires():
    h = S("JTSHIR")
    a = h.groupby(h.index.year).mean()
    a = a[a.index >= 2001]
    cur = max(a.iloc[-1], a.iloc[-2])   # 2025 and 2026 are both ~3.3%
    prior = a[:-2]
    since = prior[prior <= cur].index[-1]
    K.update(hr=cur, hr_since=since, hr_months=int((h.index.year == a.index[-1]).sum()), hr_m=h.index[-1],
             lay=S("JTSLDR").iloc[-1])
    labels = [str(y) if (y % 5 == 0 and y < a.index[-1] - 1) or y == a.index[-1] else "" for y in a.index]
    K.update(hr25=a.iloc[-2])
    return C.bars(P("hiring_rate_by_year"), f"Hiring has slowed to its lowest pace since {since}",
                  "Hires as a share of total employment, monthly average for each year",
                  labels, list(a.values),
                  f"U.S. Bureau of Labor Statistics, JOLTS, via FRED (JTSHIR). 2026 is January-{h.index[-1]:%B}",
                  highlight=(len(a) - 2, len(a) - 1), fmt="{:.1f}%", ylim=(0, 5), yfmt="{:.0f}%", label_values=False)


def build():
    return dict(gen=generations(), mill=str(OUT / "reshare_rattner_millionaires.png"),
                nh=new_home_price(), own=map_homeownership(),
                bw=black_wealth(), women=map_women_earnings(),
                air=str(OUT / "reshare_rattner_airfares.png"), wk=weeks_unemployed(),
                mf=metros_falling(), hr=hires(),
                dis=map_disability(), vac=rental_vacancy(),
                nyp=str(OUT / "reshare_rattner_ny_prices.png"), mid=middle_fifth())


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


def cname(f, short=False):
    if f == 36005:
        return "Bronx, NY" if short else "the Bronx"
    g = C._counties()
    r = g[g.fips == f].iloc[0]
    if short:
        from aiq_notes.acs import FIPS
        return f"{r.NAME}, {FIPS[r.STATEFP]}"
    return f"{r.NAMELSAD}, {STATE[r.STATEFP]}"


def notes(ch):
    k = K
    N = []
    add = lambda pillar, chart, text, why, kind: N.append(dict(pillar=pillar, chart=chart, text=text.strip(),
                                                               why_now=why, source_kind=kind))
    cpi = S("CPIAUCSL")
    cpi_yoy = (cpi.iloc[-1] / cpi[cpi.index == cpi.index[-1] - pd.DateOffset(years=1)].iloc[0] - 1) * 100
    K["cpi_yoy"] = cpi_yoy
    # Mon Dec 28
    add("Incomes", ch["gen"], f"""
Millennials are about {k['gen_age']:.0f} years old on average, and they hold {k['gen_mil']:.1f}% of all the household wealth in America. When baby boomers were that age, in {k['gen_boom_q'][:4]}, they held {k['gen_boom']:.1f}%.

Gen X held {k['gen_x']:.1f}% when it reached the same age in {k['gen_x_q'][:4]}.""",
        "Fed DFA by generation, compared at the same average age; generational wealth is a top-performing topic.",
        "new chart: Fed DFA")
    add("Incomes", ch["mill"], """
California had 132,720 tax returns reporting more than $1 million of income in 2023, in this chart from @[Steve Rattner](1658881). Florida, New York and Texas each had about 70,000.

In 2010, Florida had fewer than half as many as New York.""",
        "Reshare: Rattner (Dec 15), IRS returns with $1M+ AGI; states compared with states.", "reshare: Steve Rattner")
    # Tue Dec 29
    add("Housing", ch["nh"], f"""
The median price of a new home sold in America is ${k['nh']:,.0f}, down from ${k['nh_pk']:,.0f} at the peak in {k['nh_pk_m']:%B %Y}.

Builders have {k['ms']:.0f} months' worth of new homes sitting on the market. In {k['ms_lo_m']:%B %Y}, they had {k['ms_lo']:.1f} months.""",
        "Census new residential sales; single-number housing stats perform. Nominal, labeled on chart.",
        "big stat: Census")
    add("Housing", ch["own"], f"""
In {cname(k['own_hi'])}, {k['own_hi_v']:.0f}% of households own their home. In the Bronx, {k['own_bx']:.0f}% do.

Nationally, about {k['own_us']:.0f}% of households own, and this map shows how much that number swings from one county to the next.""",
        "County map; ACS 5-year homeownership.", "map: ACS 5-year counties")
    # Wed Dec 30
    add("Incomes", ch["bw"], f"""
Black households hold {k['bw']:.1f}% of all the household wealth in America, the lowest share in Fed data going back to 1989. About {k['bw_hh']:.0f}% of American households are Black.

In 2016, the share was {k['bw_pk']:.1f}%.""",
        "Fed DFA by race; record low; household share from ACS for context.", "new chart: Fed DFA")
    add("Incomes", ch["women"], f"""
Women who work full-time, year-round earn about {k['w_us']:.0f} cents for every dollar men earn. In {cname(k['w_lo'])}, it's {k['w_lo_v']:.0f} cents, and in {cname(k['w_hi'])}, it's {k['w_hi_v']:.0f} cents.

Prince George's is one of only {['no', 'one', 'two', 'three', 'four', 'five'][k['w_big100']] if k['w_big100'] < 6 else k['w_big100']} large counties where women working full-time earn more than men.""",
        "County map; ACS 5-year, full-time year-round workers only.", "map: ACS 5-year counties")
    # Thu Dec 31
    add("Incomes", ch["air"], f"""
Airfares this holiday season are up 30% from a year ago, in this chart from @[Steve Rattner](1658881). Overall prices are up {cpi_yoy:.1f}%, so a lot of families paid much more than usual to get home for the holidays this year.""",
        "Reshare: Rattner (Dec 14), 56 likes / 32 restacks; New Year's Eve travel.", "reshare: Steve Rattner")
    add("Employment", ch["wk"], f"""
The typical unemployed American has now been looking for work for {k['wk']:.1f} weeks, the longest since {k['wk_since']:%B %Y}. A year ago it was {k['wk_yr']:.1f} weeks.

The unemployment rate is still {k['u']:.1f}%, but for the people who are out of work, the search is getting a lot harder going into the new year.""",
        "BLS duration of unemployment; labor market cooling.", "new chart: BLS")
    # Fri Jan 1
    add("Housing", ch["mf"], f"""
Happy New Year. Homes are now worth less than they were a year ago in {k['mf']} of the 100 largest metro areas in America, per Zillow. Nationally, the typical home is up {k['mf_us']:.1f}%, less than the {cpi_yoy:.1f}% rise in overall prices.""",
        "Zillow ZHVI by metro; single-number housing stat; both measures nominal year over year.", "big stat: Zillow")
    add("Employment", ch["hr"], f"""
Employers hired an average of {k['hr25']:.1f}% of their workforce each month in 2025, and the same in 2026 through {k['hr_m']:%B}. Hiring hasn't been this slow since {k['hr_since']}.

Layoffs are still low, at {k['lay']:.1f}% a month, so most people with a job are keeping it, but it's a tough time to be the one looking.""",
        "JOLTS hires rate, annual averages; pairs with weeks-unemployed note.", "new chart: BLS JOLTS")
    # Sat Jan 2
    add("Mobility", ch["dis"], f"""
In McDowell County, West Virginia, {k['dis_mcd']:.0f}% of adults between 18 and 64 have a disability. Nationally it's {k['dis_us']:.0f}%.

In {k['dis_20']} counties, at least 1 in 5 working-age adults has a disability. Kentucky alone has {k['dis_ky']} of them.""",
        "County map; ACS 5-year, ages 18-64 only so older counties don't skew it; disability is a top article topic.",
        "map: ACS 5-year counties")
    add("Housing", ch["vac"], f"""
The rental vacancy rate rose to {k['vac']:.1f}%, the highest since {k['vac_since']}.

If your lease is up this winter, there are more empty apartments competing for tenants than there have been in years, which gives renters a bit more room to push back on an increase.""",
        "Census HVS; rent is Jeremy's strongest topic.", "new chart: Census")
    # Sun Jan 3
    add("Incomes", ch["nyp"], f"""
New York manufacturers are raising prices at the fastest pace since 2022, in this chart from @[Steve Rattner](1658881). Consumer prices are already up {cpi_yoy:.1f}% from a year ago, and paychecks have trailed inflation every month since April.""",
        "Reshare: Rattner (Dec 15), 66 likes / 28 restacks.", "reshare: Steve Rattner")
    p = k["mid_pts"]
    ladder = "\n".join(f"{q[:4]}: {v:.1f}%" for q, v in p.items())
    add("Incomes", ch["mid"], f"""
Share of all household wealth held by the middle 20% of American households, ranked by income

{ladder}""",
        "Fed DFA by income; stat ladder format; fixed-size group so the comparison holds over time.", "new chart: Fed DFA")
    return N


X_TEXT = {
    "20261230-3": "Women who work full-time, year-round earn about 82 cents for every dollar men earn. In Terrebonne Parish, Louisiana, it's 62 cents. In Prince George's County, Maryland, it's 109 cents, one of only two large counties where women out-earn men.",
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
