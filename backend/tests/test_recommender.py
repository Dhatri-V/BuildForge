import os
import sys
import unittest


sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from ml_recommender import recommend_items  # noqa: E402


class RecommenderTest(unittest.TestCase):
    def test_related_item_scores_above_unrelated_item(self):
        results = recommend_items(
            "Python Flask backend",
            ["Flask Python API", "React visual design"],
        )
        self.assertGreater(results[0]["score"], results[1]["score"])

    def test_empty_profile_returns_zero_scores(self):
        self.assertEqual(recommend_items("", ["Python", "React"]), [{"score": 0}, {"score": 0}])


if __name__ == "__main__":
    unittest.main()
