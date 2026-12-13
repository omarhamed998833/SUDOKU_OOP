"""Solver module implementing backtracking Sudoku solving and solution counting."""

import random
from typing import List, Optional, Tuple
from board import Board
from validator import Validator


class Solver:
    """Backtracking solver that solves a board and counts valid solutions."""

    @staticmethod
    def _find_best_empty_cell(board: Board) -> Optional[Tuple[int, int, List[int]]]:
        """Finds the empty cell with the fewest valid candidates (MRV heuristic)."""
        best_cell: Optional[Tuple[int, int, List[int]]] = None
        min_candidates = 10

        for r in range(Board.SIZE):
            for c in range(Board.SIZE):
                if board.get_value(r, c) == 0:
                    candidates = [
                        num for num in range(1, 10)
                        if Validator.is_valid_move(board, r, c, num)
                    ]
                    if len(candidates) == 0:
                        return (r, c, [])
                    if len(candidates) < min_candidates:
                        min_candidates = len(candidates)
                        best_cell = (r, c, candidates)
                        if min_candidates == 1:
                            return best_cell
        return best_cell

    @classmethod
    def solve(cls, board: Board, randomize: bool = False) -> bool:
        """Solves the given board in-place using backtracking with MRV.

        Args:
            board: The Board instance to solve (modified in-place).
            randomize: If True, shuffles candidate digits to produce varied boards.

        Returns:
            True if a solution was found, False otherwise.
        """
        best = cls._find_best_empty_cell(board)
        if best is None:
            return True  # No empty cells left -> solved

        row, col, candidates = best
        if not candidates:
            return False

        if randomize:
            random.shuffle(candidates)

        for num in candidates:
            board.set_value(row, col, num, force=True)
            if cls.solve(board, randomize=randomize):
                return True
            board.set_value(row, col, 0, force=True)

        return False

    @classmethod
    def count_solutions(cls, board: Board, limit: int = 2) -> int:
        """Counts the number of valid solutions for the board, stopping early at `limit`.

        Working on a clone ensures the caller's board is never mutated.
        """
        working_board = board.clone()
        return cls._count_recursive(working_board, limit)

    @classmethod
    def _count_recursive(cls, board: Board, limit: int) -> int:
        best = cls._find_best_empty_cell(board)
        if best is None:
            return 1

        row, col, candidates = best
        if not candidates:
            return 0

        total = 0
        for num in candidates:
            board.set_value(row, col, num, force=True)
            total += cls._count_recursive(board, limit - total)
            board.set_value(row, col, 0, force=True)
            if total >= limit:
                return total

        return total

    @classmethod
    def get_hint(cls, board: Board) -> Optional[Tuple[int, int, int]]:
        """Returns (row, col, correct_value) for one empty cell, or None if unsolvable/full."""
        working = board.clone()
        if not cls.solve(working):
            return None

        empty_cells = [
            (r, c)
            for r in range(Board.SIZE)
            for c in range(Board.SIZE)
            if board.get_value(r, c) == 0
        ]
        if not empty_cells:
            return None

        r, c = random.choice(empty_cells)
        return (r, c, working.get_value(r, c))
