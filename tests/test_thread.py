import re
import unittest

from postpocket import chunker, thread


class ThreadTests(unittest.TestCase):
    def test_posts_have_accurate_counts_and_fit_limits(self):
        identifier = "0123456789ab"
        for size in (1, 1200, 25000):
            for limit in (280, 300, 500):
                with self.subTest(size=size, limit=limit):
                    posts = thread.render("A" * size, identifier, limit)
                    for index, post in enumerate(posts, 1):
                        match = re.match(r"^\[(\d+)/(\d+) \| (\d+) chars\]\n", post)
                        self.assertIsNotNone(match)
                        self.assertEqual(tuple(map(int, match.groups())), (index, len(posts), len(post)))
                        self.assertLessEqual(len(post), limit)
                    self.assertIn("https://x.com/compose?text=", posts[0])
                    self.assertIn("decoder.html", posts[0])
                    self.assertEqual(chunker.join("\n\n---\n\n".join(posts))[1], "A" * size)

    def test_intro_must_fit(self):
        with self.assertRaises(ValueError):
            thread.render("AAA", "0123456789ab", 100)
