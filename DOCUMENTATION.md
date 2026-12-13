# Project 2: Sudoku Game — Technical Documentation

## 1. Overview & How to Run
This project implements a complete **9x9 Sudoku Game** in Python following Object-Oriented Programming (OOP) principles, with both a **Tkinter GUI** (`SudokuGUI`) and a **Console CLI** (`SudokuCLI`).

### Running the Game
```bash
# Run with Tkinter GUI (default)
python3 main.py

# Run in Console CLI mode
python3 main.py --cli --difficulty Medium

# Run Unit Tests
python3 -m unittest test_sudoku.py -v
```

---

## 2. Architecture & Class Design

| Class | File | Responsibility |
| :--- | :--- | :--- |
| `Cell` | `cell.py` | Stores `(row, col)`, `value` (`0` for empty, `1-9` for digits), and `is_fixed`. Enforces immutability on given cells. |
| `Board` | `board.py` | Encapsulates a private `9x9` grid of `Cell` objects (`_grid`). Exposes controlled getters/setters, cloning, list conversion, and ASCII display. |
| `Validator` | `validator.py` | Stateless constraint checker for row, column, and 3x3 box rules. Detects conflicts and puzzle completion. |
| `Solver` | `solver.py` | Implements recursive backtracking with the Minimum Remaining Values (MRV) heuristic to solve boards, count solutions, and provide hints. |
| `Generator` | `generator.py` | Builds a full valid board, then removes cells according to `Difficulty` (`Easy`: 36 blanks, `Medium`: 46 blanks, `Hard`: 54 blanks) while preserving a unique solution. |
| `Game` | `game.py` | Coordinates `Board`, `Validator`, `Solver`, and `Generator`. Manages moves, move counter, elapsed timer, hints, board checks, auto-solve, and win detection. |
| `SudokuGUI` / `SudokuCLI` | `main.py` | Presentation layer supporting mouse/keyboard GUI interaction and terminal play. The GUI highlights the selected cell, its row/column/3x3 box, and every cell matching the focused digit (selected cell or number-pad pick), marks conflicts in red, distinguishes given digits from user entries, supports pencil-mark notes with a notes mode (digits toggle notes and are auto-stripped from the row/column/box when a digit is placed), shows remaining counts per digit on the number pad and dims and blocks a digit once all nine are placed, and provides arrow-key navigation, Hint/Check/Auto-Solve/New Game, a win summary, timer, and move counter. |

---

## 3. OOP Concepts Demonstrated
- **Encapsulation:** `Cell` protects `_value` and `_is_fixed` behind properties and `set_value()`, raising a `ValueError` if a fixed cell is modified. `Board` hides its `_grid` 2D array and exposes controlled access (`get_value`, `set_value`, `clear_cell`, `clone`).
- **Composition:** `Board` is composed of 81 `Cell` objects. `Game` composes `Board` (puzzle and solution) and `Generator`, and delegates validation and solving to `Validator` and `Solver`.
- **Single Responsibility Principle (SRP):** Grid storage (`Board`), rule checking (`Validator`), backtracking search (`Solver`), puzzle creation (`Generator`), session state (`Game`), and UI (`SudokuGUI`/`SudokuCLI`) are cleanly separated into dedicated classes. Cell styling decisions are isolated in the pure `compute_cell_style()` function and `Style` palette so they can be unit-tested without a display.
- **Algorithmic Thinking:** Recursive backtracking with Minimum Remaining Values (MRV) cell selection and early-exit solution counting.

---

## 4. Puzzle Generation & Uniqueness-Check Approach

### Step 1: Full Board Generation
`Generator.generate()` starts with an empty `Board` and calls `Solver.solve(solution_board, randomize=True)`.
- At each recursive step, `Solver._find_best_empty_cell()` selects the empty cell with the **fewest valid candidates** (Minimum Remaining Values / MRV heuristic).
- Because `randomize=True`, candidate digits (`1–9`) are shuffled before trying each branch, guaranteeing a uniformly varied, valid 9x9 Sudoku solution.

### Step 2: Controlled Cell Removal
All 81 coordinates `(0, 0)` through `(8, 8)` are shuffled into a random order. The generator iterates through these coordinates until it reaches the target blank count for the chosen difficulty (`36` for Easy, `46` for Medium, `54` for Hard).

### Step 3: Uniqueness Verification (`count_solutions(limit=2)`)
After tentatively clearing a cell `(r, c)` to `0`, the generator immediately calls:
```python
Solver.count_solutions(puzzle_board, limit=2)
```
- `count_solutions` clones the board and runs a recursive backtracking search that accumulates the number of valid completions.
- **Early Exit Optimization:** As soon as `total >= 2`, recursion terminates immediately without exploring the rest of the search tree, because finding 2 solutions is sufficient to prove the puzzle is ambiguous.
- If `count_solutions == 1`, the removal is kept. Otherwise, the cell's original digit is restored.
- Finally, `puzzle_board.lock_non_empty_cells()` marks all remaining digits as `is_fixed = True` so the player cannot overwrite given clues.

---

## 5. UML Class Diagram

```mermaid
classDiagram
    class Cell {
        -int _row
        -int _col
        -int _value
        -bool _is_fixed
        +set_value(value: int)
        +set_fixed(fixed: bool)
        +is_empty() bool
        +clone() Cell
    }

    class Board {
        +int SIZE = 9
        +int BOX_SIZE = 3
        -Cell[][] _grid
        +get_cell(row, col) Cell
        +get_value(row, col) int
        +set_value(row, col, value, force)
        +clear_cell(row, col)
        +clone() Board
        +display() str
    }

    class Validator {
        +is_valid_move(board, row, col, num)$ bool
        +get_conflicts(board, row, col)$ Set
        +find_all_conflicts(board)$ Set
        +is_board_valid(board)$ bool
        +is_complete(board)$ bool
    }

    class Solver {
        -_find_best_empty_cell(board)$
        +solve(board, randomize)$ bool
        +count_solutions(board, limit)$ int
        +get_hint(board)$ Tuple
    }

    class Generator {
        +generate(difficulty, seed) Tuple~Board, Board~
    }

    class Game {
        -Board _board
        -Board _solution
        -Generator _generator
        -int _moves_count
        -float _start_time
        -bool _is_won
        +new_game(difficulty)
        +make_move(row, col, value) MoveResult
        +erase_cell(row, col) MoveResult
        +get_hint() Tuple
        +check_board() CheckResult
        +auto_solve()
    }

    Board *-- Cell : composes 81
    Game *-- Board : owns puzzle & solution
    Game *-- Generator : uses
    Game ..> Solver : uses
    Game ..> Validator : validates
    Generator ..> Solver : solves & checks uniqueness
    SudokuGUI --> Game
    SudokuCLI --> Game
```
