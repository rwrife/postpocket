import contextlib
import io
import unittest

from postpocket.cli import main


class CliTests(unittest.TestCase):
    def test_doctor_reports_environment(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(main(["doctor"]), 0)
        self.assertIn("Python", output.getvalue())
        self.assertIn("Postpocket", output.getvalue())

if __name__ == "__main__":
    unittest.main()
