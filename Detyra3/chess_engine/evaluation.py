"""
Evaluation function
===================

Gives a position a number in **centipawns from White's point of view**
(+100 = White is a pawn ahead, negative = Black is better). MiniMax uses this
at the leaves of the search tree: White is MAX, Black is MIN.

    eval = material + piece-square tables + king safety + positional terms

1. Material        P 100, N 320, B 330, R 500, Q 900 (the king has no price).
2. Piece position  piece-square tables (PST): a bonus or malus for every piece
                   on every square (central knights, advanced pawns, ...).
                   The king has two tables, middlegame (hide behind pawns) and
                   endgame (go to the centre); they are blended by the game
                   phase, which comes from the non-pawn material left.
3. King safety     only matters while the opponent still has a queen or rooks:
                   pawn shield in front of the king, open files next to it,
                   enemy attacks on the squares around the king, enemy queen
                   close to the king (tropism) and being in check.
4. Positional      mobility (number of squares the pieces reach), pawn
                   structure (doubled, isolated, passed pawns that get more
                   valuable the closer they are to promotion), bishop pair and
                   a small tempo bonus for the side to move.

``evaluate(board)`` returns the total. ``breakdown(board)`` returns every term
for both sides (used by the README and the web UI to explain a score).
"""

from .board import (EMPTY, PAWN, KNIGHT, BISHOP, ROOK, QUEEN, KING, OFF, WHITE, BLACK,
                    ALL_SQUARES, KNIGHT_STEPS, BISHOP_DIRS, ROOK_DIRS, KING_STEPS,
                    file_of, rank_of, N, S)

VALUE = {PAWN: 100, KNIGHT: 320, BISHOP: 330, ROOK: 500, QUEEN: 900, KING: 0}
PHASE_WEIGHT = {KNIGHT: 1, BISHOP: 1, ROOK: 2, QUEEN: 4}
MAX_PHASE = 24  # 4 minor + 2x2 rooks + 2x4 queens

MATE = 100_000

# Piece-square tables (Michniewski's "simplified evaluation function"),
# written from White's side, rank 8 first. Black uses the mirrored square.
PST_RAW = {
    PAWN: [
        0, 0, 0, 0, 0, 0, 0, 0,
        50, 50, 50, 50, 50, 50, 50, 50,
        10, 10, 20, 30, 30, 20, 10, 10,
        5, 5, 10, 25, 25, 10, 5, 5,
        0, 0, 0, 20, 20, 0, 0, 0,
        5, -5, -10, 0, 0, -10, -5, 5,
        5, 10, 10, -20, -20, 10, 10, 5,
        0, 0, 0, 0, 0, 0, 0, 0],
    KNIGHT: [
        -50, -40, -30, -30, -30, -30, -40, -50,
        -40, -20, 0, 0, 0, 0, -20, -40,
        -30, 0, 10, 15, 15, 10, 0, -30,
        -30, 5, 15, 20, 20, 15, 5, -30,
        -30, 0, 15, 20, 20, 15, 0, -30,
        -30, 5, 10, 15, 15, 10, 5, -30,
        -40, -20, 0, 5, 5, 0, -20, -40,
        -50, -40, -30, -30, -30, -30, -40, -50],
    BISHOP: [
        -20, -10, -10, -10, -10, -10, -10, -20,
        -10, 0, 0, 0, 0, 0, 0, -10,
        -10, 0, 5, 10, 10, 5, 0, -10,
        -10, 5, 5, 10, 10, 5, 5, -10,
        -10, 0, 10, 10, 10, 10, 0, -10,
        -10, 10, 10, 10, 10, 10, 10, -10,
        -10, 5, 0, 0, 0, 0, 5, -10,
        -20, -10, -10, -10, -10, -10, -10, -20],
    ROOK: [
        0, 0, 0, 0, 0, 0, 0, 0,
        5, 10, 10, 10, 10, 10, 10, 5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        0, 0, 0, 5, 5, 0, 0, 0],
    QUEEN: [
        -20, -10, -10, -5, -5, -10, -10, -20,
        -10, 0, 0, 0, 0, 0, 0, -10,
        -10, 0, 5, 5, 5, 5, 0, -10,
        -5, 0, 5, 5, 5, 5, 0, -5,
        0, 0, 5, 5, 5, 5, 0, -5,
        -10, 5, 5, 5, 5, 5, 0, -10,
        -10, 0, 5, 0, 0, 0, 0, -10,
        -20, -10, -10, -5, -5, -10, -10, -20],
}
KING_MG_RAW = [
    -30, -40, -40, -50, -50, -40, -40, -30,
    -30, -40, -40, -50, -50, -40, -40, -30,
    -30, -40, -40, -50, -50, -40, -40, -30,
    -30, -40, -40, -50, -50, -40, -40, -30,
    -20, -30, -30, -40, -40, -30, -30, -20,
    -10, -20, -20, -20, -20, -20, -20, -10,
    20, 20, 0, 0, 0, 0, 20, 20,
    20, 30, 10, 0, 0, 10, 30, 20]
