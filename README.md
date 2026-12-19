# Ultimate Tic-Tac-Toe: heuristic alpha-beta agent, MCTS comparison and move tutor

CPSC 481 project
By: Tony Lin

The game is Ultimate Tic-Tac-Toe: a 3x3 grid of small
Tic-Tac-Toe boards. The cell you pick inside a small board decides which small board your
opponent must play in next (if that board is already won or full, they may play anywhere).
Winning a small board claims it; three claimed boards in a row win the game. If every board
is decided and nobody has three in a row, the game is a draw.

All search algorithms (alpha-beta, Monte Carlo tree search, random player) come from the
AIMA textbook code in `aima/games.py`. **Our own work** is the game engine, the evaluation
function, the agent wrappers, the tutor, the GUI and the evaluation script.

## Requirements and how to run

Python 3.9+, `numpy` (used by the textbook code) and `tkinter` (for the GUI).

    python gui.py                        # play against an agent (Hint button or H key = tutor)
    python evaluate.py --games 20        # run the matchups, write results/*.csv
    python -m unittest test_engine -v    # run the tests

## What each file does

| File | Purpose |
|---|---|
| `ultimate_ttt.py` | The game. `UltimateTicTacToe` subclasses the textbook `TicTacToe`/`Game`: legal moves with the forced-board rule, small-board and overall win/draw detection, text rendering. Reuses the textbook's `k_in_row`/`compute_utility` for three-in-a-row. |
| `evaluation.py` | **Main contribution:** the heuristic evaluation function (5 features, hand-set weights, listed at the top of the file) and a simple baseline evaluation (boards won) for the greedy agent. |
| `agents.py` | The players. Wraps the textbook `alpha_beta_cutoff_search` (with our evaluation function), `monte_carlo_tree_search` and `random_player`; also `tutor_hint`. |
| `gui.py` | Tkinter interface: play a game, see the forced board, ask the tutor for a hint. Logs finished games to `results/human_games.csv`. |
| `evaluate.py` | Plays the matchups and writes the results. |
| `test_engine.py` | Unit tests for the engine and the evaluation function. |
| `aima/games.py`, `aima/utils.py` | AIMA textbook code (github.com/aimacode/aima-python), **unmodified**. |
| `results/` | Our own data: `games.csv` (one row per game), `summary.csv` (one row per matchup), `human_games_summary.csv` (totals of the 20 human games), `human_games.csv` (created by the GUI when you play). |

## Agents

Search depth is counted in **plies** (one ply = one player's move). The textbook's
`alpha_beta_cutoff_search(d=...)` looks `d + 1` plies ahead, so `agents.py` passes `d = plies - 1`.

| Name | What it is |
|---|---|
| `random` | textbook `random_player` |
| `greedy` | alpha-beta, 1 ply, evaluation = number of boards won minus opponent's |
| `ab2`, `ab3`, `ab4` | alpha-beta, 2/3/4 plies, our evaluation function |
| `mcts100`, `mcts500` | textbook Monte Carlo tree search, 100 / 500 simulations per move |

Evaluations get a tiny random tie-break (0.01) so the alpha-beta agents don't always choose the
first of several equally good moves.

## Evaluation function (evaluation.py)

Scored from one player's point of view as (player minus opponent):
1. small boards won, weighted by board position (centre 4, corners 3, edges 2)
2. two claimed boards in a line with the third still open
3. two-in-a-row threats inside boards still in play
4. danger: the player to move can win the forced board immediately (huge if that ends the game)
5. free move: the player sent to a decided board may play anywhere, a small bonus for the player
   who gets the free move (i.e. a penalty for the player who sent them there)

## Results (python evaluate.py --games 20, seed 481)

Each matchup: 20 games, colours alternating, first 2 plies random. Results are for A.

| A | B | A wins | draws | A losses | A ms/move | B ms/move |
|---|---|---|---|---|---|---|
| ab3 | random | 20 | 0 | 0 | 6.7 | 0.0 |
| ab3 | greedy | 20 | 0 | 0 | 7.9 | 0.1 |
| ab2 | ab3 | 3 | 4 | 13 | 1.1 | 5.6 |
| ab3 | ab4 | 7 | 2 | 11 | 4.2 | 16.6 |
| ab3 | mcts100 | 17 | 1 | 2 | 8.1 | 38.7 |
| ab3 | mcts500 | 15 | 0 | 5 | 8.6 | 216.8 |

Games against a human: I played 20 games against `ab3`. The agent won 11, drew 3 and lost 6
(see `results/human_games_summary.csv`). About half of my games used no hints; in the others I
used roughly 10-50 hints per game. No per-game log was kept for these 20 games, so only totals are
recorded. Hints come from the same 3-ply search as the opponent, so hint games are not a clean
measure of strength. The GUI writes `results/human_games.csv` for any games you play yourself.
