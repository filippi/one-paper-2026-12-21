"""Private HAL stage. Only aggregated results are read here."""
import os
import json
import csv
from pathlib import Path
from collections import Counter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, LogLocator, MaxNLocator

payload = json.loads((Path(os.environ["INPUT_DIR"]) / "result.json").read_text())
summary = payload["summary"]
pairs = summary["pairs"]
counts = Counter(summary["counts"])
audit = payload.get("audit", {})
labels = ["1–<3", "3–<10", "10–<30", "30–<100", "≥100"]
names = {"S":"Suomi NPP", "1":"NOAA-20", "2":"NOAA-21",
         "F":"MTG", "E":"GOES East", "W":"GOES West"}
order = [v+g for v in "S12" for g in "FEW"]
metrics = ["q25","median","q75","p90","fold","iqr"]
variants = ["t32","offset","t30","single","clean","allRows","recent"]
lines = []
add = lines.append

def label(pair):
    return names[pair[0]]+" VIIRS / "+names[pair[1]]

def fmt(x):
    return "—" if x is None else f"{x:.3g}"

def pct(x):
    return "—" if x is None else f"{100*x:.1f}%"

def ratio(a,b):
    return a/b if b else None

def limits(x, ci):
    return fmt(x) + (f" [{fmt(ci[0])}, {fmt(ci[1])}]" if ci else "")

def write_table(name, rows, extra=()):
    keys = list(dict.fromkeys([*extra, *(k for row in rows for k in row)]))
    with open(name+".csv","w",encoding="utf-8",newline="") as out:
        w = csv.DictWriter(out,fieldnames=keys)
        w.writeheader()
        w.writerows(rows)

def details(z):
    d = {k:z[k] for k in ("c","n","effective","biggest")}
    for i,m in enumerate(metrics):
        if "q" in z:
            d[m] = z["q"][i]
        if "balanced" in z:
            d["equal_"+m] = z["balanced"][i]
        if "ci" in z:
            d["lo_"+m],d["hi_"+m] = z["ci"][i]
    return d

def interval(z,k):
    if "q" not in z:
        return "—"
    sparse = not z["supported"] or (k == 3 and not z["tail"])
    return limits(z["q"][k],None if sparse else z["ci"][k]) + ("*" if sparse else "")

def power_bin(hist, rank):
    total = sum(hist.values())
    if not total:
        return "—"
    cum = 0
    for b,n in sorted((int(k),v) for k,v in hist.items()):
        cum += n
        if cum >= total*rank:
            return f"[{2**b:g}, {2**(b+1):g})"

def coverage(months):
    return (f"{min(months)}–{max(months)}, {len(months)} occupied months" if months
            else "no occupied months")

def checks_cell(z):
    if z is None:
        return "0/0"
    q = z.get("q")
    weak = z["c"] < 50 or z["effective"] < 30
    return (f'{z["c"]}/{z["n"]}' + (f' {fmt(q[4])}' if q else "") + ("*" if weak else ""))

