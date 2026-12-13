"""Unit tests for the Sudoku OOP project."""

import unittest
from board import Board
from cell import Cell
from game import Game
from generator import Difficulty, Generator
from main import Style, compute_cell_style, related_coords, remaining_counts
from solver import Solver
from validator import Validator


class TestSudokuProject(unittest.TestCase):
    def test_cell_encapsulation_and_fixed_protection(self):
        cell = Cell(0, 0, value=5, is_fixed=True)
        self.assertEqual(cell.value, 5)
        self.assertTrue(cell.is_fixed)
        with self.assertRaises(ValueError):
            cell.set_value(3)

        mutable_cell = Cell(0, 1, value=0, is_fixed=False)
        mutable_cell.set_value(7)
        self.assertEqual(mutable_cell.value, 7)

    def test_validator_row_col_box_conflicts(self):
        grid = [[0] * 9 for _ in range(9)]
        grid[0][0] = 5
        board = Board(grid)

        self.assertFalse(Validator.is_valid_move(board, 0, 8, 5))  # Row conflict
        self.assertFalse(Validator.is_valid_move(board, 8, 0, 5))  # Col conflict
        self.assertFalse(Validator.is_valid_move(board, 2, 2, 5))  # 3x3 box conflict
        self.assertTrue(Validator.is_valid_move(board, 3, 3, 5))   # Valid elsewhere

    def test_solver_and_uniqueness_count(self):
        # Empty board has >= 2 solutions
        empty_board = Board()
        self.assertEqual(Solver.count_solutions(empty_board, limit=2), 2)

        # Solve an empty board
        self.assertTrue(Solver.solve(empty_board, randomize=True))
        self.assertTrue(Validator.is_complete(empty_board))

    def test_generator_difficulties_and_uniqueness(self):
        gen = Generator()
        for idx, diff in enumerate([Difficulty.EASY, Difficulty.MEDIUM, Difficulty.HARD]):
            puzzle, solution = gen.generate(diff, seed=100 + idx)
            self.assertTrue(Validator.is_complete(solution))
            self.assertEqual(Solver.count_solutions(puzzle, limit=2), 1)
            self.assertGreater(puzzle.count_empty(), 0)
            self.assertLessEqual(puzzle.count_empty(), diff.blanks)

    def test_gui_cell_styling_rules(self):
        # Related units cover row, column, and box (8 + 8 + 4 cells).
        related = related_coords(4, 4)
        self.assertEqual(len(related), 20)
        self.assertIn((4, 0), related)
        self.assertIn((0, 4), related)
        self.assertIn((3, 3), related)
        self.assertNotIn((4, 4), related)
        self.assertNotIn((0, 0), related)

        # Precedence: conflict > selected > same-number > related > given > empty.
        self.assertEqual(
            compute_cell_style(5, True, True, False, True, True),
            (Style.BG_CONFLICT, Style.FG_CONFLICT),
        )
        self.assertEqual(
            compute_cell_style(5, True, True, False, True, False),
            (Style.BG_SELECTED, Style.FG_SELECTED),
        )
        self.assertEqual(
            compute_cell_style(5, True, False, True, True, False),
            (Style.BG_SAME, Style.FG_SAME),
        )
        self.assertEqual(
            compute_cell_style(0, False, False, True, False, False),
            (Style.BG_RELATED, Style.FG_USER),
        )
        self.assertEqual(
            compute_cell_style(9, True, False, False, False, False),
            (Style.BG_GIVEN, Style.FG_GIVEN),
        )
        self.assertEqual(
            compute_cell_style(9, False, False, False, False, False),
            (Style.BG_EMPTY, Style.FG_USER),
        )

    def test_remaining_counts(self):
        board = Board()
        self.assertEqual(remaining_counts(board), {n: 9 for n in range(1, 10)})
        board.set_value(0, 0, 7)
        board.set_value(0, 1, 7)
        self.assertEqual(remaining_counts(board)[7], 7)
        self.assertEqual(remaining_counts(board)[3], 9)

    def test_game_flow_hint_check_and_win(self):
        game = Game(Difficulty.EASY)
        initial_empty = game.board.count_empty()
        self.assertGreater(initial_empty, 0)

        hint = game.get_hint()
        self.assertIsNotNone(hint)
        self.assertEqual(game.board.count_empty(), initial_empty - 1)
        self.assertEqual(game.moves_count, 1)

        check = game.check_board()
        self.assertTrue(check.is_valid_so_far)

        game.auto_solve()
        self.assertTrue(game.is_won)
        self.assertTrue(Validator.is_complete(game.board))


if __name__ == "__main__":
    unittest.main()
