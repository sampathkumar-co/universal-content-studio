"""Compare matched first-party observations and public competitor snapshots."""
import argparse
from datetime import datetime
import json
import math
from pathlib import Path
import statistics

PRIVATE_METRICS = ("impressions", "views", "qualified_starts", "completed_views", "shares",
                   "saves", "followers_gained", "avg_watch_seconds")
PUBLIC_METRICS = ("views", "likes", "comments")


def number(row,key):
    value=row.get(key)
    if value is not None and (type(value) not in (int,float) or not math.isfinite(value) or value < 0):
        raise ValueError(f"Bad {key}")
    return value


def age_hours(row):
    published, observed = [datetime.fromisoformat(row[key].replace("Z","+00:00"))
                           for key in ("published_at","observed_at")]
    if published.utcoffset() is None or observed.utcoffset() is None or observed < published:
        raise ValueError("Expected comparable time-zoned publication and observation dates")
    return (observed-published).total_seconds() / 3600


def fraction(n,d):
    return n/d if n is not None and d else None


def compatible(target,row,*,private):
    required = ("platform","format","view_definition")
    if private:
        required += ("distribution","window","funnel_definition")
        if target.get("distribution") not in ("organic","paid"):
            return False
    if any(not target.get(key) or target.get(key) != row.get(key) for key in required):
        return False
    age = age_hours(target)
    age_margin = max(1, age * 0.20)
    left, right = (number(x,"duration_seconds") for x in (target,row))
    return bool(left and right and abs(left-right) <= left * 0.25 and
                abs(age_hours(row)-age) <= age_margin)


def counts(row,fields):
    return {key:number(row,key) for key in fields}


def owned_facts(row):
    m=counts(row,PRIVATE_METRICS)
    views=m["views"]
    return dict(impressions=m["impressions"],views=views,
                start_per_impression=fraction(m["qualified_starts"],m["impressions"]),
                completion_per_start=fraction(m["completed_views"],m["qualified_starts"]),
                avg_watch_fraction=fraction(m["avg_watch_seconds"],number(row,"duration_seconds")),
                shares_per_view=fraction(m["shares"],views),saves_per_view=fraction(m["saves"],views),
                follows_per_view=fraction(m["followers_gained"],views))


def summarize(rows):
    if not rows:
        return {}
    result={}
    for key in rows[0]:
        values=[row[key] for row in rows if row[key] is not None]
        result[key]=dict(n=len(values),median=statistics.median(values) if values else None)
    return result


def retention_curve(row):
    points = row.get("retention", [])
    duration = number(row, "duration_seconds")
    if not points:
        return {}
    if not isinstance(points, list) or len(points) > 120 or not duration:
        raise ValueError("Provide up to 120 retention points and the source duration")
    result = {}
    for point in points:
        second, remaining = (number(point, key) for key in ("seconds", "fraction"))
        if second is None or remaining is None or second > duration or remaining > 2 or second in result:
            raise ValueError("Retention points need unique in-range times and fractions")
        result[second] = remaining
    return result


def find_retention_intervention(target, private, edit_beats):
    curve = retention_curve(target)
    support = number(target, "qualified_starts")
    if not curve or support is None or support < 200 or not target.get("retention_definition"):
        return None
    settings = ("retention_definition", "retention_source")
    cohort = [retention_curve(row) for row in private
              if (number(row, "qualified_starts") or 0) >= 200 and
              all(target.get(k) and target[k] == row.get(k) for k in settings)]
    windows = []
    times = sorted(curve)
    for start, end in zip(times, times[1:]):
        if end - start > 5 or curve[start] == 0:
            continue
        benchmark = [(peer[start]-peer[end])/peer[start] for peer in cohort
                     if start in peer and end in peer and peer[start] > 0]
        if len(benchmark) < 5:
            continue
        actual = (curve[start]-curve[end])/curve[start]
        delta = actual - statistics.median(benchmark)
        if delta >= .08 and actual > 0:
            windows.append((delta, start, end, actual, len(benchmark)))
    if not windows:
        return None
    excess, start, end, loss, count = max(windows)
    beat = next((item.get("purpose") for item in edit_beats
                 if float(item["start"]) <= (start+end)/2 < float(item["end"])), None)
    return {"seconds": [start, end], "observed_loss_fraction": round(loss, 3),
            "excess_loss_fraction": round(excess, 3), "matched_retention_posts": count,
            "qualified_starts": support, "edit_beat": beat,
            "experiment": {"change_one": "Move the next verified payoff or piece of evidence into this window.",
                           "primary_metric": "Viewer loss across the same two timestamps",
                           "guard_metric": "Completion per qualified start",
                           "hold_fixed": ["traffic source", "distribution type", "viewer eligibility", "format", "opening"]}}


def evaluate(payload):
    target=payload["first_party"]
    observations=owned_facts(target)
    matching = [row for row in payload.get("prior_posts",[])
                if row["id"] != target["id"] and compatible(target,row,private=True)]
    target_age = age_hours(target)
    unique = {}
    for row in sorted(matching,key=lambda item:abs(age_hours(item)-target_age)):
        unique.setdefault(row["id"],row)
    private=[owned_facts(row) for row in unique.values()]
    baseline=summarize(private)
    hypotheses=[]
    def ratio(key):
        base=baseline.get(key,{})
        return fraction(observations[key],base.get("median")) if base.get("n",0)>=5 else None
    distribution,start,completion=(ratio(key) for key in
        ("impressions","start_per_impression","completion_per_start"))
    if distribution is not None and distribution < 0.75:
        hypotheses.append({"finding":"Distribution is below the matched median.",
            "check":"Review eligibility, traffic source, audience overlap and publishing window before changing the creative."})
    if start is not None and start < 0.8:
        hypotheses.append({"finding":"Starts per eligible impression are below the matched median.",
            "check":"Test a first-frame visual or title that makes the benefit visible sooner. Hold audience and distribution fixed."})
    if completion is not None and completion < 0.8:
        hypotheses.append({"finding":"Completions per qualified start are below the matched median.",
            "check":"Use the retention curve to locate steep drops, then review the corresponding promise, pause, or transition."})
    if not hypotheses:
        hypotheses.append({"finding":"No threshold was reached with sufficient comparable observations.",
            "check":"Gather a larger matched cohort or the missing impression and retention measurements."})
    peers=[]
    if "public_target" in payload:
        public=payload["public_target"]
        seen=set()
        for row in payload.get("public_competitors",[]):
            identity=(row["platform"],row["id"])
            if identity in seen or identity==(public["platform"],public["id"]) or not compatible(public,row,private=False):
                continue
            seen.add(identity)
            metrics=counts(row,PUBLIC_METRICS)
            peers.append(dict(id=row["id"],source=row.get("source"),age_hours=age_hours(row),
                              **metrics,likes_per_view=fraction(metrics["likes"],metrics["views"]),
                              comments_per_view=fraction(metrics["comments"],metrics["views"])))
    intervention = find_retention_intervention(target, unique.values(), payload.get("edit_beats", []))
    return dict(observed=observations,matched_posts=len(private),owned_baseline=baseline,
                hypotheses=hypotheses,public_peers=peers,
                retention_intervention=intervention,
                limits="Thresholds propose tests and do not establish causality. Public counts cannot reveal competitor reach, recommendation eligibility, retention or sales.")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export",type=Path)
    args=parser.parse_args()
    print(json.dumps(evaluate(json.loads(args.export.read_text(encoding="utf-8-sig"))),indent=2))


if __name__ == "__main__":
    main()