KING_EG_RAW = [
    -50, -40, -30, -20, -20, -30, -40, -50,
    -30, -20, -10, 0, 0, -10, -20, -30,
    -30, -10, 20, 30, 30, 20, -10, -30,
    -30, -10, 30, 40, 40, 30, -10, -30,
    -30, -10, 30, 40, 40, 30, -10, -30,
    -30, -10, 20, 30, 30, 20, -10, -30,
    -30, -30, 0, 0, 0, 0, -30, -30,
    -50, -30, -30, -30, -30, -30, -30, -50]


def _to_mailbox(raw):
    """Index tables by mailbox square for White; Black reads the mirrored square."""
    white, black = [0] * 120, [0] * 120
    for i, s in enumerate(ALL_SQUARES):  # ALL_SQUARES runs a8..h8, a7..h7, ... = raw order
        white[s] = raw[i]
        f, r = file_of(s), rank_of(s)
        black[s] = raw[(r * 8) + f]  # mirror the rank: black's rank r is white's rank 7-r
    return white, black


PST = {p: _to_mailbox(t) for p, t in PST_RAW.items()}
KING_MG = _to_mailbox(KING_MG_RAW)
KING_EG = _to_mailbox(KING_EG_RAW)

# weights of the king-safety and positional terms (centipawns)
SHIELD_PAWN = 12          # per own pawn in front of the king
OPEN_FILE_NEAR_KING = 15  # per file next to the king without an own pawn
KING_ZONE_ATTACK = 8      # per enemy attack on a square around the king
QUEEN_TROPISM = 4         # per step the enemy queen is closer than 7 (Chebyshev)
IN_CHECK = 25
MOBILITY = {KNIGHT: 4, BISHOP: 4, ROOK: 2, QUEEN: 1}
DOUBLED = 15
ISOLATED = 12
PASSED = [0, 10, 15, 25, 40, 65, 100, 0]  # by ranks advanced (white rank index)
BISHOP_PAIR = 30
TEMPO = 10


def game_phase(b):
    """24 = all pieces on the board (middlegame), 0 = only kings and pawns."""
    ph = 0
    for s in ALL_SQUARES:
        p = b[s]
        if p != EMPTY:
            ph += PHASE_WEIGHT.get(abs(p), 0)
    return min(ph, MAX_PHASE)


def _ray_count(b, s, dirs, side, zone_attacks, zone):
    """Squares a slider on s reaches; also counts hits on the enemy king zone."""
    n = 0
    for d in dirs:
        t = s + d
        while True:
            q = b[t]
            if q == OFF:
                break
            if t in zone:
                zone_attacks[0] += 1
            if q == EMPTY:
                n += 1
            else:
                if (q > 0) != (side > 0):
                    n += 1
                break
            t += d
    return n


