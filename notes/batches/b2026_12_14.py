"""Batch: Mon Dec 14 - Sun Dec 20, 2026. 14 notes, 2 per day (midday + evening).

Leans on what has performed: owners-vs-workers records (stock market vs the economy, household wealth),
single-number housing stats (home value, mortgage rate), cost-of-living lines and three Rattner reshares.
No maps this week. Voice follows VOICE.md, including the Nov 25 rules.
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
from aiq_notes.fred import series as S
from aiq_notes.schedule import pick_time

BATCH = "2026-12-14"
START = date(2026, 12, 14)
OUT = ROOT / "charts" / BATCH
OUT.mkdir(parents=True, exist_ok=True)
EXT = ROOT / "data" / "ext"
P = lambda n: str(OUT / f"{n}.png")
BLUE, RED, GREY = C.BLUE, C.RED, C.GREY
K = {}


def _x(s):
    return [d.year + (d.month - 1) / 12 for d in s.index]


def market_vs_gdp():
    m, g = S("BOGZ1LM893064105Q"), S("GDP")
    r = (m / 1000 / g).dropna()
    r = r[r.index >= "1952-01-01"]
    p2000 = r["1999":"2000"].max()
    K.update(mkt=r.iloc[-1], mkt2000=p2000, mkt_t=m.iloc[-1] / 1e6)
    return C.lines(P("stock_market_vs_gdp"), "The stock market has never been this big relative to the economy",
                   "Market value of all U.S. corporate stock, as a multiple of GDP",
                   [dict(x=_x(r), y=list(r.values), color=BLUE)],
                   "Federal Reserve Financial Accounts (BOGZ1LM893064105Q) and BEA (GDP) via FRED, through Q2 2026",
                   end_labels=False, yfmt="{:.1f}x", xfmt="{:.0f}", ylim=(0, 4.3),
                   notes=[dict(text=f"Dot-com peak: {p2000:.1f}x", xy=(2000, p2000), xytext=(1984, 2.6), color=BLUE, bold=True),
                          dict(text=f"Record: {r.iloc[-1]:.1f}x", xy=(_x(r)[-1], r.iloc[-1]), xytext=(_x(r)[-1] - 12, 4.05),
                               color=RED, bold=True)])


def black_white_earnings():
    b, w = S("LEU0252884500Q"), S("LEU0252883600Q")
    q = (b / w * 100).dropna()
    K.update(bw=q.iloc[-1], bw2000=q.iloc[0], b=b.iloc[-1], w=w.iloc[-1])
    return C.lines(P("black_white_earnings_gap"), "Black workers earn 80 cents on the dollar, same as in 2000",
                   "Median weekly earnings of full-time Black workers, per $1 earned by white workers",
                   [dict(x=_x(q), y=list(q.values / 100), color=RED)],
                   "U.S. Bureau of Labor Statistics, Current Population Survey via FRED (LEU0252884500Q, LEU0252883600Q), through Q3 2026",
                   end_labels=False, yfmt="${:.2f}", xfmt="{:.0f}", ylim=(0.6, 1.0),
                   notes=[dict(text=f"2000: ${q.iloc[0] / 100:.2f}", xy=(2000, q.iloc[0] / 100), xytext=(2003, 0.68), color=RED, bold=True),
                          dict(text=f"2026: ${q.iloc[-1] / 100:.2f}", xy=(_x(q)[-1], q.iloc[-1] / 100), xytext=(_x(q)[-1] - 4, 0.68),
                               color=RED, bold=True)])


def home_value_stat():
    z = pd.read_csv(EXT / "Metro_zhvi.csv")
    us = z[z.RegionName == "United States"].iloc[0]
    cols = [c for c in z.columns if c[:2] in ("19", "20")]
    now, then = us[cols[-1]], us[[c for c in cols if c.startswith("2020-01")][0]]
    K.update(hv=now, hv2020=then)
    return C.big_stat(P("stat_home_value"), f"${now / 1000:,.0f}K", "The value of a typical home in America",
                      f"In January 2020 it was ${then:,.0f}.", "Zillow Home Value Index (ZHVI), all homes, October 2026",
                      kicker="Housing")


def tuition_childcare():
    base = "2000-01-01"
    out = []
    for sid, lab, col in [("CUSR0000SEEB", "Tuition and\nchild care", RED), ("AHETPI", "Hourly pay", BLUE),
                          ("CPIAUCSL", "All prices", GREY)]:
        s = S(sid)
        s = s[s.index >= base]
        s = (s / s.iloc[0] - 1) * 100
        K[sid] = s.iloc[-1]
        out.append(dict(x=_x(s), y=list(s.values), color=col, label=lab))
    return C.lines(P("tuition_childcare_vs_pay"), "Tuition and child care have outrun paychecks since 2000",
                   "Cumulative change since January 2000 (nominal)", out,
                   "BLS via FRED (CUSR0000SEEB, AHETPI, CPIAUCSL), through Oct 2026. Pay: production and nonsupervisory workers",
                   yfmt="+{:.0f}%", xfmt="{:.0f}", label_fmt="+{:.0f}%")


def interest_vs_defense():
    i, d = S("A091RC1Q027SBEA"), S("FDEFX")
    i, d = i[i.index >= "2000-01-01"] / 1000, d[d.index >= "2000-01-01"] / 1000
    K.update(int_now=i.iloc[-1], def_now=d.iloc[-1], int2020=i["2020"].mean())
    return C.lines(P("interest_vs_defense"), "Washington now spends more on interest than on defense",
                   "Federal spending, trillions of dollars a year (seasonally adjusted annual rate)",
                   [dict(x=_x(i), y=list(i.values), color=RED, label="Interest", label_dy=0.05),
                    dict(x=_x(d), y=list(d.values), color=BLUE, label="Defense", label_dy=-0.05)],
                   "U.S. Bureau of Economic Analysis via FRED (A091RC1Q027SBEA, FDEFX), through Q3 2026",
                   yfmt="${:.1f}T", xfmt="{:.0f}", label_fmt="${:.2f}T")


def household_wealth_stat():
    t, b = S("TNWBSHNO"), S("WFRBSB50215")
    K.update(nw=t.iloc[-1] / 1e6, nw2020=t["2020-01-01"] / 1e6, b50=b.iloc[-1])
    return C.big_stat(P("stat_household_wealth"), f"${K['nw']:.1f}T", "Total net worth of American households, a record",
                      f"The bottom half of households hold {K['b50']:.1f}% of it.",
                      "Federal Reserve Financial Accounts (TNWBSHNO) and Distributional Financial Accounts (WFRBSB50215) via FRED, Q2 2026",
                      kicker="Wealth")


def credit_card_rate():
    c = S("TERMCBCCALLNS")
    c = c[c.index >= "2000-01-01"]
    K.update(apr=c.iloc[-1], apr2021=c["2021"].min())
    return C.lines(P("credit_card_rate"), "Credit card interest rates are near the highest on record",
                   "Average interest rate on credit card accounts, commercial banks",
                   [dict(x=_x(c), y=list(c.values), color=RED)],
                   "Federal Reserve G.19 via FRED (TERMCBCCALLNS), through August 2026",
                   end_labels=False, yfmt="{:.0f}%", xfmt="{:.0f}", ylim=(10, 24),
                   notes=[dict(text=f"2021: {K['apr2021']:.1f}%", xy=(2021.4, K["apr2021"]), xytext=(2011, 17.5), color=BLUE, bold=True),
                          dict(text=f"2026: {c.iloc[-1]:.1f}%", xy=(_x(c)[-1], c.iloc[-1]), xytext=(_x(c)[-1] - 7, 23), color=RED, bold=True)])


def absolute_mobility():
    return C.bars(P("earn_more_than_parents"), "Half of kids born in 1980 out-earned their parents",
                  "Share of children who grew up to earn more than their parents (at age 30), by birth year",
                  ["Born in 1940", "Born in 1980"], [92, 50],
                  "Chetty, Grusky, Hell, Hendren, Manduca and Narang, \"The Fading American Dream\" (Science, 2017), Opportunity Insights",
                  highlight=(1,), fmt="{:.0f}%", ylim=(0, 100), yfmt="{:.0f}%")


def mortgage_stat():
    m = S("MORTGAGE30US")
    now, low = m.iloc[-1], m["2021"].min()
    pay = lambda r: 400000 * (r / 1200) / (1 - (1 + r / 1200) ** -360)
    K.update(mr=now, mr2021=low, mr_diff=pay(now) - pay(low))
    return C.big_stat(P("stat_mortgage_rate"), f"{now:.2f}%", "The average 30-year mortgage rate",
                      f"In January 2021 it was {low:.2f}%.", "Freddie Mac Primary Mortgage Market Survey via FRED (MORTGAGE30US), week of Nov 12, 2026",
                      kicker="Housing")


def long_term_unemployed():
    l = S("LNS13025703")
    l = l[l.index >= "2000-01-01"]
    K.update(ltu=l.iloc[-1], ltu2019=l["2019"].mean())
    return C.lines(P("long_term_unemployed"), "A quarter of the unemployed have been out of work 6+ months",
                   "Share of unemployed Americans out of work 27 weeks or longer",
                   [dict(x=_x(l), y=list(l.values), color=BLUE)],
                   "U.S. Bureau of Labor Statistics via FRED (LNS13025703), through October 2026",
                   end_labels=False, yfmt="{:.0f}%", xfmt="{:.0f}", ylim=(0, 50), shade=[(2007.9, 2009.5, "Recession"), (2020.1, 2020.4, "")],
                   notes=[dict(text=f"2019: {K['ltu2019']:.0f}%", xy=(2019.5, K["ltu2019"]), xytext=(2015.5, 8), color=BLUE, bold=True),
                          dict(text=f"Now: {l.iloc[-1]:.1f}%", xy=(_x(l)[-1], l.iloc[-1]), xytext=(_x(l)[-1] - 3, 40), color=RED, bold=True)])


def interest_paid_stat():
    p = S("B069RC1")
    K.update(pi=p.iloc[-1], pi2021=p["2021"].min())
    return C.big_stat(P("stat_interest_paid"), f"${p.iloc[-1]:.0f}B", "Interest Americans pay each year on non-mortgage debt",
                      f"In 2021 it was about ${K['pi2021']:.0f} billion.",
                      "U.S. Bureau of Economic Analysis via FRED (B069RC1, personal interest payments), October 2026, annual rate",
                      kicker="Debt")


def build():
    ch = dict(mkt=market_vs_gdp(), bw=black_white_earnings(), hv=home_value_stat(), tui=tuition_childcare(),
              intdef=interest_vs_defense(), nw=household_wealth_stat(), apr=credit_card_rate(), mob=absolute_mobility(),
              mr=mortgage_stat(), ltu=long_term_unemployed(), pi=interest_paid_stat(),
              dc=str(OUT / "reshare_rattner_data_centers.png"), spend=str(OUT / "reshare_rattner_spending_income.png"),
              sp=str(OUT / "reshare_rattner_sp500_retirement.png"))
    return ch


def notes(ch):
    k = K
    N = []
    add = lambda pillar, chart, text, why, kind: N.append(dict(pillar=pillar, chart=chart, text=text.strip(),
                                                               why_now=why, source_kind=kind))
    # Mon Dec 14
    add("Incomes", ch["mkt"], f"""
