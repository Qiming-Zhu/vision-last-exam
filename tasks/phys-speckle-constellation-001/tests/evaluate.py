"""Offline, binary VLE verifier. No free-form code execution or remote calls."""
import argparse
from decimal import Decimal
from fractions import Fraction
import json
import stat
from pathlib import Path


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def invalid_number(_):
    raise ValueError("non-finite number")


def parse(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("expected a regular file")
    with path.open("rb") as stream:
        data = stream.read(8193)
    if len(data) > 8192:
        raise ValueError("answer exceeds 8 KiB")
    return json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_keys,
                      parse_constant=invalid_number, parse_float=Decimal)


def require_keys(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError(f"expected exactly {sorted(keys)}")


def require_array(xs, n):
    if not isinstance(xs, list) or len(xs) != n:
        raise ValueError(f"expected an array of length {n}")


def rational(x):
    if type(x) not in (int, Decimal) or not Decimal(x).is_finite() or not (0 <= x <= 511):
        raise ValueError("expected finite display coordinates")
    if type(x) is Decimal and x.as_tuple().exponent < -8192:
        raise ValueError("invalid numeric precision")
    return Fraction(x)


def score(pred, gt):
    require_keys(pred, {"centers"})
    rows=pred["centers"]
    require_array(rows,17)
    truth=[tuple(Fraction(str(v)) for v in pair) for pair in gt["centers"]]
    # All GT separations exceed 45 px. The closed 8-pixel acceptance disks
    # are disjoint, so every valid prediction can match at most one disk.
    hits=set()
    errors=[]
    for xy in rows:
        require_array(xy,2)
        x,y=map(rational,xy)
        dist,k=min(((x-u)**2+(y-v)**2,j) for j,(u,v) in enumerate(truth))
        if dist <= 64:
            hits.add(k)
        errors.append(float(dist)**.5)
    return {"reward":int(len(hits)==17),"continuous_score":len(hits)/17,
            "distinct_hits":len(hits),"nearest_errors":errors}


def main():
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "report", "reward"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    try:
        report = score(parse(args.pred), gt)
    except (OSError, ValueError, RecursionError, ArithmeticError) as exc:
        report = {"reward": 0, "continuous_score": 0.0, "error": str(exc)[:150]}
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(str(report["reward"]) + "\n", encoding="ascii")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
