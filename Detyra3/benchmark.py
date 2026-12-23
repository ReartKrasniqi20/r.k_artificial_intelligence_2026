"""
Detyra 3 - performance comparison: MiniMax vs Alpha-Beta
========================================================

Runs MiniMax, Alpha-Beta and Alpha-Beta with move ordering on the assignment
position for both scenarios (White to move, Black to move) at increasing
depths, checks that Alpha-Beta returns the same value and best move as
MiniMax, and writes

    results/benchmark.json   every run (best move, score, PV, nodes, time, ...)
    results/comparison.md    the comparison tables (pasted into the README)
    results/nodes.svg        nodes explored per depth (log scale)
    results/time.svg         execution time per depth (log scale)

Usage:
    python3 benchmark.py                     # MiniMax to depth 4, Alpha-Beta to depth 6
    python3 benchmark.py --depth 5 --ab-depth 6
    python3 benchmark.py --charts-only       # redraw tables/charts from results/benchmark.json

Times: a run shorter than 1 s is repeated 3 times and the fastest is kept
(nodes are deterministic, only the time varies).
"""

import argparse
import json
import math
import platform
import sys
from pathlib import Path

from chess_engine.board import Board
from chess_engine.search import search

ENDGAME = "8/5pk1/6p1/3q4/3P4/5Q2/5PK1/8 w - - 0 1"
OUT = Path(__file__).resolve().parent / "results"

ALGOS = [  # key, label, algorithm, ordering
    ("minimax", "MiniMax", "minimax", False),
    ("alphabeta", "Alpha-Beta", "alphabeta", False),
    ("ordered", "Alpha-Beta + ordering", "alphabeta", True),
]
COLORS = {"minimax": "#257de0", "alphabeta": "#f47230", "ordered": "#00b894"}


def fen_for(side):
    parts = ENDGAME.split()
    parts[1] = side
    return " ".join(parts)


def run_one(board, depth, algo, order):
    r = search(board, depth, algo, order)
    best_time = r.time
    if r.time < 1.0:
        for _ in range(2):
            best_time = min(best_time, search(board, depth, algo, order).time)
    r.time = best_time
    return r.to_dict(board)


def run_all(max_depth, ab_depth):
    data = {"fen": ENDGAME, "python": platform.python_version(),
            "machine": platform.processor() or platform.machine(), "runs": []}
    for side, name in (("w", "White to move"), ("b", "Black to move")):
        board = Board(fen_for(side))
        print(f"\n{name}  ({board.fen()})")
        for depth in range(1, ab_depth + 1):
            for key, label, algo, order in ALGOS:
                if key == "minimax" and depth > max_depth:
                    continue
                d = run_one(board, depth, algo, order)
                d["key"] = key
                d["scenario"] = name
                data["runs"].append(d)
                print(f"  depth {depth}  {label:<22} {d['best_move']:<7} {d['score_text']:>7} "
                      f"{d['nodes']:>10,} nodes {d['time_ms']:>10,.1f} ms   {d['pv_text']}", flush=True)
    return data


def check_same(data):
    """Alpha-Beta must give MiniMax's value (and, with the same move order, its best move)."""
    ok = True
    by = {(r["scenario"], r["depth"], r["key"]): r for r in data["runs"]}
    for (scen, depth, key), r in by.items():
        mm = by.get((scen, depth, "minimax"))
        if key == "minimax" or mm is None:
            continue
        r["same_score"] = r["score"] == mm["score"]
        r["same_move"] = r["best_move"] == mm["best_move"]
        if not r["same_score"] or (key == "alphabeta" and not r["same_move"]):
            ok = False
            print(f"MISMATCH {scen} depth {depth} {key}: {r['score']} vs {mm['score']}")
    return ok


def fmt_ms(x):
    return f"{x:,.1f}" if x < 100 else f"{x:,.0f}"


