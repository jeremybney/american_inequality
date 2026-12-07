"""Dec 6 fix for the Dec 7-13 batch, following Jeremy's feedback:
- never compare DC with whole states (the $200K state map did), and
- use more detailed county maps.
Replaces 20261209-2 (GDP per person vs median household income, a per-person vs per-household mismatch)
and 20261212-2 (the $200K state map) with two county maps from ACS 2020-2024 5-year estimates.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import geopandas as gpd

from aiq_notes import charts as C
from aiq_notes.acs import load_county

OUT = ROOT / "charts" / "2026-12-07"
ACS5 = "U.S. Census Bureau, American Community Survey 2020-2024 5-year estimates"


def _names():
    g = gpd.read_file(ROOT / "data" / "geo" / "cb_2023_us_county_20m.shp")
    g["fips"] = (g.STATEFP + g.COUNTYFP).astype(int)
    return g.set_index("fips")[["NAME", "STUSPS"]]


def _f(d, c):
    return d[c].astype(float)


def bachelors():
    d = load_county("b15003", 2024)
    s = sum(_f(d, f"B15003_E0{n}") for n in (22, 23, 24, 25)) / _f(d, "B15003_E001") * 100
    us, c = s.loc[0], s.drop(0)
    c = c[c.index < 72000]
    low = int((c < 15).sum())
    path = C.county_map(str(OUT / "county_bachelors.png"),
                        "Where college graduates live, county by county",
                        "Share of adults 25 and older with a bachelor's degree or higher, 2020-2024",
                        c.to_dict(), f"{ACS5} (Table B15003)",
                        bins=[15, 20, 30, 45], labels=["Under 15%", "15-20%", "20-30%", "30-45%", "45%+"],
                        callouts=[("Arlington, VA: 77%", 51013, 6.0e5, 2.5e5),
                                  ("Starr County, TX: 14%", 48427, -3.0e5, -3.0e5)])
    return path, dict(us=us, arl=c.loc[51013], low=low, n=len(c))


def households_200k():
    d = load_county("b19001", 2024)
    s = _f(d, "B19001_E017") / _f(d, "B19001_E001") * 100
    us, c = s.loc[0], s.drop(0)
    c = c[c.index < 72000]
    low = int((c < 5).sum())
    path = C.county_map(str(OUT / "county_households_200k.png"),
                        "$200K-a-year households are concentrated in a few places",
                        "Share of households with income of $200,000 or more, 2020-2024",
                        c.to_dict(), f"{ACS5} (Table B19001)",
                        bins=[3, 6, 10, 20], labels=["Under 3%", "3-6%", "6-10%", "10-20%", "20%+"],
                        callouts=[("Loudoun, VA: 45%", 51107, 6.0e5, 3.0e5),
                                  ("Santa Clara, CA: 42%", 6085, -3.5e5, -3.5e5)])
    return path, dict(us=us, loudoun=c.loc[51107], low=low, n=len(c))


def main():
    pb, b = bachelors()
    ph, h = households_200k()
    print(b, h)
    texts = {
        "20261209-2": (pb, "Education", f"""
In Arlington County, Virginia, {b['arl']:.0f}% of adults have a bachelor's degree. In {b['low']} counties across America, fewer than 15% do.

The counties with the most college graduates also tend to have the highest-paying jobs.""",
                       "County map (Jeremy asked for more county detail); ACS 5-year.", "map: ACS 5-year counties"),
        "20261212-2": (ph, "Incomes", f"""
In Loudoun County, Virginia, {h['loudoun']:.0f}% of households earn $200,000 or more a year. In {h['low']:,} counties, fewer than 5% do.

About {h['us']:.0f}% of all American households earn that much, and this map shows how concentrated they are in a handful of metro areas.""",
                       "Replaces the $200K state map (DC vs states); ACS 5-year county detail.", "map: ACS 5-year counties"),
    }
    f = ROOT / "calendar" / "2026-12-07.json"
    cal = json.loads(f.read_text())
    for n in cal:
        if n["id"] in texts:
            chart, pillar, text, why, kind = texts[n["id"]]
            n.update(chart=str(Path(chart).relative_to(ROOT)), pillar=pillar, text=text.strip(), why_now=why,
                     source_kind=kind)
            n.pop("x_text", None)
            print(n["id"], len(n["text"]), n["text"].replace("\n", " / "))
    f.write_text(json.dumps(cal, indent=1))


if __name__ == "__main__":
    main()