add("# How does the distribution of summed VIIRS FRP / summed geostationary FRP vary with cluster size?")
add("Each window contributes once per pair. All ratios use the named VIIRS sum above the geostationary sum. The measures describe co-detections in the frozen archive. No instrument is a reference truth.")
add("The archive describes MW. No multiplier has been inferred or applied. Interpret absolute ratios, especially for GOES, only conditional on the upstream conversion and timing. A constant factor cancels from Q75/Q25 within a pair. Changes in scale or retrieval across years may change even this spread.")
add("## Coverage and selection")
add(f'Index rows {audit.get("index_rows","unreported")}, reader records {audit.get("records","unreported")}, clusters delivered {counts["clusters"]}. Outside six sources {counts["outsideSix"]}, unusable location in footprint {counts["footprintUnknown"]}, below 1,000 ha {counts["below"]}, at least one pair ever present among eligible clusters {counts["candidate"]}. Coarser than TIX32 records {counts["tooCoarse"]}.')
eligible = [counts["eligible"+str(j)] for j in range(5)]
assert sum(eligible)+sum(counts[k] for k in ("outsideSix","footprintUnknown","below")) == counts["clusters"]
add("Lifetime area uses unique H8 parents across all six sources, including detections without usable power, at 73.7327598 ha per occupied cell. Nominal area is sensitive to detection density, duration, geolocation, source availability and the frozen boundaries. It does not measure burned area.")
add("Eligible clusters in ascending size classes (thousands of ha) " + ", ".join(f"{k} = {n}" for k,n in zip(labels,eligible)) + ".")
add("Monthly presence is based on retained detections. No-match counts include geographic and temporal noncoverage. The archive lacks clear-sky opportunity masks, individual scan IDs, full quality layers, version histories and viewing angles.")
annual = []
monthly = []
for s in "S12FEW":
    months = summary["sources"][s]
    monthly.extend(dict(kind="source records",series=names[s],month=m,count=n) for m,n in sorted(months.items()))
    total,levels,resolution = Counter(), Counter(), Counter()
    years = []
    for key in sorted(summary["profiles"]):
        if key[0]!=s:
            continue
        a,lev,res,hist = summary["profiles"][key]
        total.update(a)
        levels.update(lev)
        resolution.update(res)
        assert sum(hist.values()) == a.get("positive",0)
        years.append(key[1:]+" "+power_bin(hist,0.5))
        annual.append(dict(source=names[s],year=key[1:],**a,levels=json.dumps(lev),
                           resolutions=json.dumps(res),pos_p50_bin=power_bin(hist,.5),
                           pos_p90_bin=power_bin(hist,.9),log2_counts=json.dumps(hist)))
    assert total["records"] == sum(months.values())
    add(f'\n**{names[s]} ({s})** {coverage(months)}. Records {total["records"]}, positive {total["positive"]}, zero {total["zero"]}, negative {total["negative"]}, missing {total["missing"]}. TIX {dict(levels)}, H3 {dict(resolution)}. Nonzero flags {total["flagged"]}, reserved confidence {total["unknown"]}. Confidence 64/127/254/other {total["64"]}/{total["127"]}/{total["254"]}/{total["otherConf"]}. Positive values for scale inspection {total["inspect"]}. Repeats/conflicts in eligible candidates {counts[s+"Repeat"]}/{counts[s+"Conflict"]}.')
    add("Annual median positive stored-power bins " + (", ".join(years) or "unavailable") + ".")
