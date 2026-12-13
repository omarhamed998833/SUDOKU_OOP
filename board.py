"""Board module encapsulating the 9x9 grid of Cell objects."""

from typing import List, Optional
from cell import Cell


class Board:
    """Holds the 9x9 grid of Cell objects and exposes controlled access."""

    SIZE = 9
    BOX_SIZE = 3

    def __init__(self, initial_grid: Optional[List[List[int]]] = None, mark_fixed: bool = False) -> None:
        """Initializes a 9x9 board.

        Args:
            initial_grid: Optional 9x9 list of ints (0 for empty, 1-9 for digits).
            mark_fixed: If True, non-zero cells in initial_grid are locked as fixed.
        """
        self._grid: List[List[Cell]] = [
            [Cell(r, c) for c in range(self.SIZE)]
            for r in range(self.SIZE)
        ]
        if initial_grid is not None:
            self.load_from_list(initial_grid, mark_fixed=mark_fixed)

    def _validate_coords(self, row: int, col: int) -> None:
        if not (0 <= row < self.SIZE and 0 <= col < self.SIZE):
            raise IndexError(f"Coordinates ({row}, {col}) out of 9x9 bounds")

    def get_cell(self, row: int, col: int) -> Cell:
        """Returns a read-only view or Cell reference at (row, col)."""
        self._validate_coords(row, col)
        return self._grid[row][col]

    def get_value(self, row: int, col: int) -> int:
        self._validate_coords(row, col)
        return self._grid[row][col].value

    def set_value(self, row: int, col: int, value: int, force: bool = False) -> None:
        """Sets the value of a cell. Raises ValueError if fixed unless force=True."""
        self._validate_coords(row, col)
        cell = self._grid[row][col]
        if force:
            was_fixed = cell.is_fixed
            cell.set_fixed(False)
            cell.set_value(value)
            cell.set_fixed(was_fixed)
        else:
            cell.set_value(value)

    def clear_cell(self, row: int, col: int) -> None:
        """Clears a non-fixed cell (sets value to 0)."""
        self.set_value(row, col, 0)

    def is_fixed(self, row: int, col: int) -> bool:
        self._validate_coords(row, col)
        return self._grid[row][col].is_fixed

    def set_fixed(self, row: int, col: int, fixed: bool) -> None:
        self._validate_coords(row, col)
        self._grid[row][col].set_fixed(fixed)

    def lock_non_empty_cells(self) -> None:
        """Marks all currently non-zero cells as fixed (given)."""
        for r in range(self.SIZE):
            for c in range(self.SIZE):
                cell = self._grid[r][c]
                cell.set_fixed(not cell.is_empty())

    def count_empty(self) -> int:
        """Returns the number of empty cells on the board."""
        return sum(1 for r in range(self.SIZE) for c in range(self.SIZE) if self._grid[r][c].is_empty())

    def load_from_list(self, grid: List[List[int]], mark_fixed: bool = False) -> None:
        """Populates the board from a 9x9 list of integers."""
        if len(grid) != self.SIZE or any(len(row) != self.SIZE for row in grid):
            raise ValueError("Grid must be 9x9")
        for r in range(self.SIZE):
            for c in range(self.SIZE):
                val = grid[r][c]
                self._grid[r][c] = Cell(r, c, val, is_fixed=(mark_fixed and val != 0))

    def to_list(self) -> List[List[int]]:
        """Exports the board values as a plain 9x9 list of integers."""
        return [[self._grid[r][c].value for c in range(self.SIZE)] for r in range(self.SIZE)]

    def clone(self) -> "Board":
        """Returns a deep copy of the Board."""
        new_board = Board()
        for r in range(self.SIZE):
            for c in range(self.SIZE):
                new_board._grid[r][c] = self._grid[r][c].clone()
        return new_board

    def display(self) -> str:
        """Returns a formatted ASCII representation of the 9x9 board."""
        lines = []
        horizontal_sep = "+-------+-------+-------+"
        for r in range(self.SIZE):
            if r % self.BOX_SIZE == 0:
                lines.append(horizontal_sep)
            row_parts = []
            for c in range(self.SIZE):
                if c % self.BOX_SIZE == 0:
                    row_parts.append("|")
                val = self._grid[r][c].value
                row_parts.append(str(val) if val != 0 else ".")
            row_parts.append("|")
            lines.append(" ".join(row_parts))
        lines.append(horizontal_sep)
        return "\n".join(lines)

    def __str__(self) -> str:
        return self.display()
