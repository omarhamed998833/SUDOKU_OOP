"""Generator module for creating valid, unique-solution Sudoku puzzles."""

import random
from enum import Enum
from typing import Optional, Tuple
from board import Board
from solver import Solver


class Difficulty(Enum):
    """Supported puzzle difficulty levels with target blank cell counts."""
    EASY = ("Easy", 36)
    MEDIUM = ("Medium", 46)
    HARD = ("Hard", 54)

    def __init__(self, label: str, blanks: int) -> None:
        self.label = label
        self.blanks = blanks

    @classmethod
    def from_string(cls, name: str) -> "Difficulty":
        normalized = name.strip().upper()
        for level in cls:
            if level.name == normalized or level.label.upper() == normalized:
                return level
        raise ValueError(f"Unknown difficulty '{name}'. Choose Easy, Medium, or Hard.")


class Generator:
    """Builds a full valid board, then removes cells while preserving unique solvability."""

    def generate(
        self,
        difficulty: Difficulty = Difficulty.MEDIUM,
        seed: Optional[int] = None,
    ) -> Tuple[Board, Board]:
        """Generates a Sudoku puzzle and its unique solution.

        Args:
            difficulty: Difficulty level controlling target number of empty cells.
            seed: Optional random seed for reproducible generation.

        Returns:
            A tuple (puzzle_board, solution_board) where puzzle_board has
            given cells marked as fixed.
        """
        if seed is not None:
            random.seed(seed)

        # Step 1: Generate a complete, valid 9x9 board using randomized backtracking
        solution_board = Board()
        Solver.solve(solution_board, randomize=True)

        # Step 2: Clone and remove cells while verifying unique solution
        puzzle_board = solution_board.clone()
        positions = [(r, c) for r in range(Board.SIZE) for c in range(Board.SIZE)]
        random.shuffle(positions)

        target_blanks = difficulty.blanks
        removed = 0

        for r, c in positions:
            if removed >= target_blanks:
                break

            backup = puzzle_board.get_value(r, c)
            puzzle_board.set_value(r, c, 0, force=True)

            # Verify that the puzzle still has exactly 1 valid solution
            if Solver.count_solutions(puzzle_board, limit=2) == 1:
                removed += 1
            else:
                # Removing this cell creates ambiguity; restore it
                puzzle_board.set_value(r, c, backup, force=True)

        # Step 3: Lock remaining given cells
        puzzle_board.lock_non_empty_cells()
        solution_board.lock_non_empty_cells()

        return puzzle_board, solution_board
