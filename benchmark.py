"""
Simple benchmark script for the Kalaha AI.

Lets two AI players (possibly with different depths) play against each
other. Useful for experimenting with search depths and heuristic weights.
"""

from __future__ import annotations

from typing import Tuple

from kalaha import KalahaState, Player
from ai import AI


def play_ai_vs_ai(depth0: int, depth1: int, verbose: bool = False) -> Tuple[int, int]:
    """
    Play one AI vs. AI game and return the final store scores.

    Args:
        depth0: search depth for the AI playing as player 0 (South).
        depth1: search depth for the AI playing as player 1 (North).
        verbose: if True, the board is printed after each move.
    """
    state = KalahaState.new_game()
    ai0 = AI(max_depth=depth0)
    ai1 = AI(max_depth=depth1)

    while not state.is_terminal():
        if verbose:
            state.pretty_print()

        if state.current_player == 0:
            move = ai0.choose_move(state)
        else:
            move = ai1.choose_move(state)

        state = state.apply_move(move)

    if verbose:
        print("Final position:")
        state.pretty_print()

    store0 = state.board[6]
    store1 = state.board[13]
    return store0, store1


def main() -> None:
    """
    Run a small benchmark from the command line.

    Example:
        python benchmark.py

    Example output format:
        Depths P0=4, P1=6 -> score P0=25, P1=31 -> winner=P1
    """
    depths = [(2, 2), (4, 4), (4, 6), (6, 4)]

    for d0, d1 in depths:
        store0, store1 = play_ai_vs_ai(d0, d1, verbose=False)
        if store0 > store1:
            winner = "P0"
        elif store1 > store0:
            winner = "P1"
        else:
            winner = "tie"
        print(
            f"Depths P0={d0}, P1={d1} -> "
            f"score P0={store0}, P1={store1} -> winner={winner}"
        )


if __name__ == "__main__":
    main()

