"""Batch: Mon Jan 11 - Sun Jan 17, 2027. 14 notes, 2 per day (midday + evening).

Three county maps (limited-English households, preschool enrollment, homes without plumbing), Fed DFA ownership
records (private businesses, what each group owns, who holds the debt, wealth by education), transfers and health
care as a share of income and spending, Zillow price tiers, grandparents raising grandkids, earnings by education.
Two reshares (Rattner core PCE, Our World in Data reading). No Aziz, none of Jeremy's own older charts this week.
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

BATCH = "2027-01-11"
START = date(2027, 1, 11)
OUT = ROOT / "charts" / BATCH
OUT.mkdir(parents=True, exist_ok=True)
P = lambda n: str(OUT / f"{n}.png")
BLUE, RED, GREY = C.BLUE, C.RED, C.GREY
ACS5 = "U.S. Census Bureau, American Community Survey 2020-2024 5-year estimates"
ACS1 = "U.S. Census Bureau, American Community Survey 2025 1-year estimates"
DFA = "Federal Reserve, Distributional Financial Accounts, Q2 2026"
WARM = ["#1d81a2", "#7fb7cc", "#e8e8e8", "#e99a8f", "#c71e1d"]
COOL = ["#c71e1d", "#e99a8f", "#e8e8e8", "#7fb7cc", "#1d81a2"]
EXT = ROOT / "data" / "ext"
K = {}

STATE = {"01": "Alabama", "02": "Alaska", "04": "Arizona", "05": "Arkansas", "06": "California", "08": "Colorado",
         "09": "Connecticut", "10": "Delaware", "11": "District of Columbia", "12": "Florida", "13": "Georgia",
         "15": "Hawaii", "16": "Idaho", "17": "Illinois", "18": "Indiana", "19": "Iowa", "20": "Kansas",
         "21": "Kentucky", "22": "Louisiana", "23": "Maine", "24": "Maryland", "25": "Massachusetts", "26": "Michigan",
         "27": "Minnesota", "28": "Mississippi", "29": "Missouri", "30": "Montana", "31": "Nebraska", "32": "Nevada",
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
    return c[(c.index < 72000) & (c.index != 11001)].dropna()   # no Puerto Rico; DC is never compared


def cname(f, short=False):
    g = C._counties()
    r = g[g.fips == f].iloc[0]
    return f"{r.NAME}, {FIPS[r.STATEFP]}" if short else f"{r.NAMELSAD}, {STATE[r.STATEFP]}"


HH = _num(load_county("b25014", 2024), "B25014_E001")
BIG = set(HH[HH >= 40000].index)   # named counties must have 40,000+ households


def us(table, line):
    return float(_num(load_state(table, 2025), f"{table.upper()}_E{line:03d}").loc["US"])


def dfa(kind, field):
    d = pd.read_csv(EXT / "dfa" / f"dfa-{kind}.csv")
    return d[d.Date == d.Date.max()].set_index("Category")[field]


# ---------- county maps ----------
def map_limited_english():
    d = load_county("c16002", 2024)
    r = sum(_num(d, f"C16002_E{i:03d}") for i in (4, 7, 10, 13)) / _num(d, "C16002_E001") * 100
    c = _counties(r)
    big = c[c.index.isin(BIG)]
    K.update(le_us=r.loc[0], le_hi=big.idxmax(), le_hi_v=big.max(), le_n=float(sum(_num(d, f"C16002_E{i:03d}") for i in (4, 7, 10, 13)).loc[0]),
             le_n10=int((c >= 10).sum()), le_md=float(c.loc[12086]))
    return C.county_map(P("county_limited_english"), "Where language is a barrier at home",
                        "Share of households where no one 14 or older speaks English very well, 2020-2024",
                        c.to_dict(), f"{ACS5} (Table C16002)",
                        bins=[0.5, 2, 5, 10], labels=["Under 0.5%", "0.5-2%", "2-5%", "5-10%", "10%+"], colors=WARM,
                        callouts=[(f"{cname(big.idxmax(), True)}: {big.max():.0f}%", big.idxmax(), 2.5e5, -3.5e5)])


def map_preschool():
    d = load_county("b14003", 2024)
    en = sum(_num(d, f"B14003_E{i:03d}") for i in (4, 13, 32, 41))
    tot = en + _num(d, "B14003_E022") + _num(d, "B14003_E050")
    r = en / tot * 100
    c = _counties(r)
    kids = tot.drop(0)
    big = c[c.index.isin(kids[kids >= 3000].index)]          # 3,000+ kids aged 3 and 4
    K.update(pk_us=r.loc[0], pk_hi=big.idxmax(), pk_hi_v=big.max(), pk_lo=big.idxmin(), pk_lo_v=big.min(),
             pk_n=int((c < 30).sum()))
    return C.county_map(P("county_preschool"), "Where 3- and 4-year-olds are in school",
                        "Share of children aged 3 and 4 enrolled in preschool or school, 2020-2024", c.to_dict(),
                        f"{ACS5} (Table B14003). Public and private", bins=[30, 40, 50, 60],
                        labels=["Under 30%", "30-40%", "40-50%", "50-60%", "60%+"], colors=COOL,
                        callouts=[(f"{cname(big.idxmax(), True)}: {big.max():.0f}%", big.idxmax(), 3.0e5, 2.5e5),
                                  (f"{cname(big.idxmin(), True)}: {big.min():.0f}%", big.idxmin(), -2.0e5, -4.0e5)])


def map_plumbing():
    d = load_county("b25048", 2024)
    r = _num(d, "B25048_E003") / _num(d, "B25048_E001") * 100
    c = _counties(r)
    big = c[c.index.isin(BIG)]
    K.update(pl_us=r.loc[0], pl_n=float(_num(d, "B25048_E003").loc[0]), pl_big=big.idxmax(), pl_big_v=big.max(),
             pl_ak=int(((c >= 10) & (c.index // 1000 == 2)).sum()), pl_hi=c.idxmax(), pl_hi_v=c.max())
    return C.county_map(P("county_no_plumbing"), "Where homes still lack running water or a toilet",
                        "Share of occupied homes without complete plumbing, 2020-2024", c.to_dict(),
                        f"{ACS5} (Table B25048)",
                        bins=[0.25, 0.5, 1, 3], labels=["Under 0.25%", "0.25-0.5%", "0.5-1%", "1-3%", "3%+"],
                        colors=WARM,
                        callouts=[(f"{cname(big.idxmax(), True)}: {big.max():.1f}%", big.idxmax(), -2.5e5, -4.5e5)])


# ---------- Fed DFA ----------
def private_business():
    s = dfa("networth-shares", "Unincorporated businesses")
    top1 = s["TopPt1"] + s["RemainingTop1"]
    K.update(pb_top1=top1, pb_b50=s["Bottom50"], pb_next9=s["Next9"])
    labs = ["Top 1%", "Next 9%", "Next 40%", "Bottom 50%"]
    vals = [top1, s["Next9"], s["Next40"], s["Bottom50"]]
    return C.hbars(P("private_business_ownership"), "The top 1% own more than half of America's private businesses",
                   "Share of all privately held business wealth, by household wealth group, 2026",
                   labs, vals, f"{DFA}. Privately held (non-corporate) businesses",
                   highlight=(0,), fmt="{:.1f}%", xlim=(0, 65))


def asset_mix():
    l = pd.read_csv(EXT / "dfa" / "dfa-networth-levels.csv")
    l = l[l.Date == l.Date.max()].set_index("Category")
    home = l["Real estate"] / l["Assets"] * 100
    stock = l["Corporate equities and mutual fund shares"] / l["Assets"] * 100
    K.update(am_b50_home=home["Bottom50"], am_b50_stock=stock["Bottom50"], am_t01_home=home["TopPt1"],
             am_t01_stock=stock["TopPt1"])
    labs = ["Bottom 50%: real estate", "Bottom 50%: stocks", "Top 0.1%: real estate", "Top 0.1%: stocks"]
    vals = [home["Bottom50"], stock["Bottom50"], home["TopPt1"], stock["TopPt1"]]
    return C.hbars(P("what_each_group_owns"), "For most families, wealth means a house. For the richest, stocks",
                   "Real estate and stocks as a share of everything each group owns, 2026",
                   labs, vals, f"{DFA}. Households grouped by wealth. Stocks include mutual funds",
                   highlight=(1, 3), grey=(0, 2), fmt="{:.1f}%", xlim=(0, 70))


def debt_vs_wealth():
    w = dfa("networth-shares", "Net worth")
    d = dfa("networth-shares", "Liabilities")
    K.update(dv_b50_w=w["Bottom50"], dv_b50_d=d["Bottom50"], dv_t1_w=w["TopPt1"] + w["RemainingTop1"],
             dv_t1_d=d["TopPt1"] + d["RemainingTop1"])
    return C.bars(P("debt_vs_wealth_bottom_half"), "The bottom half owes far more than it owns",
                  "Bottom 50% of households by wealth, share of all U.S. household wealth and debt, 2026",
                  ["Share of all wealth", "Share of all debt"], [w["Bottom50"], d["Bottom50"]], DFA,
                  highlight=(1,), fmt="{:.1f}%", ylim=(0, 35), yfmt="{:.0f}%")


def education_wealth():
    e = pd.read_csv(EXT / "dfa" / "dfa-education-levels-detail.csv")
    out = {}
    for dt in (e.Date.min(), e.Date.max()):
        x = e[e.Date == dt].set_index("Category")
        out[dt] = ((x["Household count"] / x["Household count"].sum() * 100)["College"],
                   (x["Net worth"] / x["Net worth"].sum() * 100)["College"])
    (d0, (h0, w0)), (d1, (h1, w1)) = out.items()
    K.update(ed_h0=h0, ed_w0=w0, ed_h1=h1, ed_w1=w1, ed_y0=int(d0[:4]))
    return C.bars(P("college_households_wealth"), "College-educated households now hold three-quarters of the wealth",
                  "Households headed by a college graduate, share of all households and of all household wealth",
                  [f"Share of households\n{d0[:4]}", f"Share of wealth\n{d0[:4]}", f"Share of households\n{d1[:4]}",
                   f"Share of wealth\n{d1[:4]}"], [h0, w0, h1, w1],
                  "Federal Reserve, Distributional Financial Accounts, Q3 1989 and Q2 2026", highlight=(3,),
                  grey=(0, 2), fmt="{:.0f}%", ylim=(0, 85), yfmt="{:.0f}%")


# ---------- national ----------
def transfers():
    t = (S("PCTR") / S("PI") * 100).dropna()
    a = t.groupby(t.index.year).mean()
    K.update(tr_now=t.iloc[-1], tr_m=t.index[-1], tr_1970=a.loc[1970], tr_2000=a.loc[2000],
             ss=S("W823RC1").iloc[-1])
    return C.lines(P("transfers_share_of_income"), "Government benefits are a growing part of Americans' income",
                   "Personal transfer receipts as a share of personal income, monthly",
                   [dict(x=_x(t), y=list(t.values), color=BLUE)],
                   f"U.S. Bureau of Economic Analysis via FRED (PCTR, PI), through {t.index[-1]:%B %Y}. Mostly Social Security, Medicare and Medicaid",
                   end_labels=False, yfmt="{:.0f}%", xfmt="{:.0f}", ylim=(0, 36),
                   notes=[dict(text="Covid relief checks", xy=(2020.4, 31), xytext=(2000, 32), color=GREY),
                          dict(text=f"{t.index[-1]:%b %Y}: {t.iloc[-1]:.1f}%", xy=(_x(t)[-1], t.iloc[-1]),
                               xytext=(_x(t)[-1] - 22, 22.5), color=BLUE, bold=True)])


def health_share():
    h = (S("DHLCRC1Q027SBEA") / S("PCEC") * 100).dropna()
    a = h.groupby(h.index.year).mean()
    K.update(hc_now=h.iloc[-1], hc_q=h.index[-1], hc_1960=a.loc[1960], hc_1980=a.loc[1980], hc_amt=S("DHLCRC1Q027SBEA").iloc[-1])
    q = f"Q{(h.index[-1].month - 1) // 3 + 1} {h.index[-1].year}"
    return C.lines(P("health_share_of_spending"), "Health care keeps taking a bigger bite of the family budget",
                   "Health care as a share of all consumer spending, quarterly",
                   [dict(x=_x(h), y=list(h.values), color=RED)],
                   f"U.S. Bureau of Economic Analysis via FRED (DHLCRC1Q027SBEA, PCEC), {h.index[0].year} to {q}. Includes spending by insurers on people's behalf",
                   end_labels=False, yfmt="{:.0f}%", xfmt="{:.0f}", ylim=(0, 20),
                   notes=[dict(text=f"{q}: {h.iloc[-1]:.1f}%", xy=(_x(h)[-1], h.iloc[-1]),
                               xytext=(_x(h)[-1] - 20, 18.6), color=RED, bold=True)])


def zillow_tiers():
    ser = {}
    for nm in ("bottom", "top"):
        d = pd.read_csv(EXT / f"zillow_tier_{nm}.csv")
        u = d[d.RegionName == "United States"].iloc[0]
        cols = [c for c in d.columns if c[:2] == "20"]
        s = u[cols].astype(float)
        s.index = pd.to_datetime(s.index)
        ser[nm] = s / s.iloc[0] * 100 - 100
        K[f"zt_{nm}_2020"] = (s.iloc[-1] / s[s.index.strftime("%Y-%m") == "2020-01"].iloc[0] - 1) * 100
        K[f"zt_{nm}_now"] = s.iloc[-1]
    K.update(zt_start=ser["bottom"].index[0], zt_end=ser["bottom"].index[-1], zt_b=ser["bottom"].iloc[-1],
             zt_t=ser["top"].iloc[-1])
    return C.lines(P("home_values_by_tier"), "The cheapest homes have gone up in price the fastest",
                   f"Change in typical home value since {ser['bottom'].index[0]:%B %Y}, by price tier",
                   [dict(x=_x(ser["bottom"]), y=list(ser["bottom"].values), color=RED, label="Cheapest third"),
                    dict(x=_x(ser["top"]), y=list(ser["top"].values), color=BLUE, label="Priciest third", label_dy=-12)],
                   f"Zillow Home Value Index by tier, through {ser['bottom'].index[-1]:%B %Y}. Not adjusted for inflation",
                   yfmt="+{:.0f}%", xfmt="{:.0f}", ylim=(0, 240), label_fmt="+{:.0f}%")


def grandparents():
    resp, five = us("b10050", 3), us("b10050", 8)
    K.update(gp=resp, gp5=five)
    return C.big_stat(P("stat_grandparents"), f"{resp / 1e6:.1f} million",
                      "Grandparents responsible for raising their grandkids",
                      f"About {five / 1e6:.1f} million of them have been doing it for five years or more.",
                      f"{ACS1} (Table B10050). Grandparents 30 and older",
                      kicker="Families", color=BLUE)


def earnings_education():
    labs = ["No high school\ndiploma", "High school\ndiploma", "Some college or\nassociate's", "Bachelor's\ndegree",
            "Graduate\ndegree"]
    vals = [us("b20004", i) for i in range(2, 7)]
    K.update(ee=dict(zip(["nohs", "hs", "some", "ba", "grad"], vals)))
    return C.bars(P("earnings_by_education"), "Bachelor's degree holders earn about $30,000 more a year",
                  "Median earnings of adults 25 and older with earnings, by education, 2025", labs, vals,
                  f"{ACS1} (Table B20004). Includes part-time and part-year workers", highlight=(3,),
                  fmt="${:,.0f}", ylim=(0, 105000), yfmt="${:,.0f}")


def build():
    return dict(pce=str(OUT / "reshare_rattner_core_pce.png"), le=map_limited_english(),
                pb=private_business(), tr=transfers(),
                pk=map_preschool(), ed=education_wealth(),
                read=str(OUT / "reshare_owid_learning.jpg"), zt=zillow_tiers(),
                am=asset_mix(), hc=health_share(),
                gp=grandparents(), pl=map_plumbing(),
                dv=debt_vs_wealth(), ee=earnings_education())


def notes(ch):
    k = K
    N = []
    add = lambda pillar, chart, text, why, kind: N.append(dict(pillar=pillar, chart=chart, text=text.strip(),
                                                               why_now=why, source_kind=kind))
    qn = lambda d: f"{['first', 'second', 'third', 'fourth'][(d.month - 1) // 3]} quarter of {d.year}"
    # Mon Jan 11
    add("Incomes", ch["pce"], """
