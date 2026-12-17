import subprocess
import sys
import unittest
from pathlib import Path

from sokoban_check import parse, reachable, solve

ROOT = Path(__file__).resolve().parent
SCRIPT = ROOT / "sokoban_check.py"


class SolverTests(unittest.TestCase):
    def check_example(self, filename, expected):
        result = solve(*parse((ROOT / filename).read_text(encoding="utf-8")))
        self.assertEqual(result[:2], expected)

    def test_one_push(self):
        self.check_example("solvable.txt", ("SOLVABLE", 1))

    def test_corner_deadlock(self):
        self.check_example("unsolvable.txt", ("UNSOLVABLE", None))

    def test_two_boxes(self):
        self.check_example("two-box.txt", ("SOLVABLE", 4))

    def test_already_solved(self):
        self.assertEqual(solve(*parse("#@*#"))[:2], ("SOLVABLE", 0))

    def test_open_edge_solves(self):
        self.assertEqual(solve(*parse("@$."))[:2], ("SOLVABLE", 1))

    def test_open_edge_cannot_push_outside(self):
        self.assertEqual(solve(*parse("$@."))[:2], ("UNSOLVABLE", None))

    def test_ragged_rows_stay_finite(self):
        floor, goals, boxes, player = parse("@  \n$\n.")
        self.assertEqual(reachable(floor, boxes, player), {(0, 0), (1, 0), (2, 0)})
        self.assertEqual(solve(floor, goals, boxes, player)[:2], ("SOLVABLE", 1))

    def test_unknown_is_not_unsolvable(self):
        self.assertEqual(solve(*parse("@$ ."), max_states=1), ("UNKNOWN", None, 1))

    def test_bound_does_not_change_proven_unsolvable(self):
        self.assertEqual(solve(*parse("$@."), max_states=1), ("UNSOLVABLE", None, 1))

    def test_invalid_inputs(self):
        for text in ("", "@@$.","$.","@$","@?$.","@.", "@$$."):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse(text)

    def test_goal_under_player(self):
        self.assertEqual(solve(*parse(" +$"))[:2], ("UNSOLVABLE", None))

    def test_whitespace_is_floor(self):
        floor, _, _, _ = parse("@$. ")
        self.assertIn((3, 0), floor)
        self.assertNotIn((4, 0), floor)


class CLITests(unittest.TestCase):
    def run_level(self, level, *options):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *options, "-"],
            input=level, text=True, capture_output=True, timeout=5,
        )

    def test_exit_codes(self):
        for text, options, code, verdict in (
            ("@$.", (), 0, "SOLVABLE"),
            ("$@.", (), 1, "UNSOLVABLE"),
            ("@$ .", ("--max-states", "1"), 2, "UNKNOWN"),
            ("@@$.", (), 3, "INVALID"),
            ("@$.", ("--max-states", "0"), 3, "INVALID"),
        ):
            with self.subTest(verdict=verdict, options=options):
                result = self.run_level(text, *options)
                self.assertEqual(result.returncode, code)
                self.assertTrue((result.stdout + result.stderr).startswith(verdict)
                                or "INVALID:" in result.stderr)

    def test_missing_file(self):
        result = subprocess.run([sys.executable, str(SCRIPT), str(ROOT / "does-not-exist.txt")],
                                capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 3)
        self.assertIn("INVALID:", result.stderr)


if __name__ == "__main__":
    unittest.main()
