"""Tests for the Ultimate Tic-Tac-Toe engine and evaluation function.

Run with:  python -m unittest test_engine -v
"""

import random
import unittest

from aima.games import random_player
from evaluation import evaluate, WIN_SCORE
from ultimate_ttt import UltimateTicTacToe, LINES, board_index, target_board


def fill_board(board, idx, marks):
    """Put ``marks`` ({local (lx, ly) 1..3: 'X'/'O'}) into small board ``idx``."""
    bx, by = idx % 3, idx // 3
    for (lx, ly), m in marks.items():
        board[(bx * 3 + lx, by * 3 + ly)] = m


TOP_ROW = {(1, 1): 'X', (2, 1): 'X', (3, 1): 'X'}
TOP_ROW_O = {(1, 1): 'O', (2, 1): 'O', (3, 1): 'O'}


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.game = UltimateTicTacToe()
        self.game.quiet = True

    def test_initial_state(self):
        s = self.game.initial
        self.assertEqual(s.to_move, 'X')
        self.assertEqual(len(self.game.actions(s)), 81)
        self.assertIsNone(s.next_board)
        self.assertFalse(self.game.terminal_test(s))

    def test_move_forces_opponent_into_matching_board(self):
        g = self.game
        s = g.result(g.initial, (3, 1))          # top-right cell of board 0
        self.assertEqual(s.to_move, 'O')
        self.assertEqual(s.next_board, 2)         # -> top-right board
        self.assertTrue(all(board_index(m) == 2 for m in g.actions(s)))
        self.assertEqual(len(g.actions(s)), 9)
        s = g.result(s, (8, 2))                   # centre cell of board 2 (the forced board)
        self.assertEqual(s.next_board, 4)         # -> centre board

    def test_illegal_move_changes_nothing(self):
        g = self.game
        s = g.result(g.initial, (3, 1))           # O must now play in board 2
        self.assertIs(g.result(s, (1, 1)), s)

    def test_small_board_win(self):
        g = self.game
        board = {}
        fill_board(board, 4, {(1, 1): 'X', (2, 1): 'X'})   # X has two on top row of board 4
        board[(2, 2)] = 'O'            # O just played local centre of board 0 -> sends X to board 4
        s = g.from_board(board, to_move='X', last_move=(2, 2))
        self.assertEqual(s.next_board, 4)
        s2 = g.result(s, (6, 4))       # X completes the top row of board 4
        self.assertEqual(s2.local_winners[4], 'X')
        self.assertEqual(s2.utility, 0)
        # (6, 4) is local cell (3, 1) of board 4, so O is sent to board 2
        self.assertEqual(s2.next_board, 2)

    def test_free_move_when_target_board_is_won(self):
        g = self.game
        board = {}
        fill_board(board, 2, TOP_ROW)             # board 2 already won by X
        fill_board(board, 0, {(1, 1): 'O'})
        # X plays local (3,1) of board 0 -> would send O to board 2, which is decided
        s = g.from_board(board, to_move='X', last_move=None)
        s = g.result(s, (3, 1))
        self.assertIsNone(s.next_board)
        boards_of_moves = {board_index(m) for m in g.actions(s)}
        self.assertNotIn(2, boards_of_moves)      # but never inside a decided board
        self.assertEqual(len(boards_of_moves), 8)

    def test_free_move_when_target_board_is_full(self):
        g = self.game
        board = {}
        # board 2 full with no three in a row (a drawn board)
        pattern = {(1, 1): 'X', (2, 1): 'O', (3, 1): 'X',
                   (1, 2): 'X', (2, 2): 'O', (3, 2): 'O',
                   (1, 3): 'O', (2, 3): 'X', (3, 3): 'X'}
        fill_board(board, 2, pattern)
        s = g.from_board(board, to_move='X')
        self.assertEqual(s.local_winners[2], 'D')
        s = g.result(s, (3, 1))                    # sends O to board 2, which is drawn
        self.assertIsNone(s.next_board)

    def test_overall_win(self):
        g = self.game
        board = {}
        fill_board(board, 0, TOP_ROW)                       # X owns boards 0 and 1
        fill_board(board, 1, TOP_ROW)
        fill_board(board, 2, {(1, 1): 'X', (2, 1): 'X'})    # X needs global (9, 1) to take board 2
        board[(3, 4)] = 'O'            # O's last move: local (3, 1) of board 3 -> sends X to board 2
        s = g.from_board(board, to_move='X', last_move=(3, 4))
        self.assertEqual(s.next_board, 2)
        self.assertIn((9, 1), s.moves)
        s2 = g.result(s, (9, 1))
        self.assertEqual(s2.utility, 1)
        self.assertTrue(g.terminal_test(s2))
        self.assertEqual(g.winner(s2), 'X')
        self.assertEqual(g.utility(s2, 'X'), 1)
        self.assertEqual(g.utility(s2, 'O'), -1)

    def test_overall_draw(self):
        g = self.game
        # Boards owned: X O X / O X O / O X O  (no line of three) -> draw.
        owners = 'XOXOXOOXO'
        board = {}
        for i, o in enumerate(owners):
            fill_board(board, i, TOP_ROW if o == 'X' else TOP_ROW_O)
        # fill the remaining cells with a harmless pattern so every board is full
        for i in range(9):
            bx, by = i % 3, i // 3
            for lx in range(1, 4):
                for ly in (2, 3):
                    board[(bx * 3 + lx, by * 3 + ly)] = 'X' if (lx + ly) % 2 else 'O'
        s = g.from_board(board, to_move='X')
        self.assertTrue(g.terminal_test(s))
        self.assertEqual(g.winner(s), 'D')
        self.assertEqual(g.utility(s, 'X'), 0)

    def test_random_playouts_agree_with_recomputation(self):
        """Play many random games; after every move the incrementally-updated
        state must equal a state rebuilt from scratch, and every move be legal."""
        g = self.game
        rng = random.Random(481)
        random.seed(481)
        for _ in range(150):
            s = g.initial
            last = None
            while not g.terminal_test(s):
                moves = g.actions(s)
                self.assertTrue(moves)
                for m in moves:
                    self.assertNotIn(m, s.board)
                    self.assertIsNone(s.local_winners[board_index(m)])
                    if s.next_board is not None:
                        self.assertEqual(board_index(m), s.next_board)
                m = rng.choice(moves)
                s = g.result(s, m)
                last = m
                rebuilt = g.from_board(s.board, to_move=s.to_move, last_move=last)
                self.assertEqual(rebuilt.local_winners, s.local_winners)
                self.assertEqual(rebuilt.utility, s.utility)
                self.assertEqual(rebuilt.next_board, s.next_board)
                self.assertEqual(sorted(rebuilt.moves), sorted(s.moves))
            self.assertIn(g.winner(s), ('X', 'O', 'D'))

    def test_textbook_random_player_finishes_games(self):
        g = self.game
        random.seed(1)
        results = {g.play_game(random_player, random_player) for _ in range(50)}
        self.assertTrue(results <= {-1, 0, 1})


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.game = UltimateTicTacToe()
        self.game.quiet = True

    def test_symmetric_for_both_players(self):
        g = self.game
        random.seed(7)
        s = g.initial
        for _ in range(30):
            if g.terminal_test(s):
                break
            s = g.result(s, random.choice(g.actions(s)))
            self.assertEqual(evaluate(s, 'X'), -evaluate(s, 'O'))

    def test_initial_position_is_neutral(self):
        s = self.game.initial        # only feature active: X (to move) has a free move
        self.assertEqual(evaluate(s, 'X'), -evaluate(s, 'O'))
        self.assertLess(abs(evaluate(s, 'X')), 5)

    def test_terminal_values(self):
        g = self.game
        board = {}
        for i in (0, 1, 2):
            fill_board(board, i, TOP_ROW)
        s = g.from_board(board, to_move='O')
        self.assertEqual(evaluate(s, 'X'), WIN_SCORE)
        self.assertEqual(evaluate(s, 'O'), -WIN_SCORE)

    def test_owning_a_board_is_good(self):
        g = self.game
        board = {}
        fill_board(board, 4, TOP_ROW)             # X owns the centre board
        s = g.from_board(board, to_move='O', last_move=None)
        self.assertGreater(evaluate(s, 'X'), 0)

    def test_sending_opponent_to_winnable_board_is_penalised(self):
        g = self.game
        board = {}
        fill_board(board, 0, {(1, 1): 'O', (2, 1): 'O'})   # O threatens to win board 0
        # last move was local (1,1) -> sends O to board 0, where O wins at once
        bad = g.from_board(board, to_move='O', last_move=(1, 1))
        self.assertEqual(bad.next_board, 0)
        # same pieces but O is sent somewhere harmless
        ok = g.from_board(board, to_move='O', last_move=(5, 5))   # local (2,2) -> board 4
        self.assertGreater(evaluate(bad, 'O'), evaluate(ok, 'O'))
        self.assertLess(evaluate(bad, 'X'), evaluate(ok, 'X'))


if __name__ == '__main__':
    unittest.main()
