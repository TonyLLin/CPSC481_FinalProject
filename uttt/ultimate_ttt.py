"""Ultimate Tic-Tac-Toe, built on the textbook ``TicTacToe`` class (aima/games.py).

Rules
-----
* The board is a 3x3 grid of small 3x3 Tic-Tac-Toe boards (9x9 cells in total).
* The cell a player picks *inside* a small board decides which small board the
  opponent must play in next (top-left cell -> top-left board, and so on).
* If that board is already decided (won, or full), the opponent may play in any
  undecided board ("free move").
* Winning a small board claims it. Three claimed boards in a row win the game.
* If every board is decided and nobody has three in a row, the game is a draw.

Coordinates follow the textbook: a move is an (x, y) pair with x = column and
y = row, both from 1 to 9. Small boards are numbered 0..8 in row-major order
(0 = top-left, 4 = centre, 8 = bottom-right).

The textbook's ``TicTacToe.compute_utility`` / ``k_in_row`` are reused to detect
three-in-a-row, both inside a small board and on the large board of claimed
boards.
"""

from collections import namedtuple

from aima.games import TicTacToe

# Same fields as the textbook GameState, plus two extras the search code never
# needs to look at (it only goes through the game object).
#   board         {(x, y): 'X' or 'O'}
#   moves         list of LEGAL moves (already respects the forced-board rule)
#   local_winners tuple of 9 entries: None (undecided), 'X', 'O' or 'D' (drawn)
#   next_board    index of the board the mover must play in, or None (free move)
UTTTState = namedtuple('UTTTState',
                       'to_move, utility, board, moves, local_winners, next_board')

# The 8 winning lines over cells/boards numbered 0..8 in row-major order.
LINES = ((0, 1, 2), (3, 4, 5), (6, 7, 8),
         (0, 3, 6), (1, 4, 7), (2, 5, 8),
         (0, 4, 8), (2, 4, 6))


