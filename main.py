"""Main entry point providing both a Tkinter GUI and a Console CLI front end."""

import argparse
from typing import Dict, Optional, Set, Tuple
from board import Board
from game import Game
from generator import Difficulty
from validator import Coord, Validator


class SudokuCLI:
    """Interactive Console front end for playing Sudoku."""

    def __init__(self, difficulty: Difficulty = Difficulty.MEDIUM) -> None:
        self.game = Game(difficulty)

    @staticmethod
    def _format_time(seconds: int) -> str:
        mins, secs = divmod(seconds, 60)
        return f"{mins:02d}:{secs:02d}"

    def _print_header(self) -> None:
        print("\n" + "=" * 35)
        print(
            f" SUDOKU ({self.game.difficulty.label}) | "
            f"Moves: {self.game.moves_count} | "
            f"Time: {self._format_time(self.game.get_elapsed_seconds())}"
        )
        print("=" * 35)
        print("    1 2 3   4 5 6   7 8 9")
        row_num = 0
        for line in self.game.board.display().splitlines():
            if line.startswith("+"):
                print("  " + line)
            else:
                row_num += 1
                print(f"{row_num} {line}")

    def run(self) -> None:
        print("Commands: <row> <col> <num> (1-9, 0 to erase) | hint | check | solve | new <easy|medium|hard> | quit")
        while True:
            self._print_header()
            if self.game.is_won:
                print(
                    f"\nYou won in {self.game.moves_count} moves and "
                    f"{self._format_time(self.game.get_elapsed_seconds())}!"
                )

            try:
                raw = input("\n> ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                print("\nGoodbye!")
                break

            if not raw:
                continue
            parts = raw.split()
            cmd = parts[0]

            if cmd in ("quit", "exit", "q"):
                print("Goodbye!")
                break
            elif cmd == "hint":
                hint = self.game.get_hint()
                if hint:
                    print(f"Hint: placed {hint[2]} at row {hint[0] + 1}, col {hint[1] + 1}.")
                else:
                    print("No hint available.")
            elif cmd == "check":
                res = self.game.check_board()
                print(res.message)
            elif cmd == "solve":
                self.game.auto_solve()
                print("Auto-solved the puzzle!")
            elif cmd == "new":
                try:
                    diff = Difficulty.from_string(parts[1]) if len(parts) > 1 else self.game.difficulty
                except ValueError as exc:
                    print(exc)
                    continue
                self.game.new_game(diff)
                print(f"Started a new {diff.label} game.")
            elif len(parts) == 3:
                try:
                    r, c, val = int(parts[0]) - 1, int(parts[1]) - 1, int(parts[2])
                    res = self.game.make_move(r, c, val)
                    print(res.message)
                except (ValueError, IndexError) as exc:
                    print(f"Invalid input: {exc}")
            else:
                print("Unknown command. Use: <row> <col> <num>, hint, check, solve, new <difficulty>, quit")


# ---------------------------------------------------------------------------
# GUI styling
# ---------------------------------------------------------------------------

class Style:
    """Color palette shared by the Tkinter GUI's cell styling logic."""

    BG_EMPTY = "#FFFFFF"        # plain empty/user cell
    BG_GIVEN = "#F1F5F9"        # given (fixed) cell
    BG_RELATED = "#E2E8F0"      # same row/column/box as the selected cell
    BG_SAME = "#BFDBFE"         # same number as the active digit
    BG_SELECTED = "#3B82F6"     # the selected cell itself
    BG_CONFLICT = "#FECACA"     # rule conflict or failed check
    FG_GIVEN = "#0F172A"        # given digits: dark navy
    FG_USER = "#2563EB"         # user-entered digits: blue
    FG_SAME = "#1E3A8A"         # digits matching the active digit
    FG_SELECTED = "#FFFFFF"     # digit on the selected cell
    FG_CONFLICT = "#991B1B"     # conflicting digits: red
    FG_NOTE = "#64748B"         # pencil-mark notes: muted grey


def compute_cell_style(
    value: int,
    is_fixed: bool,
    is_selected: bool,
    is_related: bool,
    is_same_number: bool,
    is_conflict: bool,
) -> Tuple[str, str]:
    """Pure styling rules for one cell, mirroring modern Sudoku apps.

    Precedence: conflict > selected > same-number > related > given > empty.

    Returns:
        (background_color, foreground_color)
    """
    if is_conflict:
        return Style.BG_CONFLICT, Style.FG_CONFLICT
    if is_selected:
        return Style.BG_SELECTED, Style.FG_SELECTED
    if is_same_number:
        return Style.BG_SAME, Style.FG_SAME
    if is_related:
        fg = Style.FG_GIVEN if is_fixed else Style.FG_USER
        return Style.BG_RELATED, fg
    if is_fixed:
        return Style.BG_GIVEN, Style.FG_GIVEN
    return Style.BG_EMPTY, Style.FG_USER


def related_coords(row: int, col: int) -> Set[Coord]:
    """All coordinates sharing a row, column, or 3x3 box with (row, col)."""
    coords: Set[Coord] = set()
    for i in range(Board.SIZE):
        coords.add((row, i))
        coords.add((i, col))
    box_r = (row // Board.BOX_SIZE) * Board.BOX_SIZE
    box_c = (col // Board.BOX_SIZE) * Board.BOX_SIZE
    for r in range(box_r, box_r + Board.BOX_SIZE):
        for c in range(box_c, box_c + Board.BOX_SIZE):
            coords.add((r, c))
    coords.discard((row, col))
    return coords


def remaining_counts(board: Board) -> Dict[int, int]:
    """How many of each digit (1-9) are still left to place on the board."""
    counts = {n: 9 for n in range(1, 10)}
    for r in range(Board.SIZE):
        for c in range(Board.SIZE):
            val = board.get_value(r, c)
            if val != 0:
                counts[val] -= 1
    return counts


class SudokuGUI:
    """Tkinter GUI front end for playing Sudoku.

    Presentation-layer extras that mirror real Sudoku apps (pencil-mark notes,
    remaining counts, board-wide highlighting) live here so the game-logic
    classes keep their single responsibilities.
    """

    CELL_SIZE = 46

    def __init__(self, difficulty: Difficulty = Difficulty.MEDIUM) -> None:
        import tkinter as tk
        from tkinter import messagebox

        self.tk = tk
        self.messagebox = messagebox
        self.game = Game(difficulty)
        self.selected: Optional[Tuple[int, int]] = None
        self.active_digit: Optional[int] = None
        self.checked_incorrect: Set[Coord] = set()
        self.notes: Dict[Coord, Set[int]] = {}
        self.notes_mode: bool = False

        self.root = tk.Tk()
        self.root.title("Sudoku Game - OOP Project")
        self.root.resizable(False, False)
        self.root.configure(bg="#F5F7FA")

        self._build_ui()
        self._refresh_board()
        self._update_timer()

    def _build_ui(self) -> None:
        tk = self.tk

        # Top control bar
        top_frame = tk.Frame(self.root, bg="#F5F7FA", pady=8)
        top_frame.pack(fill="x", padx=12)

        tk.Label(top_frame, text="Difficulty:", bg="#F5F7FA", font=("Segoe UI", 10, "bold")).pack(side="left")
        self.diff_var = tk.StringVar(value=self.game.difficulty.label)
        diff_menu = tk.OptionMenu(top_frame, self.diff_var, "Easy", "Medium", "Hard")
        diff_menu.config(font=("Segoe UI", 10), bg="#FFFFFF")
        diff_menu.pack(side="left", padx=6)

        tk.Button(
            top_frame, text="New Game", command=self._on_new_game,
            bg="#2563EB", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=10
        ).pack(side="left", padx=4)

        self.stats_label = tk.Label(
            top_frame, text="Moves: 0 | Time: 00:00",
            bg="#F5F7FA", fg="#1E293B", font=("Segoe UI", 10, "bold")
        )
        self.stats_label.pack(side="right")

        # 9x9 Grid Canvas/Frame
        grid_container = tk.Frame(self.root, bg="#1E293B", padx=3, pady=3)
        grid_container.pack(padx=12, pady=4)

        self.cells_ui = [[None for _ in range(9)] for _ in range(9)]
        for box_r in range(3):
            for box_c in range(3):
                box_frame = tk.Frame(grid_container, bg="#94A3B8", bd=1, relief="solid")
                box_frame.grid(row=box_r, column=box_c, padx=1, pady=1)
                for inner_r in range(3):
                    for inner_c in range(3):
                        r = box_r * 3 + inner_r
                        c = box_c * 3 + inner_c
                        canvas = tk.Canvas(
                            box_frame,
                            width=self.CELL_SIZE,
                            height=self.CELL_SIZE,
                            bg=Style.BG_EMPTY,
                            highlightthickness=0,
                            bd=0,
                        )
                        canvas.grid(row=inner_r, column=inner_c, padx=1, pady=1)
                        canvas.bind("<Button-1>", lambda e, row=r, col=c: self._on_select_cell(row, col))
                        self.cells_ui[r][c] = canvas

        # Number Pad (digit button + remaining-count label)
        pad_frame = tk.Frame(self.root, bg="#F5F7FA", pady=6)
        pad_frame.pack()
        self.pad_buttons = {}
        self.pad_count_labels = {}
        for num in range(1, 10):
            slot = tk.Frame(pad_frame, bg="#F5F7FA")
            slot.pack(side="left", padx=2)
            btn = tk.Button(
                slot, text=str(num), width=3, font=("Segoe UI", 12, "bold"),
                bg="#E2E8F0", fg="#0F172A", relief="flat",
                command=lambda n=num: self._on_number_input(n)
            )
            btn.pack()
            count_lbl = tk.Label(
                slot, text="9", bg="#F5F7FA", fg="#64748B", font=("Segoe UI", 8)
            )
            count_lbl.pack()
            self.pad_buttons[num] = btn
            self.pad_count_labels[num] = count_lbl

        self.notes_button = tk.Button(
            pad_frame, text="Notes: OFF", width=11, font=("Segoe UI", 10, "bold"),
            bg="#E2E8F0", fg="#0F172A", relief="flat",
            command=self._toggle_notes_mode,
        )
        self.notes_button.pack(side="left", padx=6)

        tk.Button(
            pad_frame, text="Erase", width=5, font=("Segoe UI", 11, "bold"),
            bg="#FEE2E2", fg="#991B1B", relief="flat",
            command=lambda: self._on_number_input(0)
        ).pack(side="left", padx=4)

        # Action Buttons
        btn_frame = tk.Frame(self.root, bg="#F5F7FA", pady=6)
        btn_frame.pack()
        tk.Button(
            btn_frame, text="Hint", width=10, command=self._on_hint,
            bg="#FEF3C7", fg="#92400E", font=("Segoe UI", 10, "bold"), relief="flat"
        ).pack(side="left", padx=5)
        tk.Button(
            btn_frame, text="Check", width=10, command=self._on_check,
            bg="#DCFCE7", fg="#166534", font=("Segoe UI", 10, "bold"), relief="flat"
        ).pack(side="left", padx=5)
        tk.Button(
            btn_frame, text="Auto-Solve", width=10, command=self._on_auto_solve,
            bg="#E0E7FF", fg="#3730A3", font=("Segoe UI", 10, "bold"), relief="flat"
        ).pack(side="left", padx=5)

        self.status_label = tk.Label(
            self.root, text="Select a cell and type 1-9. Press N for notes mode.",
            bg="#F5F7FA", fg="#475569", font=("Segoe UI", 10), pady=6
        )
        self.status_label.pack()

        self.root.bind("<Key>", self._on_key_press)

    # ------------------------------------------------------------------
    # Interaction handlers
    # ------------------------------------------------------------------

    def _on_select_cell(self, row: int, col: int) -> None:
        self.selected = (row, col)
        value = self.game.board.get_value(row, col)
        # Selecting a filled cell focuses its digit: every matching number lights up.
        self.active_digit = value if value != 0 else None
        self._refresh_board()

    def _on_key_press(self, event) -> None:
        if event.keysym in ("Up", "Down", "Left", "Right"):
            self._move_selection(event.keysym)
            return
        if isinstance(event.char, str) and event.char.lower() == "n":
            self._toggle_notes_mode()
            return
        if self.selected is None:
            return
        if event.char in "123456789":
            self._on_number_input(int(event.char))
        elif event.keysym in ("BackSpace", "Delete", "0"):
            self._on_number_input(0)

    def _move_selection(self, keysym: str) -> None:
        """Arrow-key navigation between cells, wrapping around the edges."""
        if self.selected is None:
            self._on_select_cell(0, 0)
            return
        r, c = self.selected
        if keysym == "Up":
            r = (r - 1) % Board.SIZE
        elif keysym == "Down":
            r = (r + 1) % Board.SIZE
        elif keysym == "Left":
            c = (c - 1) % Board.SIZE
        elif keysym == "Right":
            c = (c + 1) % Board.SIZE
        self._on_select_cell(r, c)

    def _toggle_notes_mode(self) -> None:
        self.notes_mode = not self.notes_mode
        state = "ON" if self.notes_mode else "OFF"
        self.notes_button.config(
            text=f"Notes: {state}",
            bg=Style.BG_SELECTED if self.notes_mode else "#E2E8F0",
            fg=Style.FG_SELECTED if self.notes_mode else "#0F172A",
        )
        self.status_label.config(text=f"Notes mode {state.lower()}." + (" Digits now add/remove pencil marks." if self.notes_mode else ""))

    def _on_number_input(self, num: int) -> None:
        if num != 0:
            # Picking a digit on the pad focuses it board-wide, like real Sudoku apps.
            self.active_digit = num
            if remaining_counts(self.game.board)[num] == 0:
                # A completed digit (all nine placed) can no longer be entered.
                self.status_label.config(text=f"All nine {num}s are already placed.")
                self._refresh_board()
                return
        if self.selected is None:
            self.status_label.config(text="Please select a cell first.")
            self._refresh_board()
            return
        r, c = self.selected

        if self.notes_mode and num != 0:
            self._toggle_note(r, c, num)
            return

        self.checked_incorrect.discard((r, c))
        res = self.game.make_move(r, c, num)
        self.status_label.config(text=res.message)
        if res.success:
            if num != 0:
                self._strip_notes_after_placement(r, c, num)
            else:
                self.notes.pop((r, c), None)
        self._refresh_board()
        if res.is_won:
            self._show_win_dialog()

    def _toggle_note(self, row: int, col: int, num: int) -> None:
        """Adds or removes a pencil-mark note; never counts as a move."""
        if self.game.board.is_fixed(row, col) or self.game.board.get_value(row, col) != 0:
            self.status_label.config(text="Notes only go in empty cells.")
            return
        cell_notes = self.notes.setdefault((row, col), set())
        if num in cell_notes:
            cell_notes.discard(num)
        else:
            cell_notes.add(num)
        if not cell_notes:
            self.notes.pop((row, col), None)
        self.status_label.config(text=f"Note {num} {'removed from' if num not in self.notes.get((row, col), set()) else 'added to'} ({row + 1}, {col + 1}).")
        self._refresh_board()

    def _strip_notes_after_placement(self, row: int, col: int, num: int) -> None:
        """Real apps clear a placed digit from notes across its row, column and box."""
        self.notes.pop((row, col), None)
        for coord in related_coords(row, col):
            cell_notes = self.notes.get(coord)
            if cell_notes and num in cell_notes:
                cell_notes.discard(num)
                if not cell_notes:
                    self.notes.pop(coord, None)

    def _on_hint(self) -> None:
        hint = self.game.get_hint()
        if hint:
            r, c, val = hint
            self.selected = (r, c)
            self.active_digit = val
            self.checked_incorrect.discard((r, c))
            self._strip_notes_after_placement(r, c, val)
            self.status_label.config(text=f"Hint: placed {val} at ({r + 1}, {c + 1}).")
            self._refresh_board()
            if self.game.is_won:
                self._show_win_dialog()
        else:
            self.status_label.config(text="No hint available.")

    def _on_check(self) -> None:
        res = self.game.check_board()
        self.checked_incorrect = res.incorrect_cells
        self.status_label.config(text=res.message)
        self._refresh_board()
        if res.is_valid_so_far and self.game.is_won:
            self._show_win_dialog()

    def _on_auto_solve(self) -> None:
        self.game.auto_solve()
        self.checked_incorrect.clear()
        self.notes.clear()
        self.status_label.config(text="Puzzle auto-solved.")
        self._refresh_board()

    def _on_new_game(self) -> None:
        diff = Difficulty.from_string(self.diff_var.get())
        self.game.new_game(diff)
        self.selected = None
        self.active_digit = None
        self.checked_incorrect.clear()
        self.notes.clear()
        if self.notes_mode:
            self._toggle_notes_mode()
        self.status_label.config(text=f"New {diff.label} puzzle generated.")
        self._refresh_board()

    def _show_win_dialog(self) -> None:
        secs = self.game.get_elapsed_seconds()
        mins, s = divmod(secs, 60)
        self.messagebox.showinfo(
            "Sudoku",
            f"You solved the puzzle!\n\n"
            f"Time: {mins:02d}:{s:02d}\n"
            f"Moves: {self.game.moves_count}\n"
            f"Hints used: {self.game.hints_used}",
        )

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------

    def _refresh_board(self) -> None:
        conflicts = Validator.find_all_conflicts(self.game.board)
        related = related_coords(*self.selected) if self.selected is not None else set()
        center = self.CELL_SIZE // 2 + 1

        for r in range(Board.SIZE):
            for c in range(Board.SIZE):
                canvas = self.cells_ui[r][c]
                val = self.game.board.get_value(r, c)
                fixed = self.game.board.is_fixed(r, c)

                bg, fg = compute_cell_style(
                    value=val,
                    is_fixed=fixed,
                    is_selected=(self.selected == (r, c)),
                    is_related=((r, c) in related),
                    is_same_number=(val != 0 and val == self.active_digit),
                    is_conflict=((r, c) in conflicts or (r, c) in self.checked_incorrect),
                )
                canvas.config(bg=bg)
                canvas.delete("all")

                if val != 0:
                    canvas.create_text(
                        center, center, text=str(val),
                        font=("Segoe UI", 18, "bold"), fill=fg,
                    )
                else:
                    cell_notes = self.notes.get((r, c))
                    if cell_notes:
                        for n in sorted(cell_notes):
                            nx = 9 + ((n - 1) % 3) * 14
                            ny = 9 + ((n - 1) // 3) * 14
                            canvas.create_text(
                                nx, ny, text=str(n),
                                font=("Segoe UI", 9), fill=Style.FG_NOTE,
                            )

        # Number pad: highlight the focused digit, show remaining counts,
        # and dim any digit that is already fully placed (9 on the board).
        remaining = remaining_counts(self.game.board)
        for num in range(1, 10):
            btn = self.pad_buttons[num]
            self.pad_count_labels[num].config(text=str(remaining[num]))
            if remaining[num] == 0:
                # Completed digit: dimmed and no longer enterable.
                btn.config(bg="#F1F5F9", fg="#94A3B8")
            elif num == self.active_digit:
                btn.config(bg=Style.BG_SELECTED, fg=Style.FG_SELECTED)
            else:
                btn.config(bg="#E2E8F0", fg="#0F172A")

        secs = self.game.get_elapsed_seconds()
        mins, s = divmod(secs, 60)
        self.stats_label.config(text=f"Moves: {self.game.moves_count} | Time: {mins:02d}:{s:02d}")

    def _update_timer(self) -> None:
        if not self.game.is_won:
            secs = self.game.get_elapsed_seconds()
            mins, s = divmod(secs, 60)
            self.stats_label.config(text=f"Moves: {self.game.moves_count} | Time: {mins:02d}:{s:02d}")
        self.root.after(1000, self._update_timer)

    def run(self) -> None:
        self.root.mainloop()


def main() -> None:
    parser = argparse.ArgumentParser(description="Play Sudoku (GUI by default, or --cli for console).")
    parser.add_argument("--cli", action="store_true", help="Run in Console CLI mode")
    parser.add_argument(
        "--difficulty",
        default="Medium",
        choices=["Easy", "Medium", "Hard", "easy", "medium", "hard"],
        help="Initial puzzle difficulty",
    )
    args = parser.parse_args()
    diff = Difficulty.from_string(args.difficulty)

    if args.cli:
        SudokuCLI(diff).run()
    else:
        try:
            SudokuGUI(diff).run()
        except Exception as exc:
            print(f"GUI unavailable ({exc}); falling back to Console CLI mode.")
            SudokuCLI(diff).run()


if __name__ == "__main__":
    main()
