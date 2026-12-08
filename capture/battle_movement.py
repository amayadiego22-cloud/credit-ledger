# -*- coding: utf-8 -*-
"""Transient post-battle presentation from the native financial report."""
from collections import OrderedDict

from .wallet import exact_amount

_SAMPLE_AGE = 90
_REPORT_WAIT = 7
_BALANCE_WAIT = 4
_BATTLE_AGE = 3600
_QUEUE_LIMIT = 32


def _goal_reference(goal):
    if not goal.get("active"):
        return None
    baseline = exact_amount(goal.get("baseline"))
    target = exact_amount(goal.get("target"))
    generation = exact_amount(goal.get("reset_generation"))
    if baseline is None or target is None or target <= 0 or generation is None:
        return None
    return baseline, target, generation, goal.get("since_utc")


class BattleMovements(object):
    """Watch only arenas entered in this game process and retire shown reports."""

    def __init__(self):
        self._samples = OrderedDict()
        self._battles = OrderedDict()

    def observe_account(self, context, balance, now):
        self._samples.pop(context, None)
        self._samples[context] = (now, exact_amount(balance))
        if len(self._samples) > _QUEUE_LIMIT:
            self._samples.popitem(last=False)

    def watch(self, context, battle_id, goal, now, sample_before=None):
        identity = context + ":" + str(battle_id)
        self._expire(now)
        if identity in self._battles:
            return
        sample = self._samples.get(context)
        boundary = now if sample_before is None else sample_before
        if sample is not None and not 0 <= boundary - sample[0] <= _SAMPLE_AGE:
            sample = None
        reference = _goal_reference(goal)
        self._battles[identity] = {"id": identity, "account_context": context,
                                   "created": now, "sample": sample, "reference": reference,
                                   "seen": None,
                                   "result": None, "published": None, "shown": False}
        if len(self._battles) > _QUEUE_LIMIT:
            self._battles.popitem(last=False)

    def finalize(self, record, now):
        if record.get("status") != "final":
            return
        context = record["region"] + ":" + str(record["account_id"])
        identity = context + ":" + str(record["battle_id"])
        battle = self._battles.get(identity)
        if (battle is None or battle["result"] is not None or
                now - battle["created"] > _BATTLE_AGE):
            return
        credits = record["credits"]
        gross = exact_amount(credits["gross"])
        expenses = exact_amount(sum(credits["expenses"].values()))
        if gross is None or expenses is None or (gross == 0 and expenses == 0):
            battle["shown"] = True
            return
        battle["result"] = {"gross": gross, "expenses": expenses, "net": gross - expenses}
        battle["finalized"] = now

    def _expire(self, now):
        for identity, row in list(self._battles.items()):
            if now - row["created"] > _BATTLE_AGE:
                del self._battles[identity]

    def presentation(self, context, goal, balance, ready, now, covered=False):
        """Keep a verified report pending until the player can see the widget."""
        self._expire(now)
        battles = [row for row in self._battles.values()
                   if row["account_context"] == context and not row["shown"]]
        if not battles:
            return None, None
        # Deliver verified reports in order. While waiting for results, only the
        # most recent arena can hold the live wallet's progress on screen.
        battle = next((row for row in battles if row["result"] is not None), battles[-1])
        if battle["published"] is not None:
            return None, battle["published"]
        if battle["seen"] is None:
            battle["seen"] = now
        common = {"id": battle["id"], "account_context": context,
                  "start": None, "target": None, "reset_generation": None}
        sample = battle["sample"]
        live_reference = _goal_reference(goal)
        if (sample is not None and sample[1] is not None and live_reference is not None and
                live_reference == battle["reference"]):
            common.update(start=exact_amount(sample[1] - live_reference[0]), target=live_reference[1],
                          reset_generation=live_reference[2])
        result = battle["result"]
        if result is None:
            if covered:
                battle["seen"] = now
            return (common, None) if now - battle["seen"] < _REPORT_WAIT else (None, None)

        progress = exact_amount(goal.get("current"))
        start = common["start"]
        same_battle_delta = (start is not None and sample[1] is not None and
                             start + result["net"] == progress and balance is not None and
                             sample[1] + result["net"] == balance and
                             exact_amount(start + result["gross"]) is not None)
        wait_for_balance = (start is not None and not same_battle_delta and
                            now - max(battle["finalized"], battle["seen"]) < _BALANCE_WAIT)
        # The wallet can synchronize a mission reward or another movement
        # together with the result. Show exactly the battle's increment within
        # the observed progress, leaving the other movement in the starting value.
        visual_start = start if same_battle_delta else None
        if (not wait_for_balance and start is not None and progress is not None and
                progress != start and balance is not None):
            candidate = exact_amount(progress - result["net"])
            if (candidate is not None and live_reference[0] + candidate >= 0 and
                    exact_amount(candidate + result["gross"]) is not None):
                visual_start = candidate
        if not ready or wait_for_balance:
            return dict(common, start=start if wait_for_balance or progress == start else visual_start), None
        event = dict(common, **result)
        event["start"] = visual_start
        event["end"] = progress if visual_start is not None else None
        battle["published"] = event
        return None, event

    def acknowledge(self, context, identity):
        battle = self._battles.get(identity)
        if (battle is not None and not battle["shown"] and battle["account_context"] == context and
                battle["published"] is not None):
            battle["shown"] = True
            return True
        return False
