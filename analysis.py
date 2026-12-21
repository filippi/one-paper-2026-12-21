def band(area):
    return int(area >= 3000) + int(area >= 10000) + int(area >= 30000) + int(area >= 100000)


def measures(q):
    return q + [q[2] / q[0], q[2] - q[0]]


def by_weight(ordered, weights, total):
    cut = [total * v / 100 for v in (25, 50, 75, 90)]
    s = 0
    q = []
    for value, j in ordered:
        s += weights[j]
        while s >= cut[len(q)]:
            q.append(value)
            if len(q) == 4:
                return measures(q)
    raise ValueError("Insufficient mass")


def intervals(rows):
    # Central percentile limits on cluster resamples
    m = len(rows)
    out = []
    for col in zip(*rows):
        v = sorted(col)
        out.append([v[(m - 1) // 40], v[m - 1 - (m - 1) // 40]])
    return out


def describe(fires, seed):
    c = len(fires)
    sizes = [len(v) for v in fires]
    n = sum(sizes)
    eff = n * n / sum(x*x for x in sizes) if c else 0
    out = dict(c=c, n=n, effective=eff, biggest=max(sizes)/n if c else None,
               top10=sum(sorted(sizes, reverse=True)[:(c+9)//10])/n if c else None,
               supported=c >= 50 and eff >= 30, tail=c >= 100 and eff >= 50)
    draws = []
    if c < 10:
        return out, draws
    xy = sorted((x, i) for i, row in enumerate(fires) for x in row)
    out["q"] = measures([xy[(n*k-1)//100][0] for k in (25,50,75,90)])
    # Give each cluster unit mass, distributed over its contributing windows
    weights = [1.0/m for m in sizes]
    out["balanced"] = by_weight(xy, weights, c)
    if not out["supported"]:
        return out, draws
    # Ordinary nonparametric cluster bootstrap. Park-Miller generator, multiplier 48271.
    # Sample c cluster indices with replacement, preserving each cluster's entire vector.
    for b in range(499):
        freq = [0] * c
        total = 0
        for j in range(c):
            seed = (48271 * seed) % 2147483647
            k = ((seed - 1) * c) // 2147483646
            freq[k] += 1
            total += sizes[k]
        draws.append(by_weight(xy, freq, total))
    out["ci"] = intervals(draws)
    return out, draws


def summarize(fires, pair_index):
    boxes = []
    comparisons = []
    draws = {}
    for i in range(5):
        d, sims = describe(fires[i], 27823 + 3571 * pair_index + 127 * i)
        boxes.append(d)
        if sims:
            draws[i] = sims
    # Disjoint sets of clusters by lifetime area. Paired replicate indices
    # use separate streams. Contrast larger/smaller fold spread, and raw IQR difference.
    for lo in draws:
        for hi in draws:
            if hi <= lo:
                continue
            x, y = boxes[lo]["q"], boxes[hi]["q"]
            delta = [[b[4]/a[4], b[5]-a[5]] for a,b in zip(draws[lo],draws[hi])]
            comparisons.append(dict(lo=lo, hi=hi, fold=y[4]/x[4],
                                    change=y[5]-x[5], ci=intervals(delta)))
    return dict(boxes=boxes, contrasts=comparisons)


def add_check(checks, label, ratios):
    if not ratios:
        return
    if label not in checks:
        checks[label] = [0, 0, 0, 0, Counter()]
    z = checks[label]
    z[0] += 1
    z[1] += len(ratios)
    z[2] += len(ratios)**2
    z[3] = max(z[3], len(ratios))
    bins = z[4]
    for v in ratios:
        bins[math.floor(100 * math.log2(v))] += 1


def check_summary(z):
    c, n, ss, largest, bins = z
    out = dict(c=c, n=n, effective=n*n/ss, biggest=largest/n)
    if c >= 10:
        q = []
        cum = 0
        for key in sorted(bins):
            cum += bins[key]
            while len(q) < 4 and 100*cum >= n*(25,50,75,90)[len(q)]:
                q.append(2**((key+0.5)/100))
        out["q"] = measures(q)
    return out


def value_profile(table, s, year, p, conf, flags, level, r):
    # Counts and coarse positive-value distribution for a source year.
    key = (s,year)
    if key not in table:
        table[key] = [Counter(), Counter(), Counter(), Counter()]
    a, lev, res, bins = table[key]
    a["records"] += 1
    lev[level] += 1
    res[r] += 1
    if conf == 255 or conf is None:
        a["unknown"] += 1
    elif conf in (64,127,254):
        a[conf] += 1
    else:
        a["otherConf"] += 1
    if flags:
        a["flagged"] += 1
    if p is None or not math.isfinite(p):
        a["missing"] += 1
    elif p < 0:
        a["negative"] += 1
    elif p == 0:
        a["zero"] += 1
    else:
        a["positive"] += 1
        bins[math.floor(math.log2(p))] += 1
        if p == int(p):
            a["integral"] += 1
        if p in (9999, 32767, 65535) or p >= 100000:
            a["inspect"] += 1


def collect(seq, profiles, months, calendar, counts):
    rows = []
    cells = set()
    seen = set()
    bad = False
    for t,s,p,h,conf,flags,level in seq:
        if s not in ("S","1","2","F","E","W"):
            continue
        day = t // 86400
        if day not in calendar:
            u = utc(t)
            calendar[day] = (u.year, u.year*100 + u.month)
        year, month = calendar[day]
        months[s][month] += 1
        x = int(h,16)
        r = (x >> 52) & 15
        value_profile(profiles,s,year,p,conf,flags,level,r)
        # Mode 1, valid base and at least eight digits. A prefix is enough
        # for equality at fixed res 8. Drop the resolution bits and digits 9..15.
        if x >> 56 != 8 or ((x >> 45) & 127) > 121 or r < 8:
            bad = True
            counts["badLocation"] += 1
            continue
        cells.add((x >> 21) & 2147483647)
        seen.add(s)
        if level < 32:
            counts["tooCoarse"] += 1
            continue
        rows.append((t,s,p,x,conf,flags,level))
    return rows,cells,seen,bad


def accumulate(rows, counts):
    # Reserve one value per source, native interval and native position.
    # A missing retrieval never overrides a positive retrieval.
    groups = {}
    for t,s,p,x,conf,flags,level in rows:
        key = (s,t,level)
        if key not in groups:
            groups[key] = [{},0.0,0,0,0]
        g = groups[key]
        cells = g[0]
        if (flags or conf is None or conf == 255 or (s in "S12" and conf == 64)
                or (p is not None and (p in (9999,32767,65535) or p >= 100000))):
            g[3] = 1
        if p is None or not math.isfinite(p) or p <= 0:
            g[2] = 1
            p = 0.0
        g[1] += p
        if x in cells:
            counts[s+"Repeat"] += 1
            if cells[x] != p:
                counts[s+"Conflict"] += 1
            g[4] = 1
            p = max(p,cells[x])
        cells[x] = p
    native = {s:[] for s in "S12FEW"}
    for key,g in groups.items():
        s,t,level = key
        v,raw,loss,quality,rep = g
        n = sum(p>0 for p in v.values())
        native[s].append((t,math.fsum(v.values()),raw,n,loss,quality,rep))
    return native


def group_windows(native, width, shift):
    bins = {}
    for t,p,raw,n,loss,quality,rep in native:
        i = (t-shift)//width
        if i not in bins:
            bins[i] = [0.0,0.0,0,0,0,0,0,t]
        g = bins[i]
        g[0] += p
        g[1] += raw
        g[2] += n
        g[3] += loss
        g[4] += quality
        g[5] += rep
        g[6] += 1
    return bins


def alternate(v, g, checks, label, stat):
    ratios = []
    for i in v.keys() & g.keys():
        a,b = v[i],g[i]
        if a[0] > 0 and b[0] > 0:
            ratios.append(a[0]/b[0])
            stat[label+"N"] += 1
            if b[6] > 1:
                stat[label+"MultiG"] += 1
    add_check(checks,label,ratios)

def primary(v,g,stat,checks,fires,coverage,calendar):
    common = v.keys() & g.keys()
    stat["bothEver"] += 1
    stat["onlyV"] += len(v)-len(common)
    stat["onlyG"] += len(g)-len(common)
    stat["both"] += len(common)
    if not common:
        return
    stat["overlapC"] += 1
    values = []
    controls = defaultdict(list)
    for i in common:
        a,b = v[i],g[i]
        if a[0] <= 0 or b[0] <= 0:
            if a[0] <= 0 and b[0] <= 0:
                stat["bothNoPower"] += 1
            elif a[0] <= 0:
                stat["noVPower"] += 1
            else:
                stat["noGPower"] += 1
            continue
        r = a[0]/b[0]
        values.append(r)
        stamp = i*512
        day = stamp//86400
        if day not in calendar:
            u = utc(stamp)
            calendar[day] = (u.year, u.year*100 + u.month)
        year, month = calendar[day]
        coverage[str(month)] += 1
        controls["year"+str(year)].append(r)
        if year >= 2025:
            controls["recent"].append(r)
        if a[6] == 1 and b[6] == 1:
            controls["single"].append(r)
        if not (a[3] or b[3] or a[4] or b[4] or a[5] or b[5]):
            controls["clean"].append(r)
        controls["allRows"].append(a[1]/b[1])
        stat["sameNative"] += int(a[6]==1 and b[6]==1 and a[7]==b[7])
        stat["positionsV"] += a[2]
        stat["positionsG"] += b[2]
        stat["multiV"] += int(a[6]>1)
        stat["multiG"] += int(b[6]>1)
        stat["partialV"] += int(a[3]>0)
        stat["partialG"] += int(b[3]>0)
        stat["repeat"] += int(a[5]+b[5]>0)
        stat["quality"] += int(a[4]+b[4]>0)
        stat["tinyG"] += int(b[0]<1)
        stat["vSinglePos"] += int(a[2]==1)
        stat["gSinglePos"] += int(b[2]==1)
    if values:
        fires.append(values)
        for label,seq in controls.items():
            add_check(checks,label,seq)


def analyze(events,emit):
    pairs = [s+g for s in "S12" for g in "FEW"]
    profiles = {}
    calendar = {}
    months = {s:Counter() for s in "S12FEW"}
    counts = Counter()
    flags = {p:[Counter() for i in range(5)] for p in pairs}
    fires = {p:[[] for i in range(5)] for p in pairs}
    checks = {p:[{} for i in range(5)] for p in pairs}
    covered = {p:Counter() for p in pairs}
    for _,seq in events:
        counts["clusters"] += 1
        rows,cells,seen,bad = collect(seq,profiles,months,calendar,counts)
        if bad:
            counts["footprintUnknown"] += 1
            continue
        if not seen:
            counts["outsideSix"] += 1
            continue
        area = len(cells)*73.7327598
        if area < 1000:
            counts["below"] += 1
            continue
        j = band(area)
        counts["eligible"+str(j)] += 1
        active = []
        for p in pairs:
            s,g = p[0],p[1]
            if s in seen and g in seen:
                active.append(p)
            elif s in seen:
                flags[p][j]["onlyVc"] += 1
            elif g in seen:
                flags[p][j]["onlyGc"] += 1
            else:
                flags[p][j]["neitherC"] += 1
        if not active:
            continue
        del cells
        counts["candidate"] += 1
        native = accumulate(rows,counts)
        del rows
        for width, shift, label in ((512,0,"main"),(256,0,"t32"),(1024,0,"t30"),(512,256,"offset")):
            windows = {s:group_windows(native[s],width,shift) for s in seen}
            for p in active:
                v,g = windows[p[0]],windows[p[1]]
                st,ch = flags[p][j],checks[p][j]
                if label == "main":
                    primary(v,g,st,ch,fires[p][j],covered[p],calendar)
                else:
                    alternate(v,g,ch,label,st)
        del windows
        del native
    answer = {}
    for k,p in enumerate(pairs):
        info = summarize(fires[p],k)
        for j in range(5):
            box = info["boxes"][j]
            audit = flags[p][j]
            assert box["n"] + audit["bothNoPower"] + audit["noVPower"] + audit["noGPower"] == audit["both"]
            assert audit["bothEver"]+audit["onlyVc"]+audit["onlyGc"]+audit["neitherC"] == counts["eligible"+str(j)]
            assert audit["bothEver"] >= audit["overlapC"] >= box["c"]
            box["audit"] = dict(audit)
            box["checks"] = {name:check_summary(z) for name,z in checks[p][j].items()}
        assert sum(covered[p].values()) == sum(b["n"] for b in info["boxes"])
        info["months"] = dict(covered[p])
        answer[p] = info
        fires[p] = []
    return dict(pairs=answer, counts=dict(counts), sources={s:{str(k):n for k,n in m.items()} for s,m in months.items()},
                profiles={key[0]+str(key[1]):[{str(k):v for k,v in a.items()} for a in rec]
                          for key,rec in profiles.items()})
