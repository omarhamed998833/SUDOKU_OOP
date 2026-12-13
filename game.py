"""Game module managing game state, user moves, hints, checks, timer, and win detection."""

import time
from dataclasses import dataclass
from typing import List, Optional, Set, Tuple
from board import Board
from generator import Difficulty, Generator
from solver import Solver
from validator import Coord, Validator


@dataclass
class MoveResult:
    success: bool
    message: str
    conflicts: Set[Coord]
    is_won: bool


@dataclass
class CheckResult:
    is_valid_so_far: bool
    conflicts: Set[Coord]
    incorrect_cells: Set[Coord]
    message: str


class Game:
    """Coordinates Board, Validator, Solver, and Generator to run a Sudoku session."""

    def __init__(self, difficulty: Difficulty = Difficulty.MEDIUM) -> None:
        self._generator = Generator()
        self._difficulty = difficulty
        self._board: Board = Board()
        self._solution: Board = Board()
        self._moves_count: int = 0
        self._hints_used: int = 0
        self._start_time: float = 0.0
        self._end_time: Optional[float] = None
        self._is_won: bool = False
        self.new_game(difficulty)

    @property
    def board(self) -> Board:
        return self._board

    @property
    def solution(self) -> Board:
        return self._solution

    @property
    def difficulty(self) -> Difficulty:
        return self._difficulty

    @property
    def moves_count(self) -> int:
        return self._moves_count

    @property
    def hints_used(self) -> int:
        return self._hints_used

    @property
    def is_won(self) -> bool:
        return self._is_won

    def get_elapsed_seconds(self) -> int:
        if self._end_time is not None:
            return int(self._end_time - self._start_time)
        return int(time.time() - self._start_time)

    def new_game(self, difficulty: Optional[Difficulty] = None, seed: Optional[int] = None) -> None:
        """Starts a fresh game with the specified difficulty."""
        if difficulty is not None:
            self._difficulty = difficulty
        self._board, self._solution = self._generator.generate(self._difficulty, seed=seed)
        self._moves_count = 0
        self._hints_used = 0
        self._start_time = time.time()
        self._end_time = None
        self._is_won = False

    def make_move(self, row: int, col: int, value: int) -> MoveResult:
        """Places a digit (1-9) or clears (0) a non-fixed cell."""
        if self._is_won:
            return MoveResult(False, "Game is already complete!", set(), True)

        if self._board.is_fixed(row, col):
            return MoveResult(
                False,
                f"Cell ({row + 1}, {col + 1}) is a fixed given cell.",
                Validator.find_all_conflicts(self._board),
                False,
            )

        self._board.set_value(row, col, value)
        self._moves_count += 1

        conflicts = Validator.find_all_conflicts(self._board)
        if Validator.is_complete(self._board):
            self._is_won = True
            self._end_time = time.time()
            return MoveResult(True, "Congratulations! You solved the Sudoku!", set(), True)

        if value == 0:
            return MoveResult(True, f"Cleared cell ({row + 1}, {col + 1}).", conflicts, False)

        if (row, col) in conflicts:
            return MoveResult(
                True,
                f"Placed {value} at ({row + 1}, {col + 1}) — rule conflict detected!",
                conflicts,
                False,
            )

        return MoveResult(True, f"Placed {value} at ({row + 1}, {col + 1}).", conflicts, False)

    def erase_cell(self, row: int, col: int) -> MoveResult:
        """Erases a user-entered cell."""
        return self.make_move(row, col, 0)

    def get_hint(self) -> Optional[Tuple[int, int, int]]:
        """Fills one empty or incorrect cell using the known solution."""
        if self._is_won:
            return None

        # Prefer filling an empty cell first; if none, fix an incorrect cell
        hint = Solver.get_hint(self._board)
        if hint is None:
            for r in range(Board.SIZE):
                for c in range(Board.SIZE):
                    if not self._board.is_fixed(r, c) and self._board.get_value(r, c) != self._solution.get_value(r, c):
                        hint = (r, c, self._solution.get_value(r, c))
                        break
                if hint is not None:
                    break

        if hint is None:
            return None

        r, c, val = hint
        self._board.set_value(r, c, val)
        self._hints_used += 1
        self._moves_count += 1

        if Validator.is_complete(self._board):
            self._is_won = True
            self._end_time = time.time()

        return hint

    def check_board(self) -> CheckResult:
        """Checks current board for rule conflicts and mismatches against the solution."""
        conflicts = Validator.find_all_conflicts(self._board)
        incorrect: Set[Coord] = set()

        for r in range(Board.SIZE):
            for c in range(Board.SIZE):
                val = self._board.get_value(r, c)
                if val != 0 and val != self._solution.get_value(r, c):
                    incorrect.add((r, c))

        if Validator.is_complete(self._board):
            self._is_won = True
            self._end_time = time.time()
            return CheckResult(True, set(), set(), "Board is complete and 100% valid!")

        if conflicts:
            return CheckResult(
                False,
                conflicts,
                incorrect,
                f"Found {len(conflicts)} conflicting cell(s).",
            )

        if incorrect:
            return CheckResult(
                False,
                set(),
                incorrect,
                f"No rule conflicts, but {len(incorrect)} cell(s) don't match the solution.",
            )

        return CheckResult(True, set(), set(), "Everything entered so far looks good!")

    def auto_solve(self) -> None:
        """Automatically fills the entire board with the valid solution."""
        for r in range(Board.SIZE):
            for c in range(Board.SIZE):
                if not self._board.is_fixed(r, c):
                    self._board.set_value(r, c, self._solution.get_value(r, c))
        self._is_won = True
        self._end_time = time.time()
