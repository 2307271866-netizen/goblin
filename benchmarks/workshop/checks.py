import unittest
from app import summary


class SummaryTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(summary(iter([])), {"修好": 0, "记录": 0})

    def test_separate_tickets(self):
        data = [{"ticket": "8", "state": "好"}, {"ticket": "9", "state": "待修"}]
        self.assertEqual(summary(iter(data)), {"修好": 1, "记录": 2})


if __name__ == "__main__":
    unittest.main()
