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

    def test_pack_and_unpack_are_explicit_stubs(self):
        for command in ("pack", "unpack"):
            with self.subTest(command=command), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    main([command])
                self.assertEqual(error.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
