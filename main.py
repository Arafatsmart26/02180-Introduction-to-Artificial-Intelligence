"""
Terminal-based human vs. AI Kalaha.

This module only uses the pure game state (`KalahaState`) and the AI
(`AI`) and contains all terminal interaction.
"""

from __future__ import annotations

from typing import Optional

from kalaha import KalahaState, Player
from ai import AI


def pit_label_for_display(move_index: int, player: Player) -> int:
    """
    Map internal pit index to the 1–6 label shown on the board for that player.

    South (P0): indices 0–5 → labels 1–6.
    North (P1): indices 12–7 (left to right on screen) → labels 6–1, i.e. label = 13 - index.
    """
    if player == 0:
        return move_index + 1
    return 13 - move_index


def ask_human_move(state: KalahaState, human_player: Player) -> int:
    """
    Ask the user for a legal move.

    In this simple interface the human is always player 0 (South / bottom
    row), so the input is pit numbers 1–6, which map to indices 0–5.
    """
    assert human_player == 0, "This simple main only supports the human as P0."

    legal = state.legal_moves()
    if not legal:
        raise ValueError("No legal moves.")

    while True:
        try:
            raw = input(
                "Choose a South pit (1–6, same as labels under the board): "
            ).strip()
            pit_num = int(raw)
            if pit_num < 1 or pit_num > 6:
                print("Invalid number. Please choose a value between 1 and 6.")
                continue
            move_index = pit_num - 1  # 1->0, 6->5
            if move_index not in legal:
                print("That pit is empty or not yours. Try again.")
                continue
            return move_index
        except ValueError:
            print("Only integers 1-6 are allowed. Try again.")


def play_game(human_first: bool = True, ai_depth: int = 6) -> None:
    """
    Play a full human vs. AI game in the terminal.

    Args:
        human_first: if True, the human is player 0 (starts).
        ai_depth: search depth for the AI.
    """
    state = KalahaState.new_game()
    human_player: Player = 0 if human_first else 1
    ai_player: Player = 1 - human_player
    ai = AI(max_depth=ai_depth)

    print("Welcome to Kalaha!")
    print("Player 0 (South) is at the bottom, player 1 (North) at the top.")
    print("The human plays as P0 (South). The AI plays as P1 (North).")
    print()

    while not state.is_terminal():
        state.pretty_print()

        if state.current_player == human_player:
            print("Your turn (Player 0 / South).")
            move = ask_human_move(state, human_player)
        else:
            side = "South" if state.current_player == 0 else "North"
            print(f"AI is thinking ({side})...")
            move = ai.choose_move(state)
            label = pit_label_for_display(move, state.current_player)
            print(f"AI chooses {side} pit {label}.")

        state = state.apply_move(move)

    # Game finished
    print("Game over.")
    state.pretty_print()

    winner = state.get_winner()
    if winner is None:
        print("Draw!")
    elif winner == human_player:
        print("You win! Congratulations.")
    else:
        print("AI wins.")


if __name__ == "__main__":
    # Simple default configuration for manual runs:
    # human vs. AI with search depth 6.
    play_game(human_first=True, ai_depth=6)

