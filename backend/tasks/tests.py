from django.test import TestCase
from datetime import date, timedelta

from .scoring import score_tasks

class ScoringTests(TestCase):
    def test_smart_balance_prioritizes_urgent_and_important(self):
        today = date.today()
        tomorrow = (today + timedelta(days=1)).isoformat()
        next_week = (today + timedelta(days=7)).isoformat()

        tasks = [
            {
                "id": "t1",
                "title": "Low priority later task",
                "due_date": next_week,
                "estimated_hours": 2,
                "importance": 3,
                "dependencies": [],
            },
            {
                "id": "t2",
                "title": "Urgent important task",
                "due_date": tomorrow,
                "estimated_hours": 4,
                "importance": 9,
                "dependencies": [],
            },
        ]

        scored, meta = score_tasks(tasks, strategy="smart_balance")
        self.assertEqual(scored[0]["id"], "t2")
        self.assertGreater(scored[0]["score"], scored[1]["score"])

    def test_fastest_wins_prefers_low_effort(self):
        today = date.today().isoformat()
        tasks = [
            {
                "id": "t1",
                "title": "Big task",
                "due_date": today,
                "estimated_hours": 10,
                "importance": 9,
                "dependencies": [],
            },
            {
                "id": "t2",
                "title": "Quick win",
                "due_date": today,
                "estimated_hours": 1,
                "importance": 6,
                "dependencies": [],
            },
        ]
        scored, meta = score_tasks(tasks, strategy="fastest_wins")
        self.assertEqual(scored[0]["id"], "t2")

    def test_detects_circular_dependencies_meta(self):
        today = date.today().isoformat()
        tasks = [
            {
                "id": "a",
                "title": "Task A",
                "due_date": today,
                "estimated_hours": 2,
                "importance": 5,
                "dependencies": ["b"],
            },
            {
                "id": "b",
                "title": "Task B",
                "due_date": today,
                "estimated_hours": 2,
                "importance": 5,
                "dependencies": ["a"],
            },
        ]
        scored, meta = score_tasks(tasks, strategy="smart_balance")
        self.assertTrue("a" in meta["cycle_nodes"] or "b" in meta["cycle_nodes"])
        for t in scored:
            if t["id"] in meta["cycle_nodes"]:
                self.assertIn("warnings", t)