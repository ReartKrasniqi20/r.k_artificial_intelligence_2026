"""
Chess rules - board, FEN, legal moves, make / unmake, SAN
=========================================================

A small but complete chess move generator, standard library only.

Representation: a **10x12 mailbox**. The 8x8 board sits inside a frame of
off-board squares, so a sliding piece stops as soon as it steps on OFF and no
bounds checks are needed. Square a8 = 21, h8 = 28, a1 = 91, h1 = 98.

Pieces are integers: positive = White, negative = Black.
    1 pawn, 2 knight, 3 bishop, 4 rook, 5 queen, 6 king, 0 empty, 7 off-board

A move is a tuple ``(frm, to, promo, flag)``:
    promo  0 or the promoted piece type (2..5)
    flag   0 normal, 1 double pawn push, 2 en passant, 3 castling

Legal moves = pseudo-legal moves that don't leave the own king in check
(make the move, test whether the king is attacked, unmake).
"""

EMPTY, PAWN, KNIGHT, BISHOP, ROOK, QUEEN, KING, OFF = 0, 1, 2, 3, 4, 5, 6, 7
WHITE, BLACK = 1, -1

PIECE_CHARS = {PAWN: "p", KNIGHT: "n", BISHOP: "b", ROOK: "r", QUEEN: "q", KING: "k"}
CHAR_PIECES = {c: p for p, c in PIECE_CHARS.items()}
UNICODE = {1: "♙", 2: "♘", 3: "♗", 4: "♖", 5: "♕", 6: "♔",
           -1: "♟", -2: "♞", -3: "♝", -4: "♜", -5: "♛", -6: "♚"}

N, S, E, W = -10, 10, 1, -1
KNIGHT_STEPS = (-21, -19, -12, -8, 8, 12, 19, 21)
BISHOP_DIRS = (N + E, N + W, S + E, S + W)
ROOK_DIRS = (N, S, E, W)
KING_STEPS = ROOK_DIRS + BISHOP_DIRS

# castling-right bits
WK, WQ, BK, BQ = 1, 2, 4, 8
START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"


def sq(file, rank):
    """file 0..7 (a..h), rank 0..7 (1..8) -> mailbox index"""
    return 21 + file + (7 - rank) * 10


def file_of(s):
    return (s % 10) - 1


