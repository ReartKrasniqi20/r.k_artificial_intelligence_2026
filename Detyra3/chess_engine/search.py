"""
MiniMax and Alpha-Beta Pruning
==============================

Both algorithms search the game tree to a fixed depth (in plies = half-moves)
and score the leaves with the evaluation function. White is **MAX** (wants a
high score), Black is **MIN** (wants a low score), as in AIMA ch. 5.

    minimax(s)  = eval(s)                              if depth = 0
                = max over moves  minimax(result(s,m)) if White to move
                = min over moves  minimax(result(s,m)) if Black to move

A position without legal moves is checkmate (``±(MATE - ply)``, so a quicker
mate scores higher) or stalemate (0).

**Alpha-Beta** returns the same value but skips branches that cannot change
the decision. ``alpha`` = best value MAX is already sure of on the path to the
root, ``beta`` = best value MIN is sure of. When a MAX node finds a value
``>= beta`` (or a MIN node ``<= alpha``) the rest of its moves are cut off:
the opponent would never let the game reach this node.

Both versions visit the moves in the same order, so they pick the same best
move. ``order=True`` adds move ordering (captures sorted by MVV-LVA, then
promotions, then the rest), which does not change the value but makes the
cut-offs happen earlier.

Every function returns a ``SearchResult`` with the best move, the score, the
principal variation (PV), the nodes explored and the time.

Node counting: **every position the search visits is one node** (the root,
every inner node and every leaf), for both algorithms.
"""

import time

from .board import EMPTY, WHITE, PAWN
from .evaluation import evaluate, MATE, VALUE

INF = float("inf")


class SearchTimeout(Exception):
    pass


class SearchResult:
    def __init__(self, algorithm, depth, side):
        self.algorithm = algorithm
        self.depth = depth
        self.side = side
        self.nodes = 0
        self.leaves = 0
        self.cutoffs = 0
        self.score = None
        self.best = None
        self.pv = []
        self.time = 0.0
        self.root_scores = []  # (move, score) for every root move (MiniMax only: exact values)

    def to_dict(self, board):
        return {
            "algorithm": self.algorithm,
            "depth": self.depth,
            "side": "white" if self.side == WHITE else "black",
            "best_move": board.san(self.best) if self.best else None,
            "best_uci": board.uci(self.best) if self.best else None,
            "score": self.score,
            "score_text": score_text(self.score),
            "pv": board.san_line(self.pv),
            "pv_text": board.numbered_line(self.pv),
            "pv_uci": [board.uci(m) for m in self.pv],
            "nodes": self.nodes,
            "leaves": self.leaves,
            "cutoffs": self.cutoffs,
            "time_ms": round(self.time * 1000, 2),
            "nps": round(self.nodes / self.time) if self.time > 0 else None,
            "root_scores": [{"move": board.san(m), "score": s} for m, s in self.root_scores],
        }


def score_text(score):
    """+0.35 / -1.20 in pawns, or 'mate in N' for mate scores."""
    if score is None:
        return "-"
    if abs(score) > MATE - 1000:
        plies = MATE - abs(score)
        moves = (plies + 1) // 2
        return f"{'+' if score > 0 else '-'}M{moves}"
    return f"{score / 100:+.2f}"


def _terminal_score(board, ply):
    """No legal moves: checkmate (the side to move lost) or stalemate."""
    if board.in_check():
        return -(MATE - ply) if board.turn == WHITE else (MATE - ply)
    return 0


def order_moves(board, moves):
    """Captures first (most valuable victim, then least valuable attacker), then promotions."""
    b = board.b

    def key(m):
        frm, to, promo, flag = m
        victim = b[to]
        k = 0
        if victim != EMPTY:
            k = 10_000 + 10 * VALUE[abs(victim)] - VALUE[abs(b[frm])]
        elif flag == 2:
            k = 10 * VALUE[PAWN] - VALUE[PAWN] + 10_000
        if promo:
            k += VALUE[promo] + 5_000
        return -k

    return sorted(moves, key=key)


class _Searcher:
    def __init__(self, board, result, deadline, order):
        self.board = board
        self.r = result
        self.deadline = deadline
        self.order = order

    def _check_time(self):
        if self.deadline and (self.r.nodes & 1023) == 0 and time.perf_counter() > self.deadline:
            raise SearchTimeout()

    # ---------------------------------------------------------- MiniMax
    def minimax(self, depth, ply):
        """Returns (value, pv) of the current position."""
        r, board = self.r, self.board
        r.nodes += 1
        self._check_time()
        if depth == 0:
            r.leaves += 1
            return evaluate(board), []
        moves = board.legal_moves()
        if not moves:
            r.leaves += 1
            return _terminal_score(board, ply), []
        if self.order:
            moves = order_moves(board, moves)
        maximizing = board.turn == WHITE
        best_v = -INF if maximizing else INF
        best_pv = []
        for m in moves:
            board.push(m)
            v, pv = self.minimax(depth - 1, ply + 1)
            board.pop()
            if ply == 0:
                r.root_scores.append((m, v))
            if (maximizing and v > best_v) or (not maximizing and v < best_v):
                best_v, best_pv = v, [m] + pv
        return best_v, best_pv

    # ------------------------------------------------------- Alpha-Beta
    def alphabeta(self, depth, ply, alpha, beta):
        """Returns (value, pv). The value is exact when alpha < value < beta."""
        r, board = self.r, self.board
        r.nodes += 1
        self._check_time()
        if depth == 0:
            r.leaves += 1
            return evaluate(board), []
        moves = board.legal_moves()
        if not moves:
            r.leaves += 1
            return _terminal_score(board, ply), []
        if self.order:
            moves = order_moves(board, moves)
        best_pv = []
        if board.turn == WHITE:  # MAX node
            v = -INF
            for m in moves:
                board.push(m)
                child, pv = self.alphabeta(depth - 1, ply + 1, alpha, beta)
                board.pop()
                if child > v:
                    v = child
                    if v > alpha:
                        alpha, best_pv = v, [m] + pv
                if v >= beta:  # MIN above will never allow this: beta cut-off
                    r.cutoffs += 1
                    break
            return v, best_pv
        else:  # MIN node
            v = INF
            for m in moves:
                board.push(m)
                child, pv = self.alphabeta(depth - 1, ply + 1, alpha, beta)
                board.pop()
                if child < v:
                    v = child
                    if v < beta:
                        beta, best_pv = v, [m] + pv
                if v <= alpha:  # MAX above will never allow this: alpha cut-off
                    r.cutoffs += 1
                    break
            return v, best_pv


def search(board, depth, algorithm="alphabeta", order=False, time_limit=None):
    """Run one search from `board` (the side to move is board.turn).

    algorithm: 'minimax' or 'alphabeta'.  order: use move ordering.
    time_limit: seconds, raises SearchTimeout when exceeded.
    """
    if depth < 1:
        raise ValueError("depth must be >= 1")
    name = {"minimax": "MiniMax", "alphabeta": "Alpha-Beta"}[algorithm]
    if order:
        name += " + ordering"
    r = SearchResult(name, depth, board.turn)
    deadline = time.perf_counter() + time_limit if time_limit else None
    s = _Searcher(board, r, deadline, order)
    t0 = time.perf_counter()
    if algorithm == "minimax":
        r.score, r.pv = s.minimax(depth, 0)
    else:
        r.score, r.pv = s.alphabeta(depth, 0, -INF, INF)
    r.time = time.perf_counter() - t0
    r.best = r.pv[0] if r.pv else None
    return r
