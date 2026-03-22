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
        Print a simple ASCII representation of the board.

        Layout from the human perspective:

                  [12][11][10][ 9][ 8][ 7]
            [13]                          [6]
                  [ 0][ 1][ 2][ 3][ 4][ 5]

        Player 0 owns pits 0-5 and store 6 (bottom).
        Player 1 owns pits 7-12 and store 13 (top).
        """
        b = self.board

        # Top row: player 1 pits (12 down to 7)
        top_pits = " ".join(f"{i:2d}:{b[i]:2d}" for i in range(12, 6, -1))
        bottom_pits = " ".join(f"{i:2d}:{b[i]:2d}" for i in range(0, 6))

        print()
        print("          ", top_pits)
        print(f"   P1[{KalahaState.store_index(1)}]:{b[13]:2d}"
              + " " * 22
              + f"P0[{KalahaState.store_index(0)}]:{b[6]:2d}")
        print("          ", bottom_pits)
        print(f"Current player: P{self.current_player}")
        print()


__all__ = ["KalahaState", "Player"]

