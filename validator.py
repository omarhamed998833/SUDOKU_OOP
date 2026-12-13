"""Validator module enforcing Sudoku row, column, and 3x3 box constraints."""

from typing import Set, Tuple
from board import Board

Coord = Tuple[int, int]


class Validator:
    """Checks Sudoku constraints and detects conflicts or puzzle completion."""

    @staticmethod
    def is_valid_move(board: Board, row: int, col: int, num: int) -> bool:
        """Returns True if placing `num` (1-9) at (row, col) violates no rules."""
        if num == 0:
            return True
        if not (1 <= num <= 9):
            return False

        # Check row
        for c in range(Board.SIZE):
            if c != col and board.get_value(row, c) == num:
                return False

        # Check column
        for r in range(Board.SIZE):
            if r != row and board.get_value(r, col) == num:
                return False

        # Check 3x3 box
        box_r = (row // Board.BOX_SIZE) * Board.BOX_SIZE
        box_c = (col // Board.BOX_SIZE) * Board.BOX_SIZE
        for r in range(box_r, box_r + Board.BOX_SIZE):
            for c in range(box_c, box_c + Board.BOX_SIZE):
                if (r != row or c != col) and board.get_value(r, c) == num:
                    return False

        return True

    @staticmethod
    def get_conflicts(board: Board, row: int, col: int) -> Set[Coord]:
        """Returns coordinates of all cells conflicting with (row, col)'s current value."""
        conflicts: Set[Coord] = set()
        val = board.get_value(row, col)
        if val == 0:
            return conflicts

        # Row conflicts
        for c in range(Board.SIZE):
            if c != col and board.get_value(row, c) == val:
                conflicts.add((row, c))

        # Column conflicts
        for r in range(Board.SIZE):
            if r != row and board.get_value(r, col) == val:
                conflicts.add((r, col))

        # 3x3 box conflicts
        box_r = (row // Board.BOX_SIZE) * Board.BOX_SIZE
        box_c = (col // Board.BOX_SIZE) * Board.BOX_SIZE
        for r in range(box_r, box_r + Board.BOX_SIZE):
            for c in range(box_c, box_c + Board.BOX_SIZE):
                if (r != row or c != col) and board.get_value(r, c) == val:
                    conflicts.add((r, c))

        if conflicts:
            conflicts.add((row, col))
        return conflicts

    @classmethod
    def find_all_conflicts(cls, board: Board) -> Set[Coord]:
        """Returns the set of all cell coordinates currently involved in any conflict."""
        all_conflicts: Set[Coord] = set()
        for r in range(Board.SIZE):
            for c in range(Board.SIZE):
                if board.get_value(r, c) != 0:
                    all_conflicts.update(cls.get_conflicts(board, r, c))
        return all_conflicts

    @classmethod
    def is_board_valid(cls, board: Board) -> bool:
        """Returns True if no filled cells violate Sudoku rules."""
        return len(cls.find_all_conflicts(board)) == 0

    @classmethod
    def is_complete(cls, board: Board) -> bool:
        """Returns True if the board is completely filled and valid."""
        return board.count_empty() == 0 and cls.is_board_valid(board)