def _side_terms(board, side, phase, pawn_files):
    """All the terms of one side, as positive numbers that are good for `side`."""
    b = board.b
    enemy = -side
    ek = board.kings[enemy]
    enemy_zone = {ek + d for d in KING_STEPS} | {ek}
    zone_attacks = [0]
    material = pst = mobility = 0
    bishops = 0
    own_pawns = pawn_files[side]
    enemy_pawns = pawn_files[enemy]
    pawn_struct = 0
    king_sq = board.kings[side]
    pst_idx = 0 if side == WHITE else 1

    for s in ALL_SQUARES:
        p = b[s]
        if p == EMPTY or (p > 0) != (side > 0):
            continue
        t = abs(p)
        material += VALUE[t]
        if t == KING:
            mg, eg = KING_MG[pst_idx][s], KING_EG[pst_idx][s]
            pst += (mg * phase + eg * (MAX_PHASE - phase)) // MAX_PHASE
            continue
        pst += PST[t][pst_idx][s]
        if t == PAWN:
            f, r = file_of(s), rank_of(s)
            adv = r if side == WHITE else 7 - r
            # passed: no enemy pawn in front on the same or the adjacent files
            passed = True
            for ef in (f - 1, f, f + 1):
                for er in enemy_pawns.get(ef, ()):
                    if (side == WHITE and er > r) or (side == BLACK and er < r):
                        passed = False
            if passed:
                pawn_struct += PASSED[adv]
            if not own_pawns.get(f - 1) and not own_pawns.get(f + 1):
                pawn_struct -= ISOLATED
            # pawns attacking the enemy king zone
            for d in ((N + 1, N - 1) if side == WHITE else (S + 1, S - 1)):
                if s + d in enemy_zone:
                    zone_attacks[0] += 1
        elif t == KNIGHT:
            n = 0
            for d in KNIGHT_STEPS:
                q = b[s + d]
                if q == OFF:
                    continue
                if s + d in enemy_zone:
                    zone_attacks[0] += 1
                if q == EMPTY or (q > 0) != (side > 0):
                    n += 1
            mobility += MOBILITY[KNIGHT] * n
        else:
            bishops += t == BISHOP
            dirs = BISHOP_DIRS if t == BISHOP else ROOK_DIRS if t == ROOK else KING_STEPS
            mobility += MOBILITY[t] * _ray_count(b, s, dirs, side, zone_attacks, enemy_zone)

    for f, ranks in own_pawns.items():
        if len(ranks) > 1:
            pawn_struct -= DOUBLED * (len(ranks) - 1)
    if bishops >= 2:
        pawn_struct += BISHOP_PAIR

    # king safety of `side`: only while the enemy can still attack it
    enemy_attackers = sum(1 for s in ALL_SQUARES if b[s] in (QUEEN * enemy, ROOK * enemy))
    safety = 0
    if enemy_attackers:
        kf, kr = file_of(king_sq), rank_of(king_sq)
        fwd = 1 if side == WHITE else -1
        shield = 0
        for f in (kf - 1, kf, kf + 1):
            if 0 <= f <= 7:
                ranks = own_pawns.get(f, ())
                if any(0 < (r - kr) * fwd <= 2 for r in ranks):
                    shield += 1
                if not ranks:
                    safety -= OPEN_FILE_NEAR_KING
        safety += SHIELD_PAWN * shield
        # enemy queen close to our king
        for s in ALL_SQUARES:
            if b[s] == QUEEN * enemy:
                dist = max(abs(file_of(s) - kf), abs(rank_of(s) - kr))
                safety -= QUEEN_TROPISM * max(0, 7 - dist)
        if board.attacked(king_sq, enemy):
            safety -= IN_CHECK
        # scale by how much attacking material the enemy has left
        safety = safety * min(enemy_attackers + 1, 3) // 3

    return {"material": material, "pst": pst, "mobility": mobility,
            "pawns": pawn_struct, "safety": safety, "zone_attacks": zone_attacks[0],
            "enemy_attackers": enemy_attackers}


def _pawn_files(b):
    files = {WHITE: {}, BLACK: {}}
    for s in ALL_SQUARES:
        p = b[s]
        if p == PAWN:
            files[WHITE].setdefault(file_of(s), []).append(rank_of(s))
        elif p == -PAWN:
            files[BLACK].setdefault(file_of(s), []).append(rank_of(s))
    return files


def breakdown(board):
    """Every term for White and Black, and the total (White's point of view)."""
    phase = game_phase(board.b)
    pf = _pawn_files(board.b)
    w = _side_terms(board, WHITE, phase, pf)
    bl = _side_terms(board, BLACK, phase, pf)
    # attacks on the enemy king zone count against the enemy's king safety
    if w["enemy_attackers"]:
        w["safety"] -= KING_ZONE_ATTACK * bl["zone_attacks"]
    if bl["enemy_attackers"]:
        bl["safety"] -= KING_ZONE_ATTACK * w["zone_attacks"]
    terms = {}
    for k in ("material", "pst", "safety", "mobility", "pawns"):
        terms[k] = {"white": w[k], "black": bl[k], "diff": w[k] - bl[k]}
    tempo = TEMPO if board.turn == WHITE else -TEMPO
    terms["tempo"] = {"white": TEMPO if board.turn == WHITE else 0,
                      "black": TEMPO if board.turn == BLACK else 0, "diff": tempo}
    total = sum(t["diff"] for t in terms.values())
    return {"phase": phase, "terms": terms, "total": total}


def evaluate(board):
    """Static evaluation in centipawns, + is good for White."""
    return breakdown(board)["total"]
