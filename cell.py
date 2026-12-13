"""Cell module representing a single cell in a 9x9 Sudoku grid."""


class Cell:
    """Represents a single cell on the Sudoku board.

    Attributes:
        row (int): Row index (0-8).
        col (int): Column index (0-8).
        value (int): Current digit (1-9), or 0 if empty.
        is_fixed (bool): True if this cell was part of the initial puzzle.
    """

    def __init__(self, row: int, col: int, value: int = 0, is_fixed: bool = False) -> None:
        if not (0 <= row <= 8 and 0 <= col <= 8):
            raise ValueError(f"Cell position out of bounds: ({row}, {col})")
        if not (0 <= value <= 9):
            raise ValueError(f"Cell value must be between 0 and 9, got {value}")

        self._row = row
        self._col = col
        self._value = value
        self._is_fixed = is_fixed

    @property
    def row(self) -> int:
        return self._row

    @property
    def col(self) -> int:
        return self._col

    @property
    def value(self) -> int:
        return self._value

    @property
    def is_fixed(self) -> bool:
        return self._is_fixed

    def set_value(self, value: int) -> None:
        """Sets the cell's value if it is not fixed."""
        if self._is_fixed:
            raise ValueError(f"Cannot modify fixed cell at ({self._row}, {self._col})")
        if not (0 <= value <= 9):
            raise ValueError(f"Cell value must be between 0 and 9, got {value}")
        self._value = value

    def set_fixed(self, fixed: bool) -> None:
        """Marks or unmarks the cell as fixed (given)."""
        self._is_fixed = fixed

    def is_empty(self) -> bool:
        return self._value == 0

    def clone(self) -> "Cell":
        return Cell(self._row, self._col, self._value, self._is_fixed)

    def __repr__(self) -> str:
        return f"Cell(row={self._row}, col={self._col}, value={self._value}, is_fixed={self._is_fixed})"