def board_index(move):
    """Index (0..8) of the small board that contains the cell ``move``."""
    x, y = move
    return ((y - 1) // 3) * 3 + (x - 1) // 3


def target_board(move):
    """Index of the small board the OPPONENT is sent to after ``move``."""
    x, y = move
    return ((y - 1) % 3) * 3 + (x - 1) % 3


def local_cells(board, idx):
    """The 9 cells of small board ``idx`` as a row-major list of None/'X'/'O'."""
    bx, by = idx % 3, idx // 3
    return [board.get((bx * 3 + lx, by * 3 + ly))
            for ly in range(1, 4) for lx in range(1, 4)]


def _local_dict(board, idx):
    """Small board ``idx`` as a textbook-style dict with local 1..3 coordinates."""
    bx, by = idx % 3, idx // 3
    local = {}
    for ly in range(1, 4):
        for lx in range(1, 4):
            mark = board.get((bx * 3 + lx, by * 3 + ly))
            if mark:
                local[(lx, ly)] = mark
    return local


class UltimateTicTacToe(TicTacToe):
    """Ultimate Tic-Tac-Toe; Max (first player) plays 'X', as in the textbook."""

    def __init__(self):
        TicTacToe.__init__(self, 3, 3, 3)  # 3x3, three in a row: reused for both levels
        self.quiet = False  # set True to silence display() (used by evaluate.py)
        moves = [(x, y) for x in range(1, 10) for y in range(1, 10)]
        self.initial = UTTTState(to_move='X', utility=0, board={}, moves=moves,
                                 local_winners=(None,) * 9, next_board=None)

    # actions(), utility() and terminal_test() are inherited from TicTacToe:
    # they only read state.moves / state.utility, which we fill in correctly.

    def result(self, state, move):
        """Play ``move`` for the player to move; an illegal move changes nothing."""
        if move not in state.moves:
            return state
        player = state.to_move
        opponent = 'O' if player == 'X' else 'X'
        board = state.board.copy()
        board[move] = player

        # Did this move decide the small board it was played in?
        idx = board_index(move)
        winners = state.local_winners
        local = _local_dict(board, idx)
        local_move = ((move[0] - 1) % 3 + 1, (move[1] - 1) % 3 + 1)
        status = None
        if self.compute_utility(local, local_move, player) != 0:
            status = player
        elif len(local) == 9:
            status = 'D'
        if status:
            winners = winners[:idx] + (status,) + winners[idx + 1:]

        # Did claiming that board win the whole game?
        utility = 0
        if status == player:
            large = {(i % 3 + 1, i // 3 + 1): w
                     for i, w in enumerate(winners) if w in ('X', 'O')}
            utility = self.compute_utility(large, (idx % 3 + 1, idx // 3 + 1), player)

        # Where may the opponent play next?
        next_board, moves = None, []
        if utility == 0:
            target = target_board(move)
            next_board = target if winners[target] is None else None
            moves = self._legal_moves(board, winners, next_board)
        return UTTTState(opponent, utility, board, moves, winners, next_board)

    def _legal_moves(self, board, winners, next_board):
        """Empty cells in the forced board, or in every undecided board if free."""
        if next_board is not None:
            targets = [next_board]
        else:
            targets = [i for i in range(9) if winners[i] is None]
        moves = []
        for i in targets:
            bx, by = i % 3, i // 3
            for lx in range(1, 4):
                for ly in range(1, 4):
                    cell = (bx * 3 + lx, by * 3 + ly)
                    if cell not in board:
                        moves.append(cell)
        return moves

    def from_board(self, board, to_move='X', last_move=None):
        """Build a state from scratch out of a {(x, y): mark} dict.

        Used by the tests (and handy for experiments). ``last_move`` is the cell
        just played; it decides the forced board. None means a free move.
        """
        winners = []
        for i in range(9):
            cells = local_cells(board, i)
            status = None
            for p in ('X', 'O'):
                if any(all(cells[j] == p for j in line) for line in LINES):
                    status = p
                    break
            if status is None and all(cells):
                status = 'D'
            winners.append(status)
        winners = tuple(winners)
        utility = 0
        for p, value in (('X', 1), ('O', -1)):
            if any(all(winners[j] == p for j in line) for line in LINES):
                utility = value
        next_board, moves = None, []
        if utility == 0:
            if last_move is not None:
                target = target_board(last_move)
                next_board = target if winners[target] is None else None
            moves = self._legal_moves(board, winners, next_board)
        return UTTTState(to_move, utility, dict(board), moves, winners, next_board)

    def winner(self, state):
        """'X' or 'O' if someone has won, 'D' for a finished draw, else None."""
        if state.utility != 0:
            return 'X' if state.utility > 0 else 'O'
        return 'D' if not state.moves else None

    def render(self, state):
        """The board as text. Claimed boards are shown in the footer."""
        lines = ['    1 2 3   4 5 6   7 8 9']
        for y in range(1, 10):
            if y in (4, 7):
                lines.append('    ------+-------+------')
            row = []
            for x in range(1, 10):
                row.append(state.board.get((x, y), '.'))
                if x in (3, 6):
                    row.append('|')
            lines.append('%d   %s' % (y, ' '.join(row)))
        claimed = ' '.join(w if w else '-' for w in state.local_winners)
        lines.append('Boards (row-major): ' + claimed)
        if self.winner(state):
            lines.append('Game over: ' + {'X': 'X wins', 'O': 'O wins',
                                          'D': 'draw'}[self.winner(state)])
        elif state.next_board is None:
            lines.append('%s to move: free choice of board' % state.to_move)
        else:
            lines.append('%s to move: must play in board %d (row %d, col %d)' % (
                state.to_move, state.next_board,
                state.next_board // 3 + 1, state.next_board % 3 + 1))
        return '\n'.join(lines)

    def display(self, state):
        """Print the board (the textbook calls this when a game ends)."""
        if not self.quiet:
            print(self.render(state))