def tables(data):
    out = []
    by = {(r["scenario"], r["depth"], r["key"]): r for r in data["runs"]}
    for scen in ("White to move", "Black to move"):
        rows = [r for r in data["runs"] if r["scenario"] == scen]
        depths = sorted({r["depth"] for r in rows})
        out.append(f"### {scen}\n")
        out.append("| Search Depth | Algorithm | Nodes Explored | Execution Time (ms) | Best Move | Score | Principal Variation |")
        out.append("|:---:|:---|---:|---:|:---:|---:|:---|")
        for d in depths:
            for key, label, _, _ in ALGOS:
                r = by.get((scen, d, key))
                if not r:
                    continue
                out.append(f"| **{d}** | {label} | {r['nodes']:,} | {fmt_ms(r['time_ms'])} | "
                           f"{r['best_move']} | {r['score_text']} | {r['pv_text']} |")
        out.append("")
        out.append(f"**Improvement of Alpha-Beta over MiniMax ({scen})**\n")
        out.append("| Depth | MiniMax nodes | Alpha-Beta nodes | nodes saved | speed-up | + ordering nodes | saved | speed-up | same value & move |")
        out.append("|:---:|---:|---:|---:|---:|---:|---:|---:|:---:|")
        for d in depths:
            mm, ab, od = (by.get((scen, d, k)) for k in ("minimax", "alphabeta", "ordered"))
            if not mm:
                continue
            same = "yes" if ab.get("same_score") and ab.get("same_move") and od.get("same_score") else "NO"
            out.append(
                f"| {d} | {mm['nodes']:,} | {ab['nodes']:,} | {1 - ab['nodes'] / mm['nodes']:.1%} | "
                f"{mm['time_ms'] / ab['time_ms']:.1f}× | {od['nodes']:,} | {1 - od['nodes'] / mm['nodes']:.1%} | "
                f"{mm['time_ms'] / od['time_ms']:.1f}× | {same} |")
        out.append("")
        out.append(f"**Effective branching factor** `b* = nodes(d) / nodes(d-1)` ({scen})\n")
        out.append("| Depth | " + " | ".join(lbl for _, lbl, _, _ in ALGOS) + " |")
        out.append("|:---:|" + "---:|" * len(ALGOS))
        for d in depths[1:]:
            cells = []
            for key, _, _, _ in ALGOS:
                a, b = by.get((scen, d, key)), by.get((scen, d - 1, key))
                cells.append(f"{a['nodes'] / b['nodes']:.1f}" if a and b else "–")
            out.append(f"| {d} | " + " | ".join(cells) + " |")
        out.append("")
    return "\n".join(out)


