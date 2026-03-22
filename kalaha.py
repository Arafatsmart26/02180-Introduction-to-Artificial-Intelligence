"""
Kalaha game engine.

This module contains the state representation and game rules only.
It is deliberately independent of any AI logic so that the rules can be
tested and reasoned about separately.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional


Player = int  # 0 = South / Player 1, 1 = North / Player 2

# Default width for centering the ASCII board in the terminal.
_TERMINAL_DISPLAY_WIDTH = 80


def print_board(board: List[int], *, terminal_width: int = _TERMINAL_DISPLAY_WIDTH) -> None:
    """
    Pretty-print the 14-element Kalaha board (display only; no game logic).

    Layout (human / South perspective):
    - North (P1) pits on top with user labels 6–1 (left→right); internal indices 12…7.
    - North store (index 13) on the far left, South store (index 6) on the far right.
    - South (P0) pits on bottom with user labels 1–6; internal indices 0…5.

    Pit cells use fixed width ``[nn]`` so columns stay aligned as counts change.
    """
    if len(board) != 14:
        raise ValueError(f"Expected board length 14, got {len(board)}")

    b = board

    def cell(i: int) -> str:
        return f"[{b[i]:2d}]"

    # One row of six pits, no gaps between cells (each cell is 4 chars: [nn])
    top_pits = "".join(cell(i) for i in range(12, 6, -1))
    bottom_pits = "".join(cell(i) for i in range(0, 6))
    block_width = len(top_pits)

    # Labels 6..1 and 1..6, each centered over a 4-char pit cell
    top_labels = "".join(f"{n:^4}" for n in range(6, 0, -1))
    bottom_labels = "".join(f"{n:^4}" for n in range(1, 7))

    # Stores: P1 (13) left, P0 (6) right; fixed-width so large scores stay aligned
    store_w = 3
    left_store = f"{b[13]:{store_w}d}"
    right_store = f"{b[6]:{store_w}d}"
    inner_gap = block_width - len(left_store) - len(right_store)
    if inner_gap < 1:
        inner_gap = 1
    store_line = left_store + (" " * inner_gap) + right_store

    lines = [
        "",
        top_labels,
        top_pits,
        "",
        store_line,
        bottom_pits,
        bottom_labels,
        "",
    ]

    for line in lines:
        stripped = line.rstrip()
        if not stripped:
            print()
            continue
        pad = max(0, (terminal_width - len(stripped)) // 2)
        print(" " * pad + stripped)


@dataclass
class KalahaState:
    """
    Representation of a Kalaha (Kalah/Mancala) game state.

    Board layout (list of 14 integers):
    - indices 0-5: pits for player 0 (South / "Player 1")
    - index 6:     store for player 0
    - indices 7-12: pits for player 1 (North / "Player 2")
    - index 13:    store for player 1

    Stones are non-negative integers. The state is "immutable style":
    methods that change the position return a new KalahaState instance.
    """

    board: List[int]
    current_player: Player

    # ------------------------------------------------------------------
    # Construction helpers
    # ------------------------------------------------------------------
    @staticmethod
    def new_game() -> "KalahaState":
        """
        Create the standard initial Kalaha state:
        4 stones in each non-store pit and 0 stones in each store.
        Player 0 (South) moves first.
        """
        board = [4] * 14
        board[6] = 0  # store for player 0
        board[13] = 0  # store for player 1
        return KalahaState(board=board, current_player=0)

    def clone(self) -> "KalahaState":
        """Return a deep copy of the state."""
        return KalahaState(board=self.board.copy(), current_player=self.current_player)

    # ------------------------------------------------------------------
    # Basic utilities
    # ------------------------------------------------------------------
    @staticmethod
    def opponent(player: Player) -> Player:
        """Return the opponent of the given player (0 -> 1, 1 -> 0)."""
        return 1 - player

    @staticmethod
    def pits_for(player: Player) -> range:
        """
        Return the range of pit indices (excluding the store) for a player.
        Player 0 uses indices 0-5, player 1 uses 7-12.
        """
        return range(0, 6) if player == 0 else range(7, 13)

    @staticmethod
    def store_index(player: Player) -> int:
        """Return the store index for the given player."""
        return 6 if player == 0 else 13

    # ------------------------------------------------------------------
    # Game mechanics
    # ------------------------------------------------------------------
    def legal_moves(self) -> List[int]:
        """
        Return a list of legal moves for the current player.

        A move is represented by the index of a non-empty pit
        belonging to the current player.
        """
        if self.is_terminal():
            return []

        pits = KalahaState.pits_for(self.current_player)
        return [i for i in pits if self.board[i] > 0]

    def apply_move(self, move: int) -> "KalahaState":
        """
        Apply a move and return the resulting state.

        Args:
            move: Index of the pit chosen by the current player.

        Rules implemented:
        - Sowing stones counterclockwise.
        - Skipping the opponent's store while sowing.
        - Extra turn if the last stone lands in the current player's store.
        - Capture if the last stone lands in an empty own pit and the
          directly opposite pit contains stones.
        - Game termination when a side is empty and collecting remaining
          stones on the other side into that player's store.
        """
        if move not in self.legal_moves():
            raise ValueError(f"Illegal move {move} for player {self.current_player}")

        board = self.board.copy()
        stones = board[move]
        board[move] = 0

        current = self.current_player
        own_store = KalahaState.store_index(current)
        opp_store = KalahaState.store_index(KalahaState.opponent(current))

        index = move
        while stones > 0:
            index = (index + 1) % 14
            # Skip opponent's store
            if index == opp_store:
                continue
            board[index] += 1
            stones -= 1

        last_index = index

        # Capture rule: last stone in own empty pit, opposite pit non-empty
        if last_index in KalahaState.pits_for(current) and board[last_index] == 1:
            opposite_index = 12 - last_index  # 0<->12, 1<->11, ..., 5<->7
            if board[opposite_index] > 0:
                captured = board[opposite_index] + board[last_index]
                board[opposite_index] = 0
                board[last_index] = 0
                board[own_store] += captured

        # Determine next player: extra move if last stone ends in own store
        if last_index == own_store:
            next_player = current
        else:
            next_player = KalahaState.opponent(current)

        # Check for terminal condition: one side empty
        next_board = board
        if KalahaState._side_empty(next_board, 0) or KalahaState._side_empty(next_board, 1):
            self._collect_remaining_stones(next_board)
            # After collection the game is always over; whose "turn" it is
            # no longer matters for the outcome, but we keep next_player
            # for a well-defined state.
        return KalahaState(board=next_board, current_player=next_player)

    @staticmethod
    def _side_empty(board: List[int], player: Player) -> bool:
        """Return True if all non-store pits for the given player are empty."""
        return all(board[i] == 0 for i in KalahaState.pits_for(player))

    @staticmethod
    def _collect_remaining_stones(board: List[int]) -> None:
        """
        At game end, move all remaining stones from both sides into the
        corresponding stores.
        """
        for player in (0, 1):
            store = KalahaState.store_index(player)
            for pit in KalahaState.pits_for(player):
                board[store] += board[pit]
                board[pit] = 0

    # ------------------------------------------------------------------
    # Terminal test and utilities
    # ------------------------------------------------------------------
    def is_terminal(self) -> bool:
        """
        Return True if the game is over.

        The game ends when one player's side is empty (all 6 pits).
        In a correctly updated state, remaining stones have already
        been collected into stores.
        """
        return KalahaState._side_empty(self.board, 0) or KalahaState._side_empty(self.board, 1)

    def get_winner(self) -> Optional[Player]:
        """
        Return the winning player (0 or 1), or None for a tie.

        This should only be called on terminal states.
        """
        store0 = self.board[KalahaState.store_index(0)]
        store1 = self.board[KalahaState.store_index(1)]
        if store0 > store1:
            return 0
        if store1 > store0:
            return 1
        return None

    def utility(self, player: Player) -> int:
        """
        Utility function for terminal states for the given player.

        Returns:
            Positive if the given player wins,
            negative if the player loses,
            zero in case of a tie.

        For non-terminal states, this still returns the store difference,
        which can be useful for evaluation.
        """
        own_store = self.board[KalahaState.store_index(player)]
        opp_store = self.board[KalahaState.store_index(KalahaState.opponent(player))]
        return own_store - opp_store

    # ------------------------------------------------------------------
    # Display helpers
    # ------------------------------------------------------------------
    def pretty_print(self) -> None:
        """
        Print the board via :func:`print_board`, then whose turn it is.

        North pits show user labels 6–1 (indices 12…7); South shows 1–6 (indices 0…5).
        Stores: index 13 (North) left, index 6 (South) right.
        """
        print_board(self.board)
        msg = f"Current player: P{self.current_player} (South=0, North=1)"
        pad = max(0, (_TERMINAL_DISPLAY_WIDTH - len(msg)) // 2)
        print(" " * pad + msg)
        print()


__all__ = ["KalahaState", "Player", "print_board"]