write_table("source_audit",annual,["source","year"])
add("## Reading the comparison")
add("Windows are fixed 512 s UTC bins. Sum finite positive FRP, retaining the largest at the same native cell, interval and source. Zero may mean retrieval failure. Missing and zero-only streams produce no ratio. All recorded native times within the window contribute. Pixel times can differ from nominal slot times.")
add("Spread is Q75/Q25, the factor spanning the middle half. Smaller means narrower on the multiplicative scale. IQR is Q75 minus Q25 in ratio units. These answer different questions when the median changes. Intervals use 499 whole-cluster bootstrap draws per size class and pair, with nominal pointwise 95% coverage. Shared regional conditions and sensor systematics are outside these intervals.")
add("C and N denote clusters and matched windows. Effective C is N² divided by the sum of squared window counts per cluster. Top 10% and max are shares of windows. Equal weights allocate one unit per cluster over its windows. * marks descriptive only, below 50 clusters or 30 effective clusters, and for P90 below 100 or 50 respectively. Under 10 clusters only support is shown.")
add("Checks report C/N and approximate fold spread using one hundred bins per doubling. T32 uses 256 s, shifted uses 512 s displaced by 256 s, T30 uses 1,024 s. Single requires one native interval per side. Clean excludes any unusable power, repeat, flagged, reserved confidence, VIIRS low code or inspect value. All rows keeps repeat positives. Recent covers 2025 onward. These subsets can change composition.")
add("The main contrast compares the largest and smallest supported classes for each pair. A fold contrast below one favors narrowing. Check intervening classes and sensitivity to sampling. Pointwise intervals across nine related comparisons cannot establish a universal threshold.")
matrix, tests, comparison, matching = [], [], [], []
for pair in order:
    info = pairs[pair]
    boxes = info["boxes"]
    C = sum(z["c"] for z in boxes)
    N = sum(z["n"] for z in boxes)
    add(f'\n## {label(pair)}')
    add(f'{C} clusters, {N} matched windows, {coverage(info["months"])}. A cluster may also contribute to other pairs.')
    monthly.extend(dict(kind="matched windows",series=label(pair),month=m,count=n)
                   for m,n in sorted(info["months"].items()))
    eligible_bins = [i for i,z in enumerate(boxes) if z["supported"]]
    for e in info["contrasts"]:
        a,b = e["lo"],e["hi"]
        comparison.append(dict(pair=label(pair),small=labels[a],large=labels[b],fold_ratio=e["fold"],
                               lo=e["ci"][0][0],hi=e["ci"][0][1],iqr_diff=e["change"],
                               diff_lo=e["ci"][1][0],diff_hi=e["ci"][1][1]))
        if a==eligible_bins[0] and b==eligible_bins[-1]:
            lo,hi = e["ci"][0]
            direct = "Narrower at the larger endpoint" if hi<1 else (
                     "Wider at the larger endpoint" if lo>1 else "Direction unresolved")
            equal = boxes[b]["balanced"][4]/boxes[a]["balanced"][4]
            add(f'{labels[b]} vs {labels[a]} thousand ha. {direct} under window weighting. Fold contrast {limits(e["fold"],e["ci"][0])}, equal-cluster estimate {fmt(equal)}, raw IQR difference {limits(e["change"],e["ci"][1])}.')
    if len(eligible_bins)<2:
        add("Too few supported classes to assess narrowing.")
    add("\n|kha|C / N|Eff C|Top 10% / max|Q25–Q75|Median|P90|Fold|IQR|Equal median / fold / P90|")
    add("|---|---|---|---|---|---|---|---|---|---|")
    for j,z in enumerate(boxes):
        q = z.get("q",[None]*6)
        bal = z.get("balanced",[None]*6)
        header = dict(pair=label(pair),kha=labels[j])
        matrix.append(dict(**header,**details(z),top10=z["top10"],supported=z["supported"],tail=z["tail"]))
        au = Counter(z["audit"])
        matching.append(dict(**header,eligible=eligible[j],matched_c=z["c"],matched_n=z["n"],**au))
        for test,item in sorted(z["checks"].items()):
            tests.append(dict(**header,variant=test,**details(item)))
        add(f'|{labels[j]}|{z["c"]} / {z["n"]}|{fmt(z["effective"])}|{pct(z["top10"])} / {pct(z["biggest"])}|{fmt(q[0])}–{fmt(q[2])}|{interval(z,1)}|{interval(z,3)}|{interval(z,4)}|{interval(z,5)}|{fmt(bal[1])} / {fmt(bal[4])} / {fmt(bal[3])}|')
    add("\n|kha|T32|Shifted|T30|Single|Clean|All rows|Recent|")
    add("|---|---|---|---|---|---|---|---|")
    for j,z in enumerate(boxes):
        add("|"+labels[j]+"|"+"|".join(checks_cell(z["checks"].get(t)) for t in variants)+"|")
    add("\nWithin clusters showing both sensors at some point, presence is measured before power filtering. V-only and G-only are unmatched windows. Loss V/G/both means no usable sum on the indicated side. Positions count valid native cell-times. Multiple times are proxies for acquisition multiplicity.")
    add("\n|kha|Both ever C / overlapping C|V-only / G-only / both N|Loss V / G / both|Mean positions V / G|Multi V / G|Partial V / G|Repeats|T30 multi G|")
    add("|---|---|---|---|---|---|---|---|---|")
    for j,z in enumerate(boxes):
        u = Counter(z["audit"])
        n = z["n"]
        add(f'|{labels[j]}|{u["bothEver"]} / {u["overlapC"]}|{u["onlyV"]} / {u["onlyG"]} / {u["both"]}|{u["noVPower"]} / {u["noGPower"]} / {u["bothNoPower"]}|{fmt(ratio(u["positionsV"],n))} / {fmt(ratio(u["positionsG"],n))}|{u["multiV"]} / {u["multiG"]}|{u["partialV"]} / {u["partialG"]}|{u["repeat"]}|{pct(ratio(u["t30MultiG"],u["t30N"]))}|')
    years = sorted({k for z in boxes for k in z["checks"] if k.startswith("year")})
    if years:
        add("\nSupported annual medians / fold by increasing footprint, to check time composition and possible scaling changes.")
        for yr in years:
            cells = []
            for z in boxes:
                x = z["checks"].get(yr)
                cells.append(f'{fmt(x["q"][1])}/{fmt(x["q"][4])}' if x and x["c"]>=50 and x["effective"]>=30 else "—")
            if any(cell!="—" for cell in cells):
                add("- "+yr[4:]+"   "+" · ".join(cells))
write_table("distributions",matrix)
write_table("checks",tests,["pair","kha","variant"])
write_table("contrasts",comparison,["pair","small","large"])
write_table("matching",matching)
write_table("coverage",monthly,["kind","series","month","count"])
add("\n## Limits")
add("Retrieval thresholds, time quantization, scan geometry, cloud, spatial mismatch, unresolved scan overlap, merged fronts and source mix can all affect spread. Identical native keys are only a duplicate proxy. Inspect values (9999, 32767, 65535 or at least 100000 in stored units) are heuristic warnings only. Neither apparent agreement nor a size association validates true total power. A weak size dependence leaves the role of simultaneous active-pixel counts open.")
add("Aggregate tables accompany the figures. Annual medians and alternate windows are diagnostics. Evaluate any scale or timing anomaly before interpreting a pair.")
Path("findings.md").write_text("\n".join(lines)+"\n", encoding="utf-8")