# ------------------------------------------------------------------ SVG charts
def svg_chart(data, field, title, unit):
    """Two small multiples (White to move / Black to move), log-scale y, one line per algorithm."""
    pw, ph = 360, 270
    left0, top = 80, 86
    gap = 150
    W, H = left0 + 2 * pw + gap + 100, top + ph + 80
    vals = [r[field] for r in data["runs"] if r[field] > 0]
    lo = 10 ** math.floor(math.log10(min(vals)))
    hi = 10 ** math.ceil(math.log10(max(vals)))
    depths = sorted({r["depth"] for r in data["runs"]})
    dmin, dmax = depths[0], depths[-1]
    font = 'font-family="IBM Plex Sans, Helvetica, Arial, sans-serif"'
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<text x="{left0 - 50}" y="30" {font} font-size="17" font-weight="600" fill="#191919">{title}</text>',
         f'<text x="{left0 - 50}" y="50" {font} font-size="12" fill="#666666">'
         f'log scale · position 8/5pk1/6p1/3q4/3P4/5Q2/5PK1/8 · Python {data["python"]}</text>']

    def y_of(v):
        return top + ph - (math.log10(v) - math.log10(lo)) / (math.log10(hi) - math.log10(lo)) * ph

    for pi, scen in enumerate(("White to move", "Black to move")):
        x0 = left0 + pi * (pw + gap)

        def x_of(d):
            return x0 + (d - dmin) / max(1, dmax - dmin) * pw

        s.append(f'<text x="{x0}" y="{top - 10}" {font} font-size="13" font-weight="600" fill="#191919">{scen}</text>')
        e = int(math.log10(lo))
        while 10 ** e <= hi:
            y = y_of(10 ** e)
            s.append(f'<line x1="{x0}" x2="{x0 + pw}" y1="{y:.1f}" y2="{y:.1f}" stroke="#e6e6e6" stroke-width="1"/>')
            lab = f"{10 ** e:,}" if e >= 0 else f"{10 ** e:g}"
            s.append(f'<text x="{x0 - 8}" y="{y + 4:.1f}" text-anchor="end" {font} font-size="11" fill="#666666">{lab}</text>')
            e += 1
        for d in depths:
            s.append(f'<text x="{x_of(d):.1f}" y="{top + ph + 18}" text-anchor="middle" {font} font-size="11" fill="#666666">{d}</text>')
        s.append(f'<text x="{x0 + pw / 2}" y="{top + ph + 38}" text-anchor="middle" {font} font-size="11" fill="#666666">search depth (plies)</text>')
        if pi == 0:
            s.append(f'<text transform="translate({x0 - 62},{top + ph / 2}) rotate(-90)" text-anchor="middle" {font} font-size="11" fill="#666666">{unit}</text>')
        ends = []
        for key, label, _, _ in ALGOS:
            pts = sorted((r["depth"], r[field]) for r in data["runs"] if r["scenario"] == scen and r["key"] == key)
            if not pts:
                continue
            path = " ".join(f"{'M' if i == 0 else 'L'}{x_of(d):.1f},{y_of(v):.1f}" for i, (d, v) in enumerate(pts))
            s.append(f'<path d="{path}" fill="none" stroke="{COLORS[key]}" stroke-width="2" stroke-linejoin="round"/>')
            for d, v in pts:
                s.append(f'<circle cx="{x_of(d):.1f}" cy="{y_of(v):.1f}" r="4" fill="{COLORS[key]}" stroke="#ffffff" stroke-width="2"/>')
            d, v = pts[-1]
            ends.append([y_of(v), x_of(d), label, v])
        # direct labels at the line ends, nudged apart so they don't collide
        ends.sort()
        for i in range(1, len(ends)):
            if ends[i][0] - ends[i - 1][0] < 14:
                ends[i][0] = ends[i - 1][0] + 14
        for y, x, label, v in ends:
            txt = f"{v:,.0f}" if field == "nodes" else (f"{v:,.0f} ms" if v >= 10 else f"{v:.1f} ms")
            s.append(f'<text x="{x + 8:.1f}" y="{y + 4:.1f}" {font} font-size="11" fill="#191919">{txt}</text>')
    # legend
    lx = left0
    for key, label, _, _ in ALGOS:
        s.append(f'<line x1="{lx}" x2="{lx + 18}" y1="{H - 14}" y2="{H - 14}" stroke="{COLORS[key]}" stroke-width="2"/>')
        s.append(f'<circle cx="{lx + 9}" cy="{H - 14}" r="4" fill="{COLORS[key]}" stroke="#ffffff" stroke-width="2"/>')
        s.append(f'<text x="{lx + 24}" y="{H - 10}" {font} font-size="12" fill="#191919">{label}</text>')
        lx += 40 + len(label) * 7
    s.append("</svg>")
    return "\n".join(s)


def write_outputs(data):
    OUT.mkdir(exist_ok=True)
    (OUT / "comparison.md").write_text(tables(data))
    (OUT / "nodes.svg").write_text(svg_chart(data, "nodes", "Nodes explored per search depth", "nodes explored"))
    (OUT / "time.svg").write_text(svg_chart(data, "time_ms", "Execution time per search depth", "time (ms)"))
    print(f"\nwrote {OUT / 'comparison.md'}, nodes.svg, time.svg")


def main():
    p = argparse.ArgumentParser(description="MiniMax vs Alpha-Beta benchmark")
    p.add_argument("--depth", type=int, default=4, help="max depth for MiniMax (and all algorithms)")
    p.add_argument("--ab-depth", type=int, default=6, help="max depth for the two Alpha-Beta versions")
    p.add_argument("--charts-only", action="store_true", help="only redraw from results/benchmark.json")
    args = p.parse_args()

    if args.charts_only:
        data = json.loads((OUT / "benchmark.json").read_text())
    else:
        data = run_all(args.depth, max(args.depth, args.ab_depth))
    ok = check_same(data)
    OUT.mkdir(exist_ok=True)
    (OUT / "benchmark.json").write_text(json.dumps(data, indent=1, ensure_ascii=False))
    write_outputs(data)
    print("Alpha-Beta == MiniMax (value and best move) at every depth:", "yes" if ok else "NO")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
