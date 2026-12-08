# -*- coding: utf-8 -*-
"""Read native finance record objects; do not reproduce economy multipliers.

The selection/record names are checked against the installed 2.4.1.0 report.
The aggregate total has been compared with a real battle report. Reserve
components use that same effective column; they are already in gross credits.
"""
import struct
import math

try:
    integer_types = (int, long)
    binary_types = (str, bytearray, buffer)
    string_types = (basestring,)
    text_type = unicode
except NameError:
    integer_types = (int,)
    binary_types = (bytes, bytearray, memoryview)
    string_types = (str,)
    text_type = str

POLICY = "wot-2.4.1-total-credits-v1"


class NativeFinanceError(ValueError):
    pass


def _integer(value, name):
    # Native CurrencyValueModel is a real-valued model. Integer-valued floats
    # are exact credit amounts; fractional, non-finite and unsafe values aren't.
    if (isinstance(value, float) and not math.isnan(value) and not math.isinf(value)
            and abs(value) <= 9007199254740991 and value == int(value)):
        return int(value)
    if isinstance(value, bool) or not isinstance(value, integer_types):
        raise NativeFinanceError("native %s is not an exact integer credit amount (%s)" %
                                 (name, type(value).__name__))
    return value


def _reserve_breakdown(effective, gross):
    """Use monetary replay deltas, never multiply advertised reserve rates.

    These are the installed report's BOOSTERS_CREDITS and
    BATTLE_PAYMENTS_CREDITS record names. The two personal names are added by
    getRecord, and a missing replay entry contributes an observed zero.
    """
    personal = _integer(effective.getRecord("boosterCredits", "boosterCreditsFactor100"),
                        "personal reserve")
    clan = _integer(effective.getRecord("orderCreditsFactor100"), "clan reserve")
    if personal < 0 or clan < 0 or personal + clan > gross:
        raise NativeFinanceError("native reserve components do not fit gross credits")
    return {"personal": personal, "clan": clan}


def _financial_row(records, premium):
    """Read one actual report column, including its already-adjusted expenses."""
    if not isinstance(records, (tuple, list)) or len(records) != 6:
        raise NativeFinanceError("native money row does not match 2.4.1")
    effective = records[1] if premium else records[0]
    additional = records[3]
    gross = _integer(effective.getRecord("credits", "originalCreditsToDraw",
                                         "originalCreditsToDrawSquad"), "gross")
    if gross < 0:
        raise NativeFinanceError("negative gross requires explicit penalty handling")
    row = {"gross": gross, "other": 0}
    for category, field in (("repair", "autoRepairCost"),
                            ("ammo", "autoLoadCredits"),
                            ("consumables", "autoEquipCredits")):
        signed = _integer(additional.getRecord(field), field)
        if signed > 0:
            raise NativeFinanceError("native expense has an unexpected positive sign")
        row[category] = -signed
    native_net = _integer(gross + additional.getRecord(
        "autoRepairCost", "autoLoadCredits", "autoEquipCredits"), "net")
    row["net"] = gross - row["repair"] - row["ammo"] - row["consumables"]
    if row["net"] != native_net:
        raise NativeFinanceError("native financial row does not reconcile")
    return row, effective


def _vehicle_id(value):
    if isinstance(value, bool) or not isinstance(value, string_types + integer_types):
        raise NativeFinanceError("native vehicle identity is invalid")
    value = text_type(value)
    if not value.isdigit() or not 0 < int(value) < 2147483648:
        raise NativeFinanceError("native vehicle identity is invalid")
    return text_type(int(value))


