"""Tkinter GUI: play Ultimate Tic-Tac-Toe against one of the agents.

    python gui.py

* Pick an opponent and which side you play, then press "New game".
* Cells you may play in are shaded yellow; the board you are sent to has an
  orange outline. Claimed boards get a big X or O.
* "Hint" (or the H key) asks the tutor (alpha-beta with our evaluation function) for the
  recommended move and outlines it in green.
* Finished games are appended to results/human_games.csv so that games against
  the agents can be reported in the evaluation (the number of hints used is
  recorded too).
"""

import csv
import os
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk

from agents import AGENT_NAMES, make_agent, tutor_hint
from ultimate_ttt import UltimateTicTacToe

CELL = 54
MARGIN = 16
SIZE = 2 * MARGIN + 9 * CELL
LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        'results', 'human_games.csv')

MARK_COLOR = {'X': '#1f5fbf', 'O': '#c0392b'}
BOARD_FILL = {'X': '#dbe8f8', 'O': '#f8dbd7', 'D': '#e4e4e4'}
WATERMARK = {'X': '#a9c6ee', 'O': '#eeaaa2', 'D': '#c8c8c8'}
LEGAL_FILL = '#fff6b3'


class App:
    def __init__(self, root):
        self.root = root
        root.title('Ultimate Tic-Tac-Toe')
        self.game = UltimateTicTacToe()
        self.game.quiet = True
        self.results = queue.Queue()
        self.token = 0                      # bumped on every new game: ignores stale threads
        self.busy = False

        top = ttk.Frame(root, padding=6)
        top.pack(fill='x')
        ttk.Label(top, text='Opponent:').pack(side='left')
        self.opponent = tk.StringVar(value='ab3')
        ttk.Combobox(top, textvariable=self.opponent, values=AGENT_NAMES,
                     width=8, state='readonly').pack(side='left', padx=(2, 10))
        ttk.Label(top, text='You play:').pack(side='left')
        self.side = tk.StringVar(value='X')
        ttk.Combobox(top, textvariable=self.side, values=['X', 'O'],
                     width=3, state='readonly').pack(side='left', padx=(2, 10))
        ttk.Button(top, text='New game', command=self.new_game).pack(side='left')
        ttk.Button(top, text='Hint', command=self.ask_hint).pack(side='left', padx=6)

        self.canvas = tk.Canvas(root, width=SIZE, height=SIZE, bg='white',
                                highlightthickness=0)
        self.canvas.pack(padx=6)
        self.canvas.bind('<Button-1>', self.on_click)
        root.bind('<h>', lambda event: self.ask_hint())   # hotkey: H = hint
        root.bind('<H>', lambda event: self.ask_hint())   # also works with Caps Lock on
        self.status = tk.StringVar()
        ttk.Label(root, textvariable=self.status, padding=6).pack(fill='x')
        self.new_game()

    # ------------------------------------------------------------------ game flow
    def new_game(self):
        self.token += 1
        self.busy = False
        self.human = self.side.get()
        self.agent_name = self.opponent.get()
        self.agent = make_agent(self.agent_name)
        self.state = self.game.initial
        self.hint = None
        self.last_move = None
        self.history = []
        self.hints_used = 0
        self.redraw()
        if self.state.to_move != self.human:
            self.start_agent_move()

    def game_over(self):
        return self.game.terminal_test(self.state)

    def my_turn(self):
        return not self.game_over() and not self.busy and self.state.to_move == self.human

    def apply_move(self, move):
        self.history.append(move)
        self.state = self.game.result(self.state, move)
        self.last_move = move
        self.hint = None
        self.redraw()
        if self.game_over():
            self.log_result()
        elif self.state.to_move != self.human:
            self.start_agent_move()

    def start_agent_move(self):
        state, agent = self.state, self.agent
        self.run_in_background(lambda: agent(self.game, state), self.apply_move)

    def ask_hint(self):
        if not self.my_turn():
            return
        self.hints_used += 1
        state = self.state
        self.run_in_background(lambda: tutor_hint(self.game, state), self.show_hint)

    def show_hint(self, move):
        self.hint = move
        self.redraw()

    def on_click(self, event):
        if not self.my_turn():
            return
        move = ((event.x - MARGIN) // CELL + 1, (event.y - MARGIN) // CELL + 1)
        if move in self.state.moves:
            self.apply_move(move)

    # --------------------------------------------------- background thinking
    def run_in_background(self, work, callback):
        """Run ``work()`` in a thread so the window stays responsive, then call
        ``callback(result)`` on the Tk thread (unless a new game was started)."""
        self.busy = True
        self.redraw()
        token = self.token

        def target():
            self.results.put((token, callback, work()))
        threading.Thread(target=target, daemon=True).start()
        self.root.after(40, self.poll)

    def poll(self):
        try:
            token, callback, result = self.results.get_nowait()
        except queue.Empty:
            self.root.after(40, self.poll)
            return
        if token == self.token:
            self.busy = False
            callback(result)

    # ------------------------------------------------------------------ drawing
    def redraw(self):
        c, s = self.canvas, self.state
        c.delete('all')
        over = self.game_over()
        legal = set(s.moves) if (not over and s.to_move == self.human and not self.busy) else set()

        for i in range(9):                                   # boards: shading + watermark
            x0 = MARGIN + (i % 3) * 3 * CELL
            y0 = MARGIN + (i // 3) * 3 * CELL
            owner = s.local_winners[i]
            if owner:
                c.create_rectangle(x0, y0, x0 + 3 * CELL, y0 + 3 * CELL,
                                   fill=BOARD_FILL[owner], outline='')
                c.create_text(x0 + 1.5 * CELL, y0 + 1.5 * CELL,
                              text='=' if owner == 'D' else owner,
                              font=('Helvetica', 100, 'bold'), fill=WATERMARK[owner])
        for (x, y) in legal:                                 # cells you may play
            c.create_rectangle(*self.cell_box(x, y), fill=LEGAL_FILL, outline='')

        for k in range(10):                                  # grid lines
            thick = k % 3 == 0
            width, colour = (3, 'black') if thick else (1, '#9a9a9a')
            p = MARGIN + k * CELL
            c.create_line(MARGIN, p, MARGIN + 9 * CELL, p, width=width, fill=colour)
            c.create_line(p, MARGIN, p, MARGIN + 9 * CELL, width=width, fill=colour)

        for (x, y), mark in s.board.items():                 # the marks
            x0, y0, x1, y1 = self.cell_box(x, y)
            c.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=mark,
                          font=('Helvetica', 26, 'bold'), fill=MARK_COLOR[mark])

        if s.next_board is not None and not over:            # forced board
            x0 = MARGIN + (s.next_board % 3) * 3 * CELL
            y0 = MARGIN + (s.next_board // 3) * 3 * CELL
            c.create_rectangle(x0 + 2, y0 + 2, x0 + 3 * CELL - 2, y0 + 3 * CELL - 2,
                               outline='#ff8c00', width=4)
        if self.last_move:                                   # last move played
            x0, y0, x1, y1 = self.cell_box(*self.last_move)
            c.create_rectangle(x0 + 3, y0 + 3, x1 - 3, y1 - 3, outline='#555555', dash=(3, 2))
        if self.hint:                                        # tutor's suggestion
            x0, y0, x1, y1 = self.cell_box(*self.hint)
            c.create_rectangle(x0 + 2, y0 + 2, x1 - 2, y1 - 2, outline='#1e9e3a', width=4)
        self.status.set(self.status_text())

    @staticmethod
    def cell_box(x, y):
        x0 = MARGIN + (x - 1) * CELL
        y0 = MARGIN + (y - 1) * CELL
        return x0, y0, x0 + CELL, y0 + CELL

    def status_text(self):
        s = self.state
        if self.game_over():
            w = self.game.winner(s)
            return {'D': 'Game over: draw.'}.get(
                w, 'Game over: you win!' if w == self.human else
                'Game over: %s wins.' % self.agent_name)
        if self.busy:
            return 'Thinking...'
        where = ('any open board' if s.next_board is None else
                 'board row %d, col %d' % (s.next_board // 3 + 1, s.next_board % 3 + 1))
        return 'Your move (%s) - play in %s.   Opponent: %s   Hints used: %d' % (
            self.human, where, self.agent_name, self.hints_used)

    # ------------------------------------------------------------------ logging
    def log_result(self):
        w = self.game.winner(self.state)
        outcome = 'draw' if w == 'D' else 'human win' if w == self.human else 'human loss'
        os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
        new_file = not os.path.exists(LOG_FILE)
        with open(LOG_FILE, 'a', newline='') as f:
            writer = csv.writer(f)
            if new_file:
                writer.writerow(['time', 'opponent', 'human_plays', 'outcome', 'plies',
                                 'hints_used'])
            writer.writerow([time.strftime('%Y-%m-%d %H:%M:%S'), self.agent_name,
                             self.human, outcome, len(self.history), self.hints_used])


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == '__main__':
    main()