def rank_of(s):
    return 7 - (s // 10 - 2)


def sq_name(s):
    return "abcdefgh"[file_of(s)] + str(rank_of(s) + 1)


def parse_sq(name):
    return sq("abcdefgh".index(name[0]), int(name[1]) - 1)


ALL_SQUARES = [sq(f, r) for r in range(7, -1, -1) for f in range(8)]

# when a piece leaves / arrives on one of these squares the castling rights shrink
CASTLE_MASK = [15] * 120
CASTLE_MASK[sq(4, 0)] = 15 & ~(WK | WQ)
CASTLE_MASK[sq(7, 0)] = 15 & ~WK
CASTLE_MASK[sq(0, 0)] = 15 & ~WQ
CASTLE_MASK[sq(4, 7)] = 15 & ~(BK | BQ)
CASTLE_MASK[sq(7, 7)] = 15 & ~BK
CASTLE_MASK[sq(0, 7)] = 15 & ~BQ


class Board:
    __slots__ = ("b", "turn", "castling", "ep", "halfmove", "fullmove", "kings", "history")

    def __init__(self, fen=START_FEN):
        self.set_fen(fen)

    # ------------------------------------------------------------------ FEN
    def set_fen(self, fen):
        parts = fen.split()
        if len(parts) < 4:
            raise ValueError("FEN needs at least 4 fields")
        self.b = [OFF] * 120
        self.kings = {WHITE: None, BLACK: None}
        rows = parts[0].split("/")
        if len(rows) != 8:
            raise ValueError("FEN board must have 8 ranks")
        for i, row in enumerate(rows):
            rank, f = 7 - i, 0
            for ch in row:
                if ch.isdigit():
                    for _ in range(int(ch)):
                        self.b[sq(f, rank)] = EMPTY
                        f += 1
                else:
                    if ch.lower() not in CHAR_PIECES or f > 7:
                        raise ValueError(f"bad FEN character {ch!r}")
                    p = CHAR_PIECES[ch.lower()] * (WHITE if ch.isupper() else BLACK)
                    self.b[sq(f, rank)] = p
                    if abs(p) == KING:
                        self.kings[WHITE if p > 0 else BLACK] = sq(f, rank)
                    f += 1
            if f != 8:
                raise ValueError("every FEN rank must have 8 squares")
        if self.kings[WHITE] is None or self.kings[BLACK] is None:
            raise ValueError("both kings must be on the board")
        self.turn = WHITE if parts[1] == "w" else BLACK
        self.castling = 0
        for ch, bit in (("K", WK), ("Q", WQ), ("k", BK), ("q", BQ)):
            if ch in parts[2]:
                self.castling |= bit
        self.ep = None if parts[3] == "-" else parse_sq(parts[3])
        self.halfmove = int(parts[4]) if len(parts) > 4 else 0
        self.fullmove = int(parts[5]) if len(parts) > 5 else 1
        self.history = []

    def fen(self):
        rows = []
        for rank in range(7, -1, -1):
            row, empty = "", 0
            for f in range(8):
                p = self.b[sq(f, rank)]
                if p == EMPTY:
                    empty += 1
                    continue
                if empty:
                    row, empty = row + str(empty), 0
                c = PIECE_CHARS[abs(p)]
                row += c.upper() if p > 0 else c
            rows.append(row + (str(empty) if empty else ""))
        cast = "".join(ch for ch, bit in (("K", WK), ("Q", WQ), ("k", BK), ("q", BQ))
                       if self.castling & bit) or "-"
        ep = sq_name(self.ep) if self.ep else "-"
        return f"{'/'.join(rows)} {'w' if self.turn == WHITE else 'b'} {cast} {ep} {self.halfmove} {self.fullmove}"

    def copy(self):
        return Board(self.fen())

    def __str__(self):
        lines = ["    a   b   c   d   e   f   g   h", "  +" + "---+" * 8]
        for rank in range(7, -1, -1):
            cells = []
            for f in range(8):
                p = self.b[sq(f, rank)]
                c = " " if p == EMPTY else (PIECE_CHARS[abs(p)].upper() if p > 0 else PIECE_CHARS[-p])
                cells.append(f" {c} ")
            lines.append(f"{rank + 1} |" + "|".join(cells) + f"| {rank + 1}")
            lines.append("  +" + "---+" * 8)
        lines.append("    a   b   c   d   e   f   g   h")
        return "\n".join(lines)

    # ------------------------------------------------------------- attacks
    def attacked(self, s, by):
        """Is square s attacked by side `by`?"""
        b = self.b
        # pawns: a white pawn attacks s from s+9 / s+11 (one rank below)
        if by == WHITE:
            if b[s + 9] == PAWN or b[s + 11] == PAWN:
                return True
        else:
            if b[s - 9] == -PAWN or b[s - 11] == -PAWN:
                return True
        kn, ki, bi, ro, qu = KNIGHT * by, KING * by, BISHOP * by, ROOK * by, QUEEN * by
        for d in KNIGHT_STEPS:
            if b[s + d] == kn:
                return True
        for d in KING_STEPS:
            if b[s + d] == ki:
                return True
        for d in BISHOP_DIRS:
            t = s + d
            while b[t] == EMPTY:
                t += d
            if b[t] == bi or b[t] == qu:
                return True
        for d in ROOK_DIRS:
            t = s + d
            while b[t] == EMPTY:
                t += d
            if b[t] == ro or b[t] == qu:
                return True
        return False

    def in_check(self, side=None):
        side = self.turn if side is None else side
        return self.attacked(self.kings[side], -side)

    # ---------------------------------------------------------- move gen
    def pseudo_moves(self):
        b, us = self.b, self.turn
        moves = []
        add = moves.append
        for s in ALL_SQUARES:
            p = b[s]
            if p == EMPTY or (p > 0) != (us > 0):
                continue
            t = abs(p)
            if t == PAWN:
                fwd = N if us == WHITE else S
                start_rank, promo_rank = (1, 7) if us == WHITE else (6, 0)
                one = s + fwd
                if b[one] == EMPTY:
                    if rank_of(one) == promo_rank:
                        for pr in (QUEEN, ROOK, BISHOP, KNIGHT):
                            add((s, one, pr, 0))
                    else:
                        add((s, one, 0, 0))
                        two = one + fwd
                        if rank_of(s) == start_rank and b[two] == EMPTY:
                            add((s, two, 0, 1))
                for d in (fwd + E, fwd + W):
                    c = s + d
                    q = b[c]
                    if q != OFF and q != EMPTY and (q > 0) != (us > 0):
                        if rank_of(c) == promo_rank:
                            for pr in (QUEEN, ROOK, BISHOP, KNIGHT):
                                add((s, c, pr, 0))
                        else:
                            add((s, c, 0, 0))
                    elif c == self.ep:
                        add((s, c, 0, 2))
            elif t == KNIGHT or t == KING:
                for d in (KNIGHT_STEPS if t == KNIGHT else KING_STEPS):
                    c = s + d
                    q = b[c]
                    if q == EMPTY or (q != OFF and (q > 0) != (us > 0)):
                        add((s, c, 0, 0))
                if t == KING:
                    self._castles(s, add)
            else:
                dirs = BISHOP_DIRS if t == BISHOP else ROOK_DIRS if t == ROOK else KING_STEPS
                for d in dirs:
                    c = s + d
                    while True:
                        q = b[c]
                        if q == EMPTY:
                            add((s, c, 0, 0))
                        else:
                            if q != OFF and (q > 0) != (us > 0):
                                add((s, c, 0, 0))
                            break
                        c += d
        return moves

    def _castles(self, s, add):
        b, us = self.b, self.turn
        if us == WHITE and s == sq(4, 0):
            ks, qs, rank = WK, WQ, 0
        elif us == BLACK and s == sq(4, 7):
            ks, qs, rank = BK, BQ, 7
        else:
            return
        them = -us
        if self.castling & ks and b[sq(5, rank)] == EMPTY and b[sq(6, rank)] == EMPTY \
                and b[sq(7, rank)] == ROOK * us \
                and not self.attacked(s, them) and not self.attacked(sq(5, rank), them) \
                and not self.attacked(sq(6, rank), them):
            add((s, sq(6, rank), 0, 3))
        if self.castling & qs and b[sq(3, rank)] == EMPTY and b[sq(2, rank)] == EMPTY \
                and b[sq(1, rank)] == EMPTY and b[sq(0, rank)] == ROOK * us \
                and not self.attacked(s, them) and not self.attacked(sq(3, rank), them) \
                and not self.attacked(sq(2, rank), them):
            add((s, sq(2, rank), 0, 3))

    def legal_moves(self):
        legal = []
        us = self.turn
        for m in self.pseudo_moves():
            self.push(m)
            if not self.attacked(self.kings[us], -us):
                legal.append(m)
            self.pop()
        return legal

    # ------------------------------------------------------ make / unmake
    def push(self, m):
        frm, to, promo, flag = m
        b, us = self.b, self.turn
        piece = b[frm]
        captured = b[to]
        self.history.append((m, captured, self.castling, self.ep, self.halfmove,
                             self.kings[WHITE], self.kings[BLACK]))
        b[to] = piece
        b[frm] = EMPTY
        if flag == 2:  # en passant: the captured pawn is behind `to`
            cap_sq = to + (S if us == WHITE else N)
            captured = b[cap_sq]
            b[cap_sq] = EMPTY
        elif flag == 3:  # castling: move the rook too
            if to > frm:
                b[to - 1], b[to + 1] = b[to + 1], EMPTY
            else:
                b[to + 1], b[to - 2] = b[to - 2], EMPTY
        if promo:
            b[to] = promo * us
        if abs(piece) == KING:
            self.kings[us] = to
        self.castling &= CASTLE_MASK[frm] & CASTLE_MASK[to]
        self.ep = (frm + to) // 2 if flag == 1 else None
        self.halfmove = 0 if (abs(piece) == PAWN or captured) else self.halfmove + 1
        if us == BLACK:
            self.fullmove += 1
        self.turn = -us

    def pop(self):
        m, captured, self.castling, self.ep, self.halfmove, wk, bk = self.history.pop()
        frm, to, promo, flag = m
        b = self.b
        self.turn = us = -self.turn
        if us == BLACK:
            self.fullmove -= 1
        piece = PAWN * us if promo else b[to]
        b[frm] = piece
        if flag == 2:
            b[to] = EMPTY
            b[to + (S if us == WHITE else N)] = -PAWN * us
        else:
            b[to] = captured
            if flag == 3:
                if to > frm:
                    b[to + 1], b[to - 1] = b[to - 1], EMPTY
                else:
                    b[to - 2], b[to + 1] = b[to + 1], EMPTY
        self.kings[WHITE], self.kings[BLACK] = wk, bk

    # ---------------------------------------------------------- game end
    def outcome(self):
        """None while the game goes on, else 'checkmate' / 'stalemate'."""
        if self.legal_moves():
            return None
        return "checkmate" if self.in_check() else "stalemate"

    # ------------------------------------------------------------ notation
    def uci(self, m):
        frm, to, promo, _ = m
        return sq_name(frm) + sq_name(to) + (PIECE_CHARS[promo] if promo else "")

    def parse_uci(self, text):
        for m in self.legal_moves():
            if self.uci(m) == text:
                return m
        raise ValueError(f"illegal move {text}")

    def san(self, m, legal=None):
        """Standard Algebraic Notation of a legal move (e.g. Qxd5+, O-O, exd8=Q#)."""
        frm, to, promo, flag = m
        piece = abs(self.b[frm])
        if flag == 3:
            s = "O-O" if to > frm else "O-O-O"
        else:
            capture = self.b[to] != EMPTY or flag == 2
            if piece == PAWN:
                s = ("abcdefgh"[file_of(frm)] + "x" if capture else "") + sq_name(to)
                if promo:
                    s += "=" + PIECE_CHARS[promo].upper()
            else:
                s = PIECE_CHARS[piece].upper()
                rivals = [o for o in (legal or self.legal_moves())
                          if o[1] == to and o[0] != frm and abs(self.b[o[0]]) == piece]
                if rivals:
                    if all(file_of(o[0]) != file_of(frm) for o in rivals):
                        s += "abcdefgh"[file_of(frm)]
                    elif all(rank_of(o[0]) != rank_of(frm) for o in rivals):
                        s += str(rank_of(frm) + 1)
                    else:
                        s += sq_name(frm)
                s += ("x" if capture else "") + sq_name(to)
        self.push(m)
        if self.in_check():
            s += "#" if not self.legal_moves() else "+"
        self.pop()
        return s

    def san_line(self, moves):
        """SAN for a whole line of moves played from this position (e.g. a PV)."""
        out = []
        for m in moves:
            out.append(self.san(m))
            self.push(m)
        for _ in moves:
            self.pop()
        return out

    def numbered_line(self, moves):
        """'1. Qxd5 Kh6 2. Qe5' / '1... Qxf3+ 2. Kxf3' - the PV as a chess player writes it."""
        sans = self.san_line(moves)
        out, num, turn = [], self.fullmove, self.turn
        for i, s in enumerate(sans):
            if turn == WHITE:
                out.append(f"{num}. {s}")
            else:
                out.append(f"{num}... {s}" if i == 0 else s)
                num += 1
            turn = -turn
        return " ".join(out)


def perft(board, depth):
    """Count leaf nodes of the legal move tree (used to test the move generator)."""
    if depth == 0:
        return 1
    total = 0
    for m in board.legal_moves():
        board.push(m)
        total += perft(board, depth - 1)
        board.pop()
    return total
