"""Tests de fiabilité pour l'Algorithme 2 : QTSEM (e)."""

import unittest

from trust_sc import VotingRound, qtsem


class TestAlgorithm2QTSEM(unittest.TestCase):
    def test_paper_worked_example(self):
        """Exemple exact de l'article (12 exécutants, 3 rounds, vainqueurs: e4, e11, e12)."""
        executors = [f"e{i}" for i in range(1, 13)]

        round1 = VotingRound(
            candidates=["e3", "e7", "e4", "e2"],
            preferences={
                "e1": ["e4", "e3", "e7", "e2"],
                "e5": ["e3", "e2", "e4", "e7"],
                "e6": ["e4", "e3", "e7", "e2"],
                "e8": ["e4", "e3", "e2", "e7"],
                "e9": ["e3", "e7", "e4", "e2"],
                "e10": ["e4", "e3", "e2", "e7"],
                "e11": ["e4", "e2", "e3", "e7"],
                "e12": ["e7", "e4", "e2", "e3"],
            },
        )
        round2 = VotingRound(
            candidates=["e9", "e8", "e10", "e11"],
            preferences={
                "e1": ["e9", "e11", "e8", "e10"],
                "e2": ["e11", "e9", "e8", "e10"],
                "e3": ["e11", "e8", "e10", "e9"],
                "e4": ["e9", "e10", "e8", "e11"],
                "e5": ["e8", "e11", "e10", "e9"],
                "e6": ["e11", "e9", "e10", "e8"],
                "e7": ["e9", "e10", "e8", "e11"],
                "e12": ["e11", "e8", "e10", "e9"],
            },
        )
        round3 = VotingRound(
            candidates=["e1", "e5", "e12", "e6"],
            preferences={
                "e2": ["e12", "e6", "e5", "e1"],
                "e3": ["e12", "e1", "e5", "e6"],
                "e4": ["e6", "e5", "e12", "e1"],
                "e7": ["e5", "e12", "e1", "e6"],
                "e8": ["e6", "e12", "e1", "e5"],
                "e9": ["e1", "e6", "e5", "e12"],
                "e10": ["e5", "e12", "e6", "e1"],
                "e11": ["e1", "e12", "e5", "e6"],
            },
        )

        result = qtsem(executors, predefined_rounds=[round1, round2, round3])

        # Exact winners from paper: {e4, e11, e12}
        self.assertEqual(result.winners, ["e4", "e11", "e12"])
        # Round 1 & 2 resolved at 1st preference; Round 3 tied 2-2-2-2 and resolved at 2nd preference
        self.assertEqual(result.rounds_history[0]["resolved_at_rank"], 1)
        self.assertEqual(result.rounds_history[1]["resolved_at_rank"], 1)
        self.assertEqual(result.rounds_history[2]["resolved_at_rank"], 2)
        self.assertEqual(result.rounds_history[2]["vote_history"][1]["e12"], 4)

    def test_selects_highest_quality_when_truthful(self):
        executors = [f"e{i}" for i in range(1, 9)]
        quality = {
            "e1": 0.2, "e2": 0.9, "e3": 0.5, "e4": 0.7,
            "e5": 0.1, "e6": 0.4, "e7": 0.8, "e8": 0.95,
        }
        result = qtsem(executors, group_size=4, true_quality=quality, seed=None)
        # Round 1: {e1,e2,e3,e4} -> e2; Round 2: {e5,e6,e7,e8} -> e8
        self.assertEqual(result.winners, ["e2", "e8"])

    def test_empty_executors(self):
        result = qtsem([])
        self.assertEqual(result.winners, [])
        self.assertEqual(result.rounds_history, [])


if __name__ == "__main__":
    unittest.main()