The US stock market is now worth {k['mkt']:.1f} times the size of the entire American economy, the highest ratio on record. At the peak of the dot-com bubble in 2000 it was {k['mkt2000']:.1f} times.

The top 10% of households own most of those stocks, so most of this run-up has landed with the families who were already doing well.""",
        "Fed Financial Accounts Q2 2026 record; owners-vs-workers records were the top performers.", "new chart: Fed Z.1")
    add("Employment", ch["bw"], f"""
The typical Black worker in America earns ${k['b']:,.0f} a week, compared with ${k['w']:,.0f} for the typical white worker, or about {k['bw']:.0f} cents on the dollar. The gap is almost exactly where it was in 2000, when it was {k['bw2000']:.0f} cents.""",
        "BLS Q3 2026; race-gap notes drew replies.", "new chart: BLS CPS")
    # Tue Dec 15
    add("Housing", ch["hv"], f"""
The typical home in America is now worth ${k['hv']:,.0f}, per Zillow. In January 2020 it was ${k['hv2020']:,.0f}.

I hear from a lot of renters who started saving for a down payment around then and have watched the finish line keep moving away from them.""",
        "Zillow ZHVI October 2026; single-number housing stats score well (first-time buyer note: 91).", "big stat: Zillow")
    add("Incomes", ch["dc"], """
