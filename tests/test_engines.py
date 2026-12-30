import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import engines  # noqa: E402
from run_units import Stop  # noqa: E402


class EnginesTest(unittest.TestCase):
    def test_select_returns_an_engine_for_each_name(self):
        for name, (module, kind) in engines.ENGINES.items():
            engine = engines.select(name)
            self.assertEqual((type(engine).__module__, type(engine).__name__), (module, kind))
            self.assertEqual(engine.program, name)

    def test_a_new_interpreter_imports_a_family_alone(self):
        done = subprocess.run([sys.executable, "-c", "import engine_docker"], cwd=str(ROOT / "tools"), capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_an_unknown_engine_stops_with_the_list(self):
        with self.assertRaises(Stop) as raised:
            engines.select("lxd")
        expected = f"Unknown engine lxd. The engines are: {', '.join(engines.ENGINES)}."
        self.assertEqual((raised.exception.code, str(raised.exception)), (2, expected))

    def test_a_missing_program_stops_with_the_list(self):
        with self.assertRaises(Stop) as raised:
            engines.Engine("no-such-program-xyz").call("--version")
        expected = f"The command no-such-program-xyz was not found. The engines are: {', '.join(engines.ENGINES)}."
        self.assertEqual((raised.exception.code, str(raised.exception)), (2, expected))


if __name__ == "__main__":
    unittest.main()