def _vehicle_rows(personal, iterator, personal_raw, premium, totals, aggregate_reserves):
    """Pair native ordered vehicle items with rows AFTER the aggregate.

    The report appends vehicle identities and economics chains in the same
    loop. Dictionary order and the sorted snapshot order are not this order.
    Every attribution must reconcile before any of it may be shown.
    """
    identities = []
    for value in personal.getVehicleItemsIterator():
        if not isinstance(value, (tuple, list)) or len(value) != 2:
            raise NativeFinanceError("native vehicle item row is invalid")
        identities.append(_vehicle_id(value[0]))
        if len(identities) > 64:
            raise NativeFinanceError("native vehicle rows exceed the limit")
    expected = [_vehicle_id(key) for key in personal_raw if key != "avatar"]
    if (not identities or len(set(identities)) != len(identities) or
            len(set(expected)) != len(expected) or set(identities) != set(expected)):
        raise NativeFinanceError("native vehicle identities do not match the result")
    rows = []
    for identity in identities:
        records = next(iterator, None)
        if records is None:
            raise NativeFinanceError("native per-vehicle financial row is missing")
        row, effective = _financial_row(records, premium)
        row["vehicle_type_id"] = identity
        try:
            row["reserves"] = _reserve_breakdown(effective, row["gross"])
        except Exception:
            # Optional reserve attribution must not hide verified tank income.
            pass
        rows.append(row)
    if next(iterator, None) is not None:
        raise NativeFinanceError("native per-vehicle financial rows are excessive")
    for field in ("gross", "repair", "ammo", "consumables", "other", "net"):
        if sum(row[field] for row in rows) != totals[field]:
            raise NativeFinanceError("native per-vehicle %s does not reconcile" % field)
    if (aggregate_reserves is not None and all("reserves" in row for row in rows) and
            any(sum(row["reserves"][kind] for row in rows) != aggregate_reserves[kind]
                for kind in ("personal", "clan"))):
        # Some modes expose shared reserve adjustments only at aggregate level.
        # Keep exact finance while declining unverified individual bonus shares.
        for row in rows:
            row.pop("reserves", None)
    return rows


def derive_credits(results, create_reusable=None):
    personal_raw = results.get("personal", {}) if isinstance(results, dict) else {}
    vehicles = [value for key, value in personal_raw.items() if key != "avatar"]
    if not vehicles:
        raise NativeFinanceError("personal vehicle records are missing")
    replay_steps = []
    for vehicle in vehicles:
        replay = vehicle.get("creditsReplay") if isinstance(vehicle, dict) else None
        if not isinstance(replay, binary_types):
            raise NativeFinanceError("native creditsReplay buffer is missing")
        raw = bytes(replay)
        if len(raw) < 2:
            raise NativeFinanceError("native creditsReplay header is incomplete")
        count = struct.unpack("<H", raw[:2])[0]
        if len(raw) != 2 + 4 * count:
            raise NativeFinanceError("native creditsReplay length is invalid")
        replay_steps.append(count)
    if create_reusable is None:
        from gui.battle_results.reusable import createReusableInfo
        create_reusable = createReusableInfo
    reusable = create_reusable(results)
    personal = reusable.personal
    premium = personal.hasAnyPremium
    if not isinstance(premium, bool):
        raise NativeFinanceError("hasAnyPremium is not the expected property")
    # RecordsIterator yields the aggregate FIRST and then per-vehicle rows.
    # Reading every row would count the aggregate and its components twice.
    iterator = iter(personal.getMoneyRecords())
    aggregate = next(iterator, None)
    if aggregate is None:
        raise NativeFinanceError("native result has no aggregate financial row")
    totals, effective = _financial_row(aggregate, premium)
    rows = [dict(totals)]
    result = {"policy": POLICY, "row_kind": "aggregate", "has_any_premium": premium,
            "is_wot_plus": bool(personal.isWotPlus), "rows": rows,
            "totals": totals, "credits_replay_steps": replay_steps,
            "compared_with_real_report": False}
    try:
        result["reserves"] = _reserve_breakdown(effective, totals["gross"])
    except Exception as error:
        # An unavailable optional breakdown must not discard verified income.
        # Omission stays unknown in legacy/history views, rather than zero.
        result["reserves_error"] = type(error).__name__
    try:
        result["vehicle_rows"] = _vehicle_rows(personal, iterator, personal_raw,
            premium, totals, result.get("reserves"))
    except Exception as error:
        # Legacy/native mode variants can omit attribution. Retain the exact
        # aggregate instead of inventing allocations or dropping the battle.
        result["vehicle_rows_error"] = type(error).__name__
    return result