Core inflation rose to 3.4% in November, the highest since 2023, in this chart from @[Steve Rattner](1658881). Prices overall are up 3.8%.

Core leaves out food and energy, so the 3.4% doesn't count what families are paying for groceries and gas.""",
        "Reshare: Rattner (Dec 23), core PCE; 61 likes / 28 restacks.", "reshare: Steve Rattner")
    add("Mobility", ch["le"], f"""
In {cname(k['le_hi'])}, {k['le_hi_v']:.0f}% of households have no one 14 or older who speaks English very well. Nationally it's {k['le_us']:.1f}%, about {k['le_n'] / 1e6:.1f} million households.

Every doctor's appointment, school form and lease is harder for these families, and in {k['le_n10']} counties it's at least 1 in 10 households.""",
        "County map; ACS 5-year limited English households; Jeremy wrote an article on language barriers.",
        "map: ACS 5-year counties")
    # Tue Jan 12
    add("Incomes", ch["pb"], f"""
The top 1% of American households own {k['pb_top1']:.0f}% of all the wealth in privately held businesses, per the Fed. The entire bottom half owns {k['pb_b50']:.0f}%.

When people talk about small business owners, a lot of that business wealth sits with families who are already very rich.""",
        "Fed DFA; owners-vs-workers record format (top performer category).", "new chart: Fed DFA")
    add("Incomes", ch["tr"], f"""
Government benefits like Social Security, Medicare and Medicaid now make up {k['tr_now']:.1f}% of Americans' personal income. In 1970 it was {k['tr_1970']:.1f}%.

Social Security alone now pays out ${k['ss'] / 1000:.2f} trillion a year, and for a lot of older Americans it's most of what they live on.""",
        "BEA personal income; aging and safety net; not a cherry-picked start (full series shown).", "new chart: BEA")
    # Wed Jan 13
    add("Mobility", ch["pk"], f"""
In {cname(k['pk_hi'])}, {k['pk_hi_v']:.0f}% of 3- and 4-year-olds are enrolled in preschool or school. In {cname(k['pk_lo'])}, it's {k['pk_lo_v']:.0f}%.

Nationally it's {k['pk_us']:.0f}%. I think pre-K is one of the earliest places where gaps in opportunity open up, years before kids take their first test.""",
        "County map; ACS 5-year school enrollment ages 3-4; named counties have 3,000+ kids that age.",
        "map: ACS 5-year counties")
    add("Mobility", ch["ed"], f"""
Households headed by a college graduate are {k['ed_h1']:.0f}% of all households in America but hold {k['ed_w1']:.0f}% of the wealth. In {k['ed_y0']}, they were {k['ed_h0']:.0f}% of households and held {k['ed_w0']:.0f}%.

Everyone else, about {100 - k['ed_h1']:.0f}% of households, now shares the other {100 - k['ed_w1']:.0f}%.""",
        "Fed DFA by education; household shares shown so growth in college grads isn't mistaken for concentration.",
        "new chart: Fed DFA")
    # Thu Jan 14
    add("Mobility", ch["read"], """
In high-income countries, about 9% of kids reach the end of primary school without being able to read with comprehension, in this chart from @[Our World in Data](499432171). In the best-performing countries it's under 3%.""",
        "Reshare: OWID (Dec 20); education, a top article topic.", "reshare: Our World in Data")
    add("Housing", ch["zt"], f"""
Since January 2020, the cheapest third of homes in America have gone up {k['zt_bottom_2020']:.0f}% in value, per Zillow. The priciest third are up {k['zt_top_2020']:.0f}%.

Going back to March 2000, it's {k['zt_b']:.0f}% for the cheapest third and {k['zt_t']:.0f}% for the priciest, not adjusted for inflation.""",
        "Zillow ZHVI tiers; same gap from 2000 and from 2020, so not date-picked; not inflation-adjusted, labeled.",
        "new chart: Zillow")
    # Fri Jan 15
    add("Incomes", ch["am"], f"""
For the bottom half of American households, {k['am_b50_home']:.0f}% of everything they own is real estate and {k['am_b50_stock']:.1f}% is stocks. For the top 0.1%, it's {k['am_t01_home']:.0f}% real estate and {k['am_t01_stock']:.0f}% stocks.

So when the stock market hits a record, most of the gains go to households at the very top, while most families' wealth rises and falls with home prices.""",
        "Fed DFA asset mix; explains the stock-ownership note readers liked (Dec 10) with a new angle.",
        "new chart: Fed DFA")
    add("Healthcare", ch["hc"], f"""
Americans now spend {k['hc_now']:.1f}% of all their consumer spending on health care, about ${k['hc_amt'] / 1000:.1f} trillion a year. In 1960 it was {k['hc_1960']:.1f}%.

That includes what insurers and Medicare pay on people's behalf, which families pay for through premiums and taxes.""",
        "BEA PCE health share; long series, no start-date picking.", "new chart: BEA")
    # Sat Jan 16
    add("Mobility", ch["gp"], f"""
About {k['gp'] / 1e6:.1f} million grandparents in America are responsible for raising their grandkids, per new Census data. About {k['gp5'] / 1e6:.1f} million of them have been doing it for five years or more.

They rarely come up when people talk about child care, even though they're doing it every day.""",
        "ACS 2025 1-year; families; big-stat format.", "big stat: ACS 2025")
    add("Housing", ch["pl"], f"""
About {k['pl_n'] / 1000:.0f},000 occupied homes in America still don't have complete plumbing, meaning hot and cold running water, a sink and a bath or shower.

In {cname(k['pl_big'])}, home to part of the Navajo Nation, it's {k['pl_big_v']:.1f}% of homes. In {k['pl_ak']} areas of rural Alaska it's at least 1 in 10.""",
        "County map; ACS 5-year plumbing for occupied homes only (vacant cabins excluded).", "map: ACS 5-year counties")
    # Sun Jan 17
    add("Incomes", ch["dv"], f"""
The bottom half of American households hold {k['dv_b50_w']:.1f}% of all the wealth in the country, per the Fed, but owe {k['dv_b50_d']:.1f}% of all household debt.

The top 1% hold {k['dv_t1_w']:.0f}% of the wealth and owe {k['dv_t1_d']:.0f}% of the debt.""",
        "Fed DFA; owners-vs-workers format.", "new chart: Fed DFA")
    add("Employment", ch["ee"], f"""
Adults with a bachelor's degree earn a median of ${k['ee']['ba']:,.0f} a year, compared with ${k['ee']['hs']:,.0f} for those with a high school diploma, per new Census data.

Without a diploma it's ${k['ee']['nohs']:,.0f}.""",
        "ACS 2025 1-year; part-time included and labeled on the chart.", "new chart: ACS 2025")
    return N


X_TEXT = {}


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
