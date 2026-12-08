"""A battle report can wait behind native results and reward windows."""
import unittest

from capture.battle_movement import BattleMovements


class BattleMovementVisibilityTests(unittest.TestCase):
    def setUp(self):
        self.context = "NA:42"
        self.goal = {"active": True, "baseline": 1000000, "target": 500000,
                     "reset_generation": 1, "since_utc": "2026-12-06T20:00:00Z"}
        self.movements = BattleMovements()
        self.movements.observe_account(self.context, 1100000, 0)
        self.movements.watch(self.context, 38, self.goal, 1)

    def finalize(self, now):
        self.movements.finalize({
            "status": "final", "region": "NA", "account_id": "42", "battle_id": 38,
            "credits": {"gross": 120000, "expenses": {"repair": 40000}},
        }, now)

    def display(self, now, current, ready=False, covered=False):
        goal = dict(self.goal, current=current)
        return self.movements.presentation(
            self.context, goal, self.goal["baseline"] + current, ready, now, covered=covered)

    def test_report_keeps_exact_prebattle_progress_behind_long_reward_windows(self):
        self.finalize(2)
        for now in (3, 30, 95):
            pending, event = self.display(now, 180000, covered=True)
            self.assertIsNone(event)
            self.assertEqual(pending["start"], 100000)

        pending, event = self.display(96, 180000, ready=True)
        self.assertIsNone(pending)
        self.assertEqual((event["start"], event["end"]), (100000, 180000))
        self.assertEqual((event["gross"], event["expenses"], event["net"]), (120000, 40000, 80000))
        self.assertEqual(self.display(97, 180000, covered=True), (None, event))
        self.movements.acknowledge(self.context, event["id"])
        self.assertEqual(self.display(98, 180000, ready=True), (None, None))

    def test_wait_for_report_extends_while_the_client_is_covered(self):
        for now in (3, 40):
            pending, event = self.display(now, 180000, covered=True)
            self.assertIsNone(event)
            self.assertEqual(pending["start"], 100000)
        self.assertIsNotNone(self.display(41, 180000, ready=True)[0])
        self.assertEqual(self.display(48, 180000, ready=True), (None, None))

    def test_other_wallet_income_stays_in_the_base_of_the_battle_animation(self):
        self.finalize(2)
        self.display(3, 200000, covered=True)
        pending, event = self.display(35, 200000, covered=True)
        self.assertIsNone(event)
        self.assertEqual(pending["start"], 120000)
        _, event = self.display(36, 200000, ready=True)
        self.assertEqual(event["net"], 80000)
        self.assertEqual((event["start"], event["end"]), (120000, 200000))

    def test_unchanged_wallet_does_not_invent_a_goal_movement(self):
        self.finalize(2)
        self.display(3, 100000, covered=True)
        _, event = self.display(36, 100000, ready=True)
        self.assertEqual(event["net"], 80000)
        self.assertIsNone(event["start"])

    def test_late_watch_rejects_a_wallet_sample_from_after_the_battle_started(self):
        self.movements = BattleMovements()
        self.movements.observe_account(self.context, 1180000, 70)
        self.movements.watch(self.context, 38, self.goal, 75, sample_before=10)
        self.finalize(75)
        _, event = self.display(80, 180000, ready=True)
        self.assertEqual(event["net"], 80000)
        self.assertIsNone(event["start"])
