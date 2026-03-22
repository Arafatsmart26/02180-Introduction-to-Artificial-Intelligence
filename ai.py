"""
Kalaha AI player based on depth-limited minimax with alpha-beta pruning.

This module depends only on the public interface of KalahaState and
does not modify any game rules.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

from kalaha import KalahaState, Player


@dataclass
class AI:
    """
    AI player for Kalaha using minimax with alpha-beta pruning.

    The AI is parameterized by:
    - max_depth: search depth limit (in plies / moves)
    - weights: heuristic feature weights
    """

    max_depth: int = 6
    store_weight: float = 5.0
    side_stones_weight: float = 1.0
    extra_turn_weight: float = 2.0
    capture_weight: float = 3.0


    # Public API
    def choose_move(self, state: KalahaState) -> int:
        """
        Choose the best move for the current player in the given state.

        Returns:
            Index of the pit to play.
        Raises:
            ValueError if no legal moves exist.
        """
        player = state.current_player
        best_value = float("-inf")
        best_move = None

        for move in state.legal_moves():
            child = state.apply_move(move)
            value = self._minimax(
                state=child,
                depth=self.max_depth - 1,
                alpha=float("-inf"),
                beta=float("inf"),
                maximizing_player=player,
            )
            if value > best_value:
                best_value = value
                best_move = move

        if best_move is None:
            raise ValueError("No legal moves available.")
        return best_move

    # Minimax with alpha-beta pruning
    def _minimax(
        self,
        state: KalahaState,
        depth: int,
        alpha: float,
        beta: float,
        maximizing_player: Player,
    ) -> float:
        """
        Minimax search with alpha-beta pruning.

        The identity of the maximizing player is fixed for the whole
        search and passed as `maximizing_player`. Whether a given node
        is maximizing or minimizing depends on whose turn it is in
        the state:
        - if state.current_player == maximizing_player -> maximizing node
        - else -> minimizing node

        Extra turns are handled correctly because `KalahaState.apply_move`
        keeps the same current_player in the child state when the last
        stone lands in the player's own store.
        """
        if depth == 0 or state.is_terminal():
            return self.evaluate(state, maximizing_player)

        legal_moves = state.legal_moves()
        if not legal_moves:
            return self.evaluate(state, maximizing_player)

        is_max_node = state.current_player == maximizing_player

        if is_max_node:
            value = float("-inf")
            for move in legal_moves:
                child = state.apply_move(move)
                value = max(
                    value,
                    self._minimax(child, depth - 1, alpha, beta, maximizing_player),
                )
                alpha = max(alpha, value)
                if alpha >= beta:
                    break  # beta cut-off
            return value
        else:
            value = float("inf")
            for move in legal_moves:
                child = state.apply_move(move)
                value = min(
                    value,
                    self._minimax(child, depth - 1, alpha, beta, maximizing_player),
                )
                beta = min(beta, value)
                if beta <= alpha:
                    break  # alpha cut-off
            return value

    # Heuristic evaluation
    def evaluate(self, state: KalahaState, player: Player) -> float:
        """
        Heuristic evaluation function for (possibly) non-terminal states.

        The value is always from `player`'s perspective: larger is better.

        Features:
        - Store difference (own_store - opp_store).
        - Stones difference on the regular pits for each side.
        - Number of legal moves that yield an extra turn.
        - Number of legal moves that create a capture.

        The feature weights (store_weight, side_stones_weight,
        extra_turn_weight, capture_weight) can be tuned experimentally.
        """
        # 1. Store difference (includes both terminal and non-terminal info)
        store_diff = state.utility(player)

        # 2. Stones on each side (excluding stores)
        own_side = sum(state.board[i] for i in KalahaState.pits_for(player))
        opp_side = sum(
            state.board[i] for i in KalahaState.pits_for(KalahaState.opponent(player))
        )
        side_diff = own_side - opp_side

        # 3. Extra turn opportunities and capture opportunities
        extra_turns, captures = self._count_tactical_moves(state, player)

        score = (
            self.store_weight * store_diff
            + self.side_stones_weight * side_diff
            + self.extra_turn_weight * extra_turns
            + self.capture_weight * captures
        )
        return float(score)

    def _count_tactical_moves(self, state: KalahaState, player: Player) -> Tuple[int, int]:
        """
        Count tactical opportunities (for heuristic only) for `player`:
        - how many legal moves yield an extra turn
        - how many legal moves end in a capture

        We simulate just one ply for player moves, regardless of whose
        actual turn it is in the `state`. This gives an approximation
        of how tactically rich the position is for that player.
        """
        if state.is_terminal():
            return 0, 0

        # Temporarily pretend it's `player`'s turn.
        pseudo_state = KalahaState(board=state.board.copy(), current_player=player)
        extra_turns = 0
        captures = 0

        for move in pseudo_state.legal_moves():
            before = pseudo_state.board.copy()
            child = pseudo_state.apply_move(move)

            # Extra turn: current player unchanged
            if child.current_player == player:
                extra_turns += 1

            # Capture detection: after move, check if store increased by
            # more than just the stones sown.
            own_store = KalahaState.store_index(player)
            before_store = before[own_store]
            after_store = child.board[own_store]
            # If the store increased by more than 1 from the move itself,
            # it is likely due to a capture. This is a simple approximation.
            if after_store - before_store > 1:
                captures += 1

        return extra_turns, captures


__all__ = ["AI"]

