"""Build story/data.js from the two CSVs in story/data/."""
import csv
import json
import os
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
STORY = HERE

bloom = {}
with open(os.path.join(STORY, "data", "kyoto-full-flowering.csv"), encoding="utf-8") as f:
    for r in csv.DictReader(f):
        if r["full_flowering_date"]:
            bloom[int(r["year"])] = int(float(r["full_flowering_date"]))

temp = {}
with open(os.path.join(STORY, "data", "japan-monthly-temperature-era5.csv"), encoding="utf-8") as f:
    for r in csv.DictReader(f):
        temp[r["month"]] = float(r["temperature_2m"])

years = sorted(bloom)
# centred 51-year rolling mean of available observations (needs >= 10 obs)
roll = []
for y in range(years[0], years[-1] + 1):
    w = [bloom[k] for k in range(y - 25, y + 26) if k in bloom]
    if len(w) >= 10:
        roll.append([y, round(st.mean(w), 2)])

pairs = []
for y in range(1940, 2027):
    if y in bloom and f"{y}-03" in temp:
        pairs.append([y, round(temp[f"{y}-03"], 3), bloom[y]])
xs = [p[1] for p in pairs]
ys = [p[2] for p in pairs]
mx, my = st.mean(xs), st.mean(ys)
sxy = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
sxx = sum((a - mx) ** 2 for a in xs)
syy = sum((b - my) ** 2 for b in ys)
slope = sxy / sxx
r = sxy / (sxx * syy) ** 0.5

early = sorted(bloom.items(), key=lambda kv: (kv[1], kv[0]))[:10]
t_old = st.mean(temp[f"{y}-03"] for y in range(1940, 1970))
t_new = st.mean(temp[f"{y}-03"] for y in range(1997, 2027))
b_old = st.mean(bloom[y] for y in range(1940, 1970) if y in bloom)
b_new = st.mean(bloom[y] for y in range(1997, 2027) if y in bloom)
pre1850 = [bloom[y] for y in years if y < 1850]

stats = {
    "n": len(bloom),
    "first": years[0],
    "last": years[-1],
    "slope": round(slope, 2),
    "intercept": round(my - slope * mx, 2),
    "r": round(r, 3),
    "n_pairs": len(pairs),
    "early10": [[y, d] for y, d in early],
    "t_old": round(t_old, 2),
    "t_new": round(t_new, 2),
    "b_old": round(b_old, 1),
    "b_new": round(b_new, 1),
    "pred_shift": round(slope * (t_new - t_old), 1),
    "obs_shift": round(b_new - b_old, 1),
    "pre1850_mean": round(st.mean(pre1850), 1),
    "latest": max(bloom.items(), key=lambda kv: kv[1]),
}

out = {
    "bloom": [[y, bloom[y]] for y in years],
    "roll": roll,
    "pairs": pairs,
    "stats": stats,
}
with open(os.path.join(STORY, "data.js"), "w", encoding="utf-8") as f:
    f.write("window.STORY_DATA = " + json.dumps(out, separators=(",", ":")) + ";\n")
print(json.dumps(stats, indent=1))