ink, teal, amber, grey = "#173044", "#006e70", "#b45119", "#71818a"
plt.rcParams.update({"font.size":10, "axes.spines.right":False, "axes.spines.top":False,
                     "axes.edgecolor":"#ccd6da","text.color":ink,"axes.titlecolor":ink,
                     "xtick.color":ink,"ytick.color":ink,"font.family":"DejaVu Sans"})
def point(ax,x,y,color,marker,ci=None):
    if ci is not None:
        ax.vlines(x,ci[0],ci[1],lw=1.35,color=color,zorder=3)
        ax.hlines(ci,x-.04,x+.04,color=color,lw=1.2,zorder=3)
    ax.scatter(x,y,s=32,color=color,marker=marker,zorder=4,edgecolors="white",linewidths=.5)

def draw(kind):
    spread = kind=="spread"
    fig,axes = plt.subplots(3,3,figsize=(17,13),sharey=True)
    fig.subplots_adjust(left=.075,right=.985,top=.858,bottom=.112,wspace=.10,hspace=.57)
    fig.text(.073,.959,"Does the middle half of the ratios narrow?" if spread else
             "Summed VIIRS FRP / summed geostationary FRP",size=21,weight="bold")
    fig.text(.074,.924,"Lifetime footprint in thousands of hectares    •    512 s windows    •    Counts below each class give clusters / matched windows",size=12)
    items = ([(teal,"o","All matched windows"),(amber,"D","Equal weight per cluster")] if spread else
             [(teal,"o","Median"),(amber,"^","90th percentile"),("#a4ccca","s","Middle 50%")])
    marks = [Line2D([],[],marker=m,linestyle="None",color=c,label=l,markersize=7) for c,m,l in items]
    marks.append(Line2D([],[],marker="|",linestyle="None",markersize=13,color=ink,label="Thin bars show pointwise 95% cluster intervals"))
    fig.legend(handles=marks,loc="center left",bbox_to_anchor=(.067,.893),frameon=False,ncol=len(marks))
    if not spread:
        axes[0,0].set_yscale("log")
    for idx,p in enumerate(order):
        ax = axes.flat[idx]
        boxes = pairs[p]["boxes"]
        ax.set_title(label(p),fontsize=12,weight="bold",loc="left",pad=9)
        ax.set_xlim(-.48,4.48)
        ax.set_axisbelow(True)
        ax.grid(axis="y",color="#e2ebec",linewidth=.75)
        ax.axhline(1,color=grey,linewidth=.9,ls="--")
        ax.set_xticks(range(5),[f'{labels[j]}\n{z["c"]:,} / {z["n"]:,}' for j,z in enumerate(boxes)],fontsize=8)
        ax.tick_params(axis="x",length=0,pad=7)
        if idx%3==0:
            ax.set_ylabel("Q75 / Q25  (fold)" if spread else "VIIRS / GEO  (log scale)",labelpad=9)
        if not any(z["supported"] for z in boxes):
            ax.text(.5,.53,"Insufficient support",ha="center",va="center",color=grey,
                    transform=ax.transAxes,bbox=dict(facecolor="white",edgecolor="none"))
        for j,z in enumerate(boxes):
            if not z["supported"]:
                continue
            q = z["q"]
            if spread:
                point(ax,j-.09,q[4],teal,"o",z["ci"][4])
                point(ax,j+.09,z["balanced"][4],amber,"D")
            else:
                ax.vlines(j-.07,q[0],q[2],lw=10,color="#a4ccca",zorder=2)
                point(ax,j-.07,q[1],teal,"o",z["ci"][1])
                if z["tail"]:
                    point(ax,j+.12,q[3],amber,"^",z["ci"][3])
    ref = axes[0,0]
    if spread:
        ref.yaxis.set_major_locator(MaxNLocator(nbins=6,min_n_ticks=3))
    else:
        ref.yaxis.set_major_locator(LogLocator(base=10,subs=(1,2,5)))
        ref.yaxis.set_major_formatter(FuncFormatter(lambda v,pos:f"{v:g}"))
        ref.tick_params(axis="y",which="minor",labelleft=False)
    fig.text(.074,.044,("Q75 / Q25 of summed VIIRS FRP / summed GEO FRP. One means no interquartile spread. " if spread else
                        "Dashed line at equal stored power. P90 requires 100 clusters and 50 effective clusters. ")+
             "Blank estimates fall below support limits.",fontsize=11)
    fig.text(.074,.021,"H8 occupancy is a nominal area proxy. Estimates are conditional on co-detection and archived scaling. Historical GOES conversion is unverified.",fontsize=10,color=grey)
    fig.savefig(kind+".png",dpi=160,facecolor="white")
    plt.close(fig)
draw("ratios")
draw("spread")
