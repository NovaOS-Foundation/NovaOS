# SPDX-License-Identifier: MIT
"""Relire les séries publiques sans VM. Les journaux d'origine restent privés."""
import json
from pathlib import Path
from statistics import median
import sys


def require(ok, why):
    if not ok:
        raise ValueError(why)


def stats(v):
    m = median(v)
    return dict(n=len(v), minimum=min(v), median=m, maximum=max(v),
                mad=median(abs(x-m) for x in v))


def check(d):
    runs = d["runs"]
    require(len(runs) == len({r["tag"] for r in runs}) == 27, "série")
    for r in [d["arm"], *runs]:
        new = r.get("name", "net3") == "net3"
        require(len(r["cycles"]) == (4 if new else 2), "cycles")
        for i, row in enumerate(r["cycles"]):
            require(row["profil"] == ("TGP", "ALX")[i % 2], "ordre")
            require((row["tx"], row["rx"], row["octets_tx"], row["octets_rx"]) ==
                    (410, 404, 71434, 71066), "dialogue")
            require(row["dialogue_sha256"] == "519f6401499f225b0bb550018737d636512eb542564823bb99d81e86c0f5ca8c"
                    and row["concordance_charge"] == "e284698f63254f24", "contenu")
            a, b, c = row["pages"]
            require(a > b and (a == c if i < 2 else a > c), "pages")
            if new:
                require((row["generation"], row["tx_du"], row["rx_du"], row["cadre"]) ==
                        (10+i, i//2, i//2, "retenu" if i >= 2 else "rendu"), "bail")
            require(sorted(m["utile"] for m in row["mesures"]) == [16]*3 + [256]*3, "charge")

    print("# Mesures Q35 · Q35 measurements\n")
    print("[FR](README.md) · [EN](README.en.md) · [JSON](resultats.json)\n")
    print("Médianes par démarrage en ticks. Δ apparié avec la révision précédente. "
          "MAD = médiane des écarts absolus à la médiane. Débit calculé au temps médian.\n")
    print("Per-boot medians in ticks. Paired Δ from previous revision. "
          "MAD = median absolute deviation from the median. Rate evaluated at median time.\n")
    print("| TCG | Profil | octets / bytes | version | ticks | méd. | MAD | Δ méd. | µs/RTT | B/s/sens |")
    print("|---|---|---:|---|---|---:|---:|---:|---:|---:|")
    for clock, first, count in (("tcg", 0, 6), ("icount", 6, 3)):
        for i, port in enumerate(("TGP", "ALX")):
            for n in (16, 256):
                prev = None
                for name in ("direct", "net2", "net3"):
                    group = [r for r in runs if (r["clock"], r["name"]) == (clock, name)]
                    require([r["tag"] for r in group] ==
                            [f"{j:02}-{name}" for j in range(first, first+count)], "blocs")
                    v = [median(m["ticks"] for m in r["cycles"][i]["mesures"]
                                if m["utile"] == n) for r in group]
                    s = stats(v)
                    t = s["median"]
                    us, rate = 62.5*t, 16000*n/t
                    exp = dict(ticks=v, summary=s, mean_us=us, bytes_per_second=rate)
                    delta = "—"
                    if prev:
                        p, old = prev
                        dv = [x-y for x, y in zip(v, old, strict=True)]
                        delta = f"{median(dv):g}"
                        exp["paired_ticks_vs_"+p] = dict(values=dv, summary=stats(dv))
                    require(exp == d["measurements"][clock][f"{name}-{port}-{n}"], "calcul")
                    print(f"| {clock} | {port} | {n} | {name} | {', '.join(map(str,v))} "
                          f"| {t:g} | {s['mad']:g} | {delta} | {us:g} | {rate:.0f} |")
                    prev = name, v


if __name__ == "__main__":
    check(json.loads(Path(sys.argv[1]).read_text()))
