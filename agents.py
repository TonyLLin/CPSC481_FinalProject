"""Game-playing agents. All search is done by the textbook code in aima/games.py;
this file only wraps it so it can play Ultimate Tic-Tac-Toe.

A *player* is a function ``player(game, state) -> move``, the interface the
textbook's ``Game.play_game`` expects.

Search depth is given in PLIES (one ply = one player's move). The textbook's
``alpha_beta_cutoff_search(d=...)`` looks ``d + 1`` plies ahead, so we pass
``d = plies - 1``.
"""

import random

from aima.games import alpha_beta_cutoff_search, monte_carlo_tree_search, random_player
from evaluation import evaluate, greedy_eval

# Tiny random noise added to leaf evaluations. Evaluations are whole numbers, so
# this only breaks ties - it stops the agent from always picking the first of
# several equally good moves, which would make every game identical.
TIE_BREAK_NOISE = 0.01


def alphabeta_player(plies, eval_fn=evaluate, noise=TIE_BREAK_NOISE):
    """Textbook alpha-beta (depth-limited) with our evaluation function."""
    def player(game, state):
        me = state.to_move   # eval_fn(state) must score for the player choosing now
        return alpha_beta_cutoff_search(
            state, game, d=plies - 1,
            eval_fn=lambda s: eval_fn(s, me) + random.random() * noise)
    return player


def mcts_player(simulations):
    """Textbook Monte Carlo tree search with ``simulations`` iterations per move."""
    def player(game, state):
        return monte_carlo_tree_search(state, game, N=simulations)
    return player


AGENTS = {
    'random':  lambda: random_player,                         # textbook
    'greedy':  lambda: alphabeta_player(1, greedy_eval),      # 1 ply, counts boards won
    'ab2':     lambda: alphabeta_player(2),                   # alpha-beta, 2 plies
    'ab3':     lambda: alphabeta_player(3),
    'ab4':     lambda: alphabeta_player(4),
    'mcts100': lambda: mcts_player(100),
    'mcts500': lambda: mcts_player(500),
}
AGENT_NAMES = list(AGENTS)


def make_agent(name):
    """Return a fresh player function for one of the names in AGENTS."""
    return AGENTS[name]()


def tutor_hint(game, state, plies=3):
    """Tutor: the move our alpha-beta agent recommends for the player to move.

    Deterministic (no tie-break noise) so the same position gives the same hint.
    """
    return alphabeta_player(plies, noise=0)(game, state)
