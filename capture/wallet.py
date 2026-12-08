# -*- coding: utf-8 -*-
"""Account balance observations and native reward receipts, without game imports."""
from __future__ import division
import copy
import datetime
import re

try:
    integer_types = (int, long)
    string_types = (basestring,)
    text_type = unicode
except NameError:
    integer_types = (int,)
    string_types = (str,)
    text_type = str


def exact_amount(value):
    if isinstance(value, bool) or not isinstance(value, integer_types):
        return None
    return value if abs(value) <= 9007199254740991 else None


def safe_text(value, limit=180):
    if not isinstance(value, string_types):
        return ""
    if not isinstance(value, text_type):
        value = value.decode("utf-8", "replace")
    return re.sub(r"<[^>]*>", "", value).replace("\x00", "").strip()[:limit]


def message_time(message, now):
    for field in ("sentTime", "createdAt"):
        value = getattr(message, field, None)
        if isinstance(value, (int, float)) and not isinstance(value, bool) and 946684800 <= value < 4102444800:
            return datetime.datetime.utcfromtimestamp(value).strftime("%Y-%m-%dT%H:%M:%SZ")
    return now


REWARD_KINDS = {
    "tokenQuests": u"Misi\u00f3n / recompensa",
    "potapovQuestBonus": u"Misi\u00f3n de campa\u00f1a",
    "personalMission3Quest": u"Misi\u00f3n de campa\u00f1a",
    "personalMission4Quest": u"Misi\u00f3n de campa\u00f1a",
    "hangarQuests": u"Misi\u00f3n adicional",
    "rankedQuests": u"Misi\u00f3n de clasificaci\u00f3n",
    "royaleQuests": u"Misi\u00f3n de evento",
    "battlePassReward": u"Recompensa del pase de batalla",
    "piggyBankSmashed": u"Almac\u00e9n de reserva",
    "invoiceReceived": u"Abono / retirada de cr\u00e9ditos",
}


HOLIDAY_REWARD_TITLES = {
    "holidayAdvent": u"Calendario de Adviento",
    "holidayGiftTerminal": u"Terminal de regalos",
    "holidayLootBox": u"Caja navide\u00f1a",
}

_ADVENT_OPEN = re.compile(r"advent:day:[0-9]+:open\Z")


def reward_receipt(message, kind, now, resolve_name=None, invoice_amount=None):
    """Whitelist actual credit fields; never infer amounts from quest definitions."""
    if kind != "battleResults" and kind not in REWARD_KINDS:
        return None
    data = getattr(message, "data", None)
    message_id = getattr(message, "messageId", None)
    if not isinstance(data, dict) or isinstance(message_id, bool) or message_id in (None, "", 0):
        return None
    battle_id = data.get("arenaUniqueID")
    if isinstance(battle_id, bool) or not isinstance(battle_id, integer_types + string_types):
        battle_id = None
    else:
        battle_id = text_type(battle_id)
    parts = []
    detailed = data.get("detailedRewards")
    if isinstance(detailed, dict):
        for quest_id, reward in sorted(detailed.items(), key=lambda item: text_type(item[0]))[:256]:
            if not isinstance(quest_id, string_types + integer_types) or not isinstance(reward, dict):
                continue
            amount = exact_amount(reward.get("credits"))
            if amount is None or amount == 0:
                continue
            identity = safe_text(text_type(quest_id))
            if kind == "tokenQuests" and (_ADVENT_OPEN.match(identity) or
                                          identity.startswith("advent:progression:")):
                parts.append({"quest_id": identity, "kind": "holidayAdvent",
                              "title": HOLIDAY_REWARD_TITLES["holidayAdvent"],
                              "credits": amount, "name_resolved": True})
            else:
                name = safe_text(resolve_name(identity)) if resolve_name is not None else ""
                parts.append({"quest_id": identity, "title": name or u"Misi\u00f3n " + identity,
                              "credits": amount, "name_resolved": bool(name)})
    amount = sum(part["credits"] for part in parts) if parts else None
    if kind == "invoiceReceived":
        # Adapter checks INVOICE_ASSET.CREDITS/DATA before supplying this delta.
        amount = exact_amount(invoice_amount)
    elif kind == "piggyBankSmashed":
        amount = exact_amount(data.get("currencyReserveCredits", data.get("credits")))
        if amount is None or amount <= 0:
            return None
    elif kind != "battleResults" and amount is None:
        amount = exact_amount(data.get("credits"))
    if kind == "battleResults" and not parts:
        return None
    if amount is None or amount == 0:
        return None
    receipt_kind = kind
    title = REWARD_KINDS.get(kind, u"Misiones de la partida")
    if kind == "tokenQuests" and parts and all(part.get("kind") == "holidayAdvent" for part in parts):
        receipt_kind, title = "holidayAdvent", HOLIDAY_REWARD_TITLES["holidayAdvent"]
    return {"id": kind + ":" + text_type(message_id), "kind": receipt_kind,
            "occurred_at": message_time(message, now), "battle_id": battle_id,
            "credits": amount, "included_in_battle": kind == "battleResults",
            "title": title, "parts": parts}


