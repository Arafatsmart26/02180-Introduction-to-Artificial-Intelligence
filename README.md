## Kalaha AI Project

This folder contains a small Python implementation of the board game Kalaha (Kalah/Mancala), written for use in an introductory AI course.
The focus is on a clear state representation, clean separation between game rules and AI logic, and code that is easy to explain in a report.

### Project files

- `kalaha.py` – game state and rules (`KalahaState`), including:
  - state representation (14-element board)
  - legal moves (actions)
  - result function (`apply_move`)
  - terminal test (`is_terminal`)
  - utility function (`utility`)
- `ai.py` – AI player (`KalahaAI`) based on:
  - depth-limited minimax search
  - alpha-beta pruning
  - heuristic evaluation function
- `main.py` – simple terminal game: human vs. AI.
- `benchmark.py` – small benchmark for AI vs. AI tests.

### Requirements

- Python 3.8 or newer.
- No external dependencies (only the Python standard library).

### How to run

- **Human vs. AI**:

  ```bash
  python main.py
  ```

  - The human plays as player 0 (South, bottom row).
  - Choose pits using numbers 1–6 in the terminal.

- **AI vs. AI benchmark**:

  ```bash
  python benchmark.py
  ```

  The script runs a few games between AIs with different search depths and prints output such as:

  ```text
  Depths P0=4, P1=6 -> score P0=25, P1=31 -> winner=P1
  ```

### Notes for a report

The code is organized so that the standard AI concepts are easy to point to:

- **State representation**: `KalahaState.board` (list of 14 integers, see the docstring in `kalaha.py`).
- **Players**: integers 0 and 1 (type `Player` in `kalaha.py`).
- **Actions**: legal moves are pit indices from `KalahaState.legal_moves()`.
- **Result function**: `KalahaState.apply_move()` returns a new state.
- **Terminal test**: `KalahaState.is_terminal()`.
- **Utility function**: `KalahaState.utility(player)` (difference between stores).
- **Heuristic evaluation**: `KalahaAI.evaluate(state, player)` in `ai.py`, with tunable weights for:
  - store difference
  - stones on each side
  - extra turn opportunities
  - capture opportunities

