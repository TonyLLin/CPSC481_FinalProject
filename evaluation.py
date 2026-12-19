"""Heuristic evaluation function for Ultimate Tic-Tac-Toe (the main contribution).

``evaluate(state, player)`` scores a position from ``player``'s point of view:
large positive = good for ``player``, large negative = good for the opponent.
Every feature is "player minus opponent", so evaluate(s, 'X') == -evaluate(s, 'O').

The textbook's alpha_beta_cutoff_search calls ``eval_fn(state)`` with only the
state, so agents.py wraps this function with the root player (see agents.py).

All weights are hand-set constants. Self-play tuning of them is future work.
"""

from ultimate_ttt import LINES, local_cells

WIN_SCORE = 1000          # value of a won / lost game

# How valuable each small board is to own: centre > corners > edges
# (the centre board is on 4 winning lines, corners on 3, edges on 2).
BOARD_VALUE = (3, 2, 3,
               2, 4, 2,
               3, 2, 3)

W_BOARD_WON = 10          # feature 1: small boards won (x BOARD_VALUE)
W_LARGE_TWO = 15          # feature 2: two claimed boards in a line, third still open
W_LOCAL_TWO = 1           # feature 3: two-in-a-row threat inside an open small board (x BOARD_VALUE)
W_DANGER = 8              # feature 4: mover can win the forced board at once (x BOARD_VALUE)
W_DANGER_GAME = 500       #            ... and that win would finish a line of boards (game over)
W_FREE_MOVE = 3           # feature 5: the mover is sent to a decided board and may play anywhere


def _other(player):
    return 'O' if player == 'X' else 'X'


def evaluate(state, player):
    """Score ``state`` for ``player`` (see module docstring)."""
    if state.utility != 0:                      # someone has won
        return WIN_SCORE if (state.utility > 0) == (player == 'X') else -WIN_SCORE
    if not state.moves:                         # board full: draw
        return 0

    opponent = _other(player)
    winners = state.local_winners
    mover = state.to_move
    mover_sign = 1 if mover == player else -1   # who benefits from "it is my move" features
    score = 0

    # 1. Small boards won, weighted by how many lines the board sits on.
    for i in range(9):
        if winners[i] == player:
            score += W_BOARD_WON * BOARD_VALUE[i]
        elif winners[i] == opponent:
            score -= W_BOARD_WON * BOARD_VALUE[i]

    # 2. Large-board threats: two claimed boards in a line with the third still open.
    for a, b, c in LINES:
        trio = (winners[a], winners[b], winners[c])
        if None in trio:
            if trio.count(player) == 2:
                score += W_LARGE_TWO
            elif trio.count(opponent) == 2:
                score -= W_LARGE_TWO

    # 3. Local threats: two in a row (third cell empty) inside boards still in play.
    for i in range(9):
        if winners[i] is None:
            cells = local_cells(state.board, i)
            for a, b, c in LINES:
                trio = (cells[a], cells[b], cells[c])
                if None in trio:
                    if trio.count(player) == 2:
                        score += W_LOCAL_TWO * BOARD_VALUE[i]
                    elif trio.count(opponent) == 2:
                        score -= W_LOCAL_TWO * BOARD_VALUE[i]

    next_board = state.next_board
    if next_board is not None:
        # 4. Danger: the side to move can win the forced board right away,
        #    i.e. the previous player sent them somewhere bad.
        cells = local_cells(state.board, next_board)
        can_win = any(None in trio and trio.count(mover) == 2
                      for trio in ((cells[a], cells[b], cells[c]) for a, b, c in LINES))
        if can_win:
            ends_game = any(next_board in line and
                            all(winners[j] == mover for j in line if j != next_board)
                            for line in LINES)
            danger = W_DANGER_GAME if ends_game else W_DANGER * BOARD_VALUE[next_board]
            score += mover_sign * danger
    else:
        # 5. Free move: whoever is sent to a decided board may play anywhere, which
        #    is an advantage for them (so a penalty for the player who sent them).
        score += mover_sign * W_FREE_MOVE

    return score


def greedy_eval(state, player):
    """Baseline evaluation: just count small boards won (used by the greedy agent)."""
    if state.utility != 0:
        return WIN_SCORE if (state.utility > 0) == (player == 'X') else -WIN_SCORE
    opponent = _other(player)
    winners = state.local_winners
    return winners.count(player) - winners.count(opponent)