Spending on data center construction is up 132% since January 2025, while every other kind of private construction is down 7%, in this chart from @[Steve Rattner](1658881). I'd love to know how much of the jump in electricity bills this year traces back to these buildings.""",
        "Reshare: Rattner (Dec 1), 103 likes / 65 restacks; ties to the electricity note (scored 79).", "reshare: Steve Rattner")
    # Wed Dec 16
    add("Education", ch["tui"], f"""
Since 2000, the cost of tuition and child care in America has gone up {k['CUSR0000SEEB']:.0f}%. Hourly pay for the typical worker is up {k['AHETPI']:.0f}% over the same period, and overall prices are up {k['CPIAUCSL']:.0f}%.

A lot of parents are paying for daycare and saving for college at the same time, and their paychecks haven't kept up with either one.""",
        "CPI October 2026; cost-of-living lines (electricity, groceries) score well.", "new chart: BLS CPI")
    add("Incomes", ch["intdef"], f"""
The federal government now spends ${k['int_now']:.2f} trillion a year on interest on the national debt, more than the ${k['def_now']:.2f} trillion it spends on defense. In 2020, interest cost about ${k['int2020'] * 1000:,.0f} billion.""",
        "BEA Q3 2026; interest passed defense in 2024 and the gap keeps widening.", "new chart: BEA")
    # Thu Dec 17
    add("Incomes", ch["nw"], f"""
American households are now worth a combined ${k['nw']:.1f} trillion, a record and up from ${k['nw2020']:.0f} trillion at the start of 2020. The bottom half of households hold {k['b50']:.1f}% of it.""",
        "Fed Q2 2026 record; wealth-record notes scored 100.", "big stat: Fed")
    add("Incomes", ch["apr"], f"""
The average interest rate on a credit card is now {k['apr']:.1f}%, up from {k['apr2021']:.1f}% in 2021. The families paying it are the ones carrying a balance from month to month, and they're usually the ones with the least cushion to begin with.""",
        "Fed G.19 Q3 2026; near the 2024 record of 21.8%.", "new chart: Fed G.19")
    # Fri Dec 18
    add("Mobility", ch["mob"], """
92% of Americans born in 1940 grew up to earn more than their parents. Among those born in 1980, only half did, according to research from Raj Chetty and his colleagues.

I think about this chart a lot, because the idea that each generation will do better than the last is a big part of how most Americans think about this country.""",
        "Opportunity Insights; mobility notes (Shelby vs Bergen) drew replies.", "new chart: Opportunity Insights")
    add("Incomes", ch["spend"], """
After inflation, Americans' spending is up 3.9% since December 2024 while their incomes are up 2.8%, in this chart from @[Steve Rattner](1658881). With credit cards charging over 21%, I worry about the families covering that gap with a balance they can't pay off.""",
        "Reshare: Rattner (Nov 30), 63 likes / 25 restacks; follows Thursday's credit card note.", "reshare: Steve Rattner")
    # Sat Dec 19
    add("Housing", ch["mr"], f"""
The average 30-year mortgage rate is {k['mr']:.2f}%. In January 2021 it was {k['mr2021']:.2f}%.

On a $400,000 loan, the difference adds up to about ${round(k['mr_diff'], -1):,.0f} more every month.""",
        "Freddie Mac PMMS Nov 12; single-number housing stats score well.", "big stat: Freddie Mac")
    add("Employment", ch["ltu"], f"""
{k['ltu']:.1f}% of unemployed Americans have now been looking for work for six months or longer, up from about {k['ltu2019']:.0f}% in 2019. A long job search drains a family's savings fast, and employers get more hesitant to hire the longer someone has been out of work.""",
        "BLS October 2026; labor market softening.", "new chart: BLS")
    # Sun Dec 20
    add("Incomes", ch["sp"], """
35 cents of every dollar in an S&P 500 index fund now sits in just eight tech companies, per this chart from @[Steve Rattner](1658881). For a lot of families, the index fund in their 401(k) is the only stock they own, so their retirement is riding on the same handful of companies as everyone else's.""",
        "Reshare: Rattner (Dec 1), 59 likes / 34 restacks; pairs with Monday's stock market note.", "reshare: Steve Rattner")
    add("Incomes", ch["pi"], f"""
Americans are now paying ${k['pi']:.0f} billion a year in interest on credit cards, car loans and other non-mortgage debt. In 2021 it was about ${k['pi2021']:.0f} billion.""",
        "BEA October 2026; closes a week of household-debt notes.", "big stat: BEA")
    return N


X_TEXT = {   # shorter versions for X (280 characters)
    "20261214-2": "The US stock market is now worth 3.8 times the size of the entire American economy, the highest ratio on record. At the dot-com peak in 2000 it was 2.1 times.\n\nThe top 10% of households own most of those stocks, so most of this run-up landed with families already doing well.",
    "20261216-2": "Since 2000, the cost of tuition and child care in America is up 195%, while hourly pay is up 138% and overall prices are up 99%.\n\nA lot of parents are paying for daycare and saving for college at the same time, and their paychecks haven't kept up with either.",
    "20261218-2": "92% of Americans born in 1940 grew up to earn more than their parents. Among those born in 1980, only half did, per research from Raj Chetty and colleagues.\n\nThe idea that each generation will do better than the last is a big part of how Americans think about this country.",
    "20261220-2": "35 cents of every dollar in an S&P 500 index fund now sits in eight tech companies, per this chart from @SteveRattner. For a lot of families, the index fund in their 401(k) is the only stock they own, so their retirement rides on the same handful of companies.",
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
    print(f"wrote {len(cal)} notes")
    for c in cal:
        print(c["id"], c["time_et"], "|", c["text"].replace("\n", " / "))


if __name__ == "__main__":
    main()