class WalletBook(object):
    def __init__(self, data=None):
        self.data = copy.deepcopy(data) if data is not None else {"schema": 1, "accounts": {}}
        if not isinstance(self.data, dict) or self.data.get("schema") != 1 or not isinstance(self.data.get("accounts"), dict):
            raise ValueError("invalid wallet document")
        for account in self.data["accounts"].values():
            if not isinstance(account, dict) or not isinstance(account.get("receipts", {}), dict):
                raise ValueError("invalid wallet account")
            for field in ("baseline", "balance"):
                if account.get(field) is not None and exact_amount(account[field]) is None:
                    raise ValueError("invalid saved wallet balance")

    def _account(self, region, account_id):
        key = region + ":" + str(account_id)
        return self.data["accounts"].setdefault(key, {"baseline": None, "balance": None,
                  "started_at": None, "observed_at": None, "receipts": {}})

    def observe(self, region, account_id, balance, now):
        if exact_amount(balance) is None or balance < 0:
            return False
        account = self._account(region, account_id)
        changed = account["baseline"] is None or account["balance"] != balance
        if account["baseline"] is None:
            account["baseline"] = balance
            account["started_at"] = now
        if changed:
            account["previous_balance"] = account["balance"]
            account["previous_observed_at"] = account["observed_at"]
            account["balance"] = balance
            account["observed_at"] = now
        return changed

    def credit_increase(self, region, account_id):
        account = self._account(region, account_id)
        before = exact_amount(account.get("previous_balance"))
        after = exact_amount(account.get("balance"))
        if before is not None and after is not None and 0 <= before < after:
            return {"start": account.get("previous_observed_at"),
                    "end": account.get("observed_at"), "credits": after - before}
        return None

    def upsert_receipt(self, region, account_id, receipt):
        account = self._account(region, account_id)
        old = account["receipts"].get(receipt["id"])
        if old == receipt:
            return False
        account["receipts"][receipt["id"]] = copy.deepcopy(receipt)
        return True

    def receipts(self, region, account_id):
        return copy.deepcopy(list(self._account(region, account_id)["receipts"].values()))

    def reconciliation(self, region, account_id, ledger, live_balance, period=None):
        account = self._account(region, account_id)
        baseline = account["baseline"]
        cutoff = account["started_at"]
        if period is not None and period.get("since_utc") is not None:
            baseline = period.get("baseline")
            cutoff = period["since_utc"]
        if baseline is None or live_balance is None:
            return {"ready": False, "baseline": baseline, "balance": live_balance,
                    "started_at": cutoff}
        battle_net = ledger.summary(region, account_id, since_utc=cutoff)["net_credits"]
        receipts = self.receipts(region, account_id)
        if period is not None:
            from .history import receipt_visible
            period = dict(period)
            period["excluded_receipts"] = frozenset(period.get("excluded_receipts", []))
        # Explicit battle + quest IDs identify the same award even if the server
        # repeats it through two message types. Client sequence IDs are not used.
        included = set((r.get("battle_id"), p["quest_id"]) for r in receipts
                       if r.get("included_in_battle") and r.get("battle_id")
                       for p in r.get("parts", []))
        external = 0
        for receipt in receipts:
            if receipt.get("included_in_battle"):
                continue
            if period is not None:
                if not receipt_visible(receipt, period):
                    continue
            elif receipt["occurred_at"] < cutoff:
                continue
            parts = receipt.get("parts", [])
            if parts:
                external += sum(p["credits"] for p in parts if not receipt.get("battle_id") or
                                (receipt["battle_id"], p["quest_id"]) not in included)
            else:
                external += receipt["credits"]
        change = live_balance - baseline
        return {"ready": True, "baseline": baseline, "balance": live_balance,
                "started_at": cutoff, "change": change, "battle_net": battle_net,
                "external_credits": external, "unclassified": change - battle_net - external,
                "reconciled_balance": live_balance}
