"""Evaluate the agents by playing a handful of matchups.

    python evaluate.py                    # default matchups, 10 games each
    python evaluate.py --games 20         # more games per matchup
    python evaluate.py --matchups ab3:random,ab3:mcts100

For every matchup "A:B" the two agents play ``--games`` games, half with A moving
first and half with B moving first. The first few plies of each game are played
at random so the games differ; each random opening is played twice, once with
each colour, so neither side is favoured by the opening. We report wins, draws
and losses for A and the average time per move of both agents.

Games are played with the textbook's own ``Game.play_game``.
Output: results/games.csv (one row per game) and results/summary.csv.
"""

import argparse
import csv
import os
import random
import time

from agents import AGENTS, make_agent
from ultimate_ttt import UltimateTicTacToe

DEFAULT_MATCHUPS = [
    ('ab3', 'random'),    # does the evaluation function beat random play?
    ('ab3', 'greedy'),    # ... and a one-ply "grab boards" player?
    ('ab2', 'ab3'),       # does searching deeper help?
    ('ab3', 'ab4'),
    ('ab3', 'mcts100'),   # alpha-beta + our evaluation vs Monte Carlo tree search
    ('ab3', 'mcts500'),
]
OPENING_PLIES = 2   # random plies at the start of every game


def play_one(game, player_x, player_o, seed):
    """Play one game. Returns (result for X: +1/0/-1, move times, number of plies)."""
    random.seed(seed)                      # the agents' own randomness
    opening_rng = random.Random(seed)      # the random opening (same for both colours)
    plies = [0]
    times = {'X': [], 'O': []}

    def wrap(player, side):
        def wrapped(game_, state):
            if plies[0] < OPENING_PLIES:
                move = opening_rng.choice(game_.actions(state))
            else:
                start = time.perf_counter()
                move = player(game_, state)
                times[side].append(time.perf_counter() - start)
            plies[0] += 1
            return move
        return wrapped

    result = game.play_game(wrap(player_x, 'X'), wrap(player_o, 'O'))
    return result, times, plies[0]


def play_matchup(name_a, name_b, games, base_seed, writer):
    """Play ``games`` games of A vs B. Returns a summary dict."""
    game = UltimateTicTacToe()
    game.quiet = True                      # don't print every finished board
    a, b = make_agent(name_a), make_agent(name_b)
    wins = draws = losses = 0
    time_a, time_b, plies_total = [], [], 0
    for n in range(games):
        a_is_x = (n % 2 == 0)              # alternate colours
        seed = base_seed + n // 2          # both colours share each opening
        px, po = (a, b) if a_is_x else (b, a)
        result, times, plies = play_one(game, px, po, seed)
        a_result = result if a_is_x else -result
        outcome = 'W' if a_result > 0 else 'L' if a_result < 0 else 'D'
        wins += outcome == 'W'
        draws += outcome == 'D'
        losses += outcome == 'L'
        t_a, t_b = (times['X'], times['O']) if a_is_x else (times['O'], times['X'])
        time_a += t_a
        time_b += t_b
        plies_total += plies
        writer.writerow([name_a, name_b, n + 1, 'X' if a_is_x else 'O', outcome, plies,
                         round(sum(t_a) / max(len(t_a), 1), 5),
                         round(sum(t_b) / max(len(t_b), 1), 5)])
    return dict(A=name_a, B=name_b, games=games, A_wins=wins, draws=draws, A_losses=losses,
                A_ms_per_move=round(1000 * sum(time_a) / max(len(time_a), 1), 2),
                B_ms_per_move=round(1000 * sum(time_b) / max(len(time_b), 1), 2),
                avg_plies=round(plies_total / games, 1))


def parse_matchups(text):
    pairs = []
    for item in text.split(','):
        a, b = item.split(':')
        for name in (a, b):
            if name not in AGENTS:
                raise SystemExit('unknown agent %r; choose from %s' % (name, list(AGENTS)))
        pairs.append((a, b))
    return pairs


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--games', type=int, default=10, help='games per matchup (default 10)')
    parser.add_argument('--matchups', help='comma list like ab3:random,ab3:greedy')
    parser.add_argument('--seed', type=int, default=481)
    parser.add_argument('--out', default='results', help='output folder')
    args = parser.parse_args()
    if args.games < 2 or args.games % 2:
        raise SystemExit('--games must be an even number (colours alternate)')
    matchups = parse_matchups(args.matchups) if args.matchups else DEFAULT_MATCHUPS

    os.makedirs(args.out, exist_ok=True)
    summaries = []
    with open(os.path.join(args.out, 'games.csv'), 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['A', 'B', 'game', 'A_plays', 'A_result', 'plies',
                         'A_sec_per_move', 'B_sec_per_move'])
        for name_a, name_b in matchups:
            print('playing %s vs %s ...' % (name_a, name_b), flush=True)
            summary = play_matchup(name_a, name_b, args.games, args.seed, writer)
            f.flush()
            summaries.append(summary)
            print('  %s  W/D/L = %d/%d/%d   ms/move: %s=%.1f %s=%.1f' % (
                name_a, summary['A_wins'], summary['draws'], summary['A_losses'],
                name_a, summary['A_ms_per_move'], name_b, summary['B_ms_per_move']), flush=True)

    with open(os.path.join(args.out, 'summary.csv'), 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(summaries[0]))
        writer.writeheader()
        writer.writerows(summaries)

    print('\n%-8s %-8s %5s %6s %6s %6s %10s %10s %9s' % (
        'A', 'B', 'games', 'A win', 'draw', 'A loss', 'A ms/move', 'B ms/move', 'avg plies'))
    for s in summaries:
        print('%-8s %-8s %5d %6d %6d %6d %10.1f %10.1f %9.1f' % (
            s['A'], s['B'], s['games'], s['A_wins'], s['draws'], s['A_losses'],
            s['A_ms_per_move'], s['B_ms_per_move'], s['avg_plies']))


if __name__ == '__main__':
    main()
