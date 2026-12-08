# -*- coding: utf-8 -*-
"""Record exact credit rewards from successful native loot-box processors."""
import datetime
import traceback
import uuid
from .wallet import exact_amount, safe_text, HOLIDAY_REWARD_TITLES


def _credits_from_opening(context):
    bonuses = context.get("bonus") if isinstance(context, dict) else None
    if not isinstance(bonuses, (list, tuple)):
        return None
    credits = 0
    for reward in bonuses:
        if not isinstance(reward, dict):
            return None
        if "credits" in reward:
            amount = exact_amount(reward["credits"])
            if amount is None or amount < 0:
                return None
            credits += amount
    return exact_amount(credits) if credits > 0 else None


def coupon_receipt(context, receipt_id, title, count, now):
    credits = _credits_from_opening(context)
    if credits is None:
        return None
    name = u"Raspado de cup\u00f3n del Pase de batalla"
    if title:
        name += u": " + safe_text(title)
    if exact_amount(count) is not None and count > 1:
        name += u" (x%s)" % count
    return {"id": "coupon:" + receipt_id, "kind": "battlePassVoucher", "occurred_at": now,
            "battle_id": None, "credits": credits, "included_in_battle": False,
            "title": name, "parts": []}


def _holiday_receipt(context, receipt_id, kind, now):
    credits = _credits_from_opening(context)
    if credits is None:
        return None
    return {"id": kind + ":" + receipt_id, "kind": kind, "occurred_at": now,
            "battle_id": None, "credits": credits, "included_in_battle": False,
            "title": HOLIDAY_REWARD_TITLES[kind], "parts": []}


class _OpeningObserver(object):
    def __init__(self, owner, processor_class, collect):
        self.processor_class = processor_class
        original = processor_class._successHandler
        self.original = getattr(original, "im_func", original)
        self.active = True
        observer = self

        def wrapped(processor, code, ctx=None):
            receipt = None
            if observer.active and owner._alive and not owner.replay.isPlaying():
                try:
                    # A processor instance represents one opening, even if the
                    # same callback is handled again.
                    identity = getattr(processor, "_credit_ledger_opening_id", None) or uuid.uuid4().hex
                    now = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
                    receipt = collect(processor, ctx, identity, now)
                except Exception:
                    print("[CreditLedger] opening receipt extraction unavailable")
                    traceback.print_exc()
            # Preserve native return values and exceptions. Only a successful
            # native result may be committed as a credit receipt.
            result = observer.original(processor, code, ctx)
            if receipt is not None and getattr(result, "success", False):
                try:
                    first_time = getattr(processor, "_credit_ledger_opening_time", None)
                    if first_time is None:
                        processor._credit_ledger_opening_id = identity
                        processor._credit_ledger_opening_time = receipt["occurred_at"]
                    else:
                        receipt["occurred_at"] = first_time
                    owner.accept_receipt(receipt)
                except Exception:
                    print("[CreditLedger] opening receipt could not be stored")
                    traceback.print_exc()
            return result

        self.wrapper = wrapped
        processor_class._successHandler = wrapped

    def close(self):
        self.active = False
        current = self.processor_class._successHandler
        if getattr(current, "im_func", current) is self.wrapper:
            self.processor_class._successHandler = self.original


class CouponObserver(_OpeningObserver):
    def __init__(self, owner):
        from battle_pass_common import BATTLE_PASS_TICKETS_EVENT
        from gui.shared.gui_items.processors.loot_boxes import LootBoxSystemOpenProcessor

        def collect(processor, context, identity, now):
            box = processor._getLootBox()
            if box is not None:
                box_type = box.getType()
                if box_type == BATTLE_PASS_TICKETS_EVENT:
                    return coupon_receipt(context, identity, box.getUserName(), processor._getCount(), now)
                if box_type == "newYear_premium":
                    return _holiday_receipt(context, identity, "holidayLootBox", now)
            return None

        _OpeningObserver.__init__(self, owner, LootBoxSystemOpenProcessor, collect)


class HolidayBoxObserver(_OpeningObserver):
    def __init__(self, owner):
        from holiday_ops.processor import ApplyHOCoinProcessor, HOLootBoxOpenProcessor

        def collect(processor, context, identity, now):
            kind = "holidayGiftTerminal" if isinstance(processor, ApplyHOCoinProcessor) else "holidayLootBox"
            return _holiday_receipt(context, identity, kind, now)

        _OpeningObserver.__init__(self, owner, HOLootBoxOpenProcessor, collect)
