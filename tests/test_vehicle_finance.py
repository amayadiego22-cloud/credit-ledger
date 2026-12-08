"""Native per-tank finance is optional attribution, never extra battle income."""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from capture.native import derive_credits
from capture.normalizer import normalize_snapshot
from capture.snapshot import make_snapshot
from core import EconomyLedger, LedgerValidationError
from test_native_finance import Records, Reusable
from test_snapshot import fixture


def money_row(gross, premium_gross, repair, ammo, consumables,
              personal=0, clan=0):
    return (Records(credits=gross, boosterCredits=personal,
                    orderCreditsFactor100=clan),
            Records(credits=premium_gross, boosterCredits=personal * 3 // 2,
                    orderCreditsFactor100=clan * 3 // 2),
            Records(), Records(autoRepairCost=-repair, autoLoadCredits=-ammo,
                               autoEquipCredits=-consumables),
            Records(credits=99999999), Records(credits=99999999))


def result_fixture():
    raw = fixture()
    raw["personal"][654] = copy.deepcopy(raw["personal"][321])
    return raw


class VehiclePersonal(object):
    hasAnyPremium = False
    isWotPlus = False

    def __init__(self):
        # Native order differs from both snapshot order and raw insertion order.
        self.identities = [654, 321]
        self.money = [money_row(70000, 105000, 7000, 21000, 5000, 10000, 3000),
                      money_row(55000, 82500, 4500, 9000, 1000, 7000, 2000),
                      money_row(15000, 22500, 2500, 12000, 4000, 3000, 1000)]

    def getMoneyRecords(self):
        return iter(self.money)

    def getVehicleItemsIterator(self):
        return iter((identity, object()) for identity in self.identities)


def native(personal=None):
    return derive_credits(result_fixture(), lambda _: Reusable(personal or VehiclePersonal()))


def snapshot(personal=None):
    raw = result_fixture()
    value = make_snapshot(raw, "NA")
    value["native_credits"] = derive_credits(raw, lambda _: Reusable(personal or VehiclePersonal()))
    return value


def record():
    return normalize_snapshot(snapshot())


class NativeVehicleFinanceTests(unittest.TestCase):
    def test_native_vehicle_order_is_used_instead_of_raw_or_sorted_snapshot_order(self):
        value = native()
        self.assertEqual([row["vehicle_type_id"] for row in value["vehicle_rows"]], ["654", "321"])
        by_id = dict((row["vehicle_type_id"], row) for row in value["vehicle_rows"])
        self.assertEqual((by_id["654"]["gross"], by_id["321"]["gross"]), (55000, 15000))
        self.assertEqual((by_id["654"]["net"], by_id["321"]["net"]), (40500, -3500))
        self.assertEqual(value["totals"]["net"], 37000)
        self.assertEqual(len(value["rows"]), 1)

    def test_actual_premium_column_is_applied_to_every_vehicle_without_preview_income(self):
        personal = VehiclePersonal()
        personal.hasAnyPremium = True
        personal.isWotPlus = True
        value = native(personal)
        self.assertEqual(value["totals"]["gross"], 105000)
        self.assertEqual([row["gross"] for row in value["vehicle_rows"]], [82500, 22500])
        self.assertEqual(sum(row["net"] for row in value["vehicle_rows"]), 72000)
        self.assertEqual(value["vehicle_rows"][0]["reserves"], {"personal": 10500, "clan": 3000})

    def test_missing_invalid_or_duplicate_identity_omits_detail_but_keeps_aggregate(self):
        for identities in ([], [654], [654, 654], [654, 999], [True, 321], [654, "bad"]):
            personal = VehiclePersonal()
            personal.identities = identities
            value = native(personal)
            self.assertNotIn("vehicle_rows", value)
            self.assertEqual(value["totals"]["net"], 37000)

    def test_missing_or_extra_financial_rows_are_not_partially_attributed(self):
        for change in (lambda rows: rows[:-1], lambda rows: rows + [rows[-1]], lambda rows: [rows[0], rows[1], (Records(),)]):
            personal = VehiclePersonal()
            personal.money = change(personal.money)
            value = native(personal)
            self.assertNotIn("vehicle_rows", value)
            self.assertEqual(value["totals"]["gross"], 70000)

    def test_component_mismatch_is_rejected_even_when_net_still_matches(self):
        personal = VehiclePersonal()
        # Add equal gross and ammo to a component, preserving its net only.
        personal.money[1][0].values["credits"] += 1000
        personal.money[1][3].values["autoLoadCredits"] -= 1000
        value = native(personal)
        self.assertNotIn("vehicle_rows", value)
        self.assertEqual(value["totals"]["net"], 37000)

    def test_optional_missing_reserve_breakdown_does_not_hide_vehicle_money(self):
        class Unavailable(Records):
            def getRecord(self, *names):
                if "boosterCredits" in names:
                    return None
                return Records.getRecord(self, *names)
        personal = VehiclePersonal()
        row = list(personal.money[1])
        row[0] = Unavailable(**row[0].values)
        personal.money[1] = tuple(row)
        value = native(personal)
        self.assertEqual(value["vehicle_rows"][0]["net"], 40500)
        self.assertNotIn("reserves", value["vehicle_rows"][0])
        self.assertIn("reserves", value["vehicle_rows"][1])

    def test_unreconciled_individual_reserves_are_omitted_without_losing_money(self):
        personal = VehiclePersonal()
        personal.money[1][0].values["boosterCredits"] += 1
        value = native(personal)
        self.assertEqual(len(value["vehicle_rows"]), 2)
        self.assertTrue(all("reserves" not in row for row in value["vehicle_rows"]))
        self.assertEqual(value["reserves"], {"personal": 10000, "clan": 3000})

    def test_ammo_already_deducted_in_report_is_not_subtracted_again(self):
        personal = VehiclePersonal()
        personal.money = [money_row(68000, 102000, 7000, 21000, 5000),
                          money_row(53000, 79500, 4500, 9000, 1000),
                          money_row(15000, 22500, 2500, 12000, 4000)]
        # A raw Frontline spent-ammo field must not be added onto report costs.
        raw = result_fixture()
        raw["personal"][654]["shots"] = 70
        raw["personal"][654]["autoLoadCost"] = (999999, 0)
        value = derive_credits(raw, lambda _: Reusable(personal))
        self.assertEqual(value["totals"]["net"], 35000)
        self.assertEqual(value["vehicle_rows"][0]["net"], 38500)


class VehicleFinanceNormalizerTests(unittest.TestCase):
    def test_packaged_namespace_imports_and_normalizes_without_source_core(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with tempfile.TemporaryDirectory() as directory:
            mods = os.path.join(directory, "gui", "mods")
            os.makedirs(mods)
            for package in (os.path.join(directory, "gui"), mods):
                with open(os.path.join(package, "__init__.py"), "w") as handle:
                    handle.write("")
            native_package = os.path.join(mods, "credit_ledger_capture")
            shutil.copytree(os.path.join(root, "capture"), native_package,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"))
            shutil.copyfile(os.path.join(root, "core", "ledger.py"),
                            os.path.join(native_package, "ledger.py"))
            program = """
import json, sys
sys.path.insert(0, sys.argv[1])
from gui.mods.credit_ledger_capture import native, normalizer, ledger
assert 'core' not in sys.modules and 'core.ledger' not in sys.modules
assert normalizer.LedgerValidationError is ledger.LedgerValidationError
assert normalizer._normalize_vehicle_credits is ledger._normalize_vehicle_credits
assert native.POLICY == normalizer.POLICY
record = normalizer.normalize_snapshot(json.load(sys.stdin))
book = ledger.EconomyLedger()
book.upsert_result(record)
summary = book.summary('NA', '101')
assert summary['battle_count'] == 1 and summary['net_credits'] == 37000
assert len(book.list_results()[0]['vehicle_credits']) == 2
assert 'core' not in sys.modules and 'core.ledger' not in sys.modules
print('packaged native finance imports and normalizes without core')
"""
            # Isolated mode excludes both this checkout and PYTHONPATH. The
            # temporary tree exactly mirrors the game's package-only namespace.
            completed = subprocess.run([sys.executable, "-I", "-S", "-c", program, directory],
                                       cwd=directory, input=json.dumps(snapshot()), text=True,
                                       capture_output=True, timeout=20)
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
            self.assertIn("without core", completed.stdout)

    def test_attribution_uses_ids_and_leaves_one_battle_total(self):
        value = snapshot()
        before = copy.deepcopy(value)
        result = normalize_snapshot(value)
        self.assertEqual(value, before)
        by_id = dict((row["vehicle_type_id"], row["credits"]) for row in result["vehicle_credits"])
        self.assertEqual(by_id["654"]["gross"], 55000)
        self.assertEqual(by_id["321"]["expenses"]["ammo"], 12000)
        self.assertEqual(result["credits"]["gross"], 70000)
        result["vehicle_credits"][0]["credits"]["reserves"]["personal"] = 1
        self.assertEqual(value["native_credits"]["vehicle_rows"][0]["reserves"]["personal"], 7000)

    def test_malformed_optional_detail_does_not_drop_the_exact_aggregate(self):
        for mutate in (lambda rows: rows.pop(),
                       lambda rows: rows[0].update(vehicle_type_id="999"),
                       lambda rows: rows[0].update(net=123),
                       lambda rows: rows[0].update(gross=True),
                       lambda rows: rows[0].update(ammo=1.5),
                       lambda rows: rows[0].update(reserves={"personal": 1, "clan": -1})):
            value = snapshot()
            mutate(value["native_credits"]["vehicle_rows"])
            result = normalize_snapshot(value)
            self.assertNotIn("vehicle_credits", result)
            self.assertEqual(result["credits"]["gross"], 70000)

    def test_legacy_snapshot_still_normalizes_without_attribution(self):
        value = snapshot()
        del value["native_credits"]["vehicle_rows"]
        self.assertNotIn("vehicle_credits", normalize_snapshot(value))


class VehicleFinanceLedgerTests(unittest.TestCase):
    def test_round_trip_preserves_exact_components_without_double_income(self):
        ledger = EconomyLedger()
        incoming = record()
        self.assertEqual(ledger.upsert_result(incoming), "inserted")
        self.assertEqual(ledger.upsert_result(incoming), "unchanged")
        restored = EconomyLedger.from_dict(ledger.to_dict())
        self.assertEqual(restored.list_results()[0]["vehicle_credits"], incoming["vehicle_credits"])
        summary = restored.summary("NA", "101")
        self.assertEqual((summary["battle_count"], summary["gross_credits"], summary["net_credits"]), (1, 70000, 37000))
        self.assertEqual(summary["reserves"]["personal"], 10000)

    def test_wrong_ids_duplicate_missing_or_invalid_amounts_are_rejected(self):
        mutators = [lambda rows: rows.pop(),
                    lambda rows: rows.append(copy.deepcopy(rows[0])),
                    lambda rows: rows[0].update(vehicle_type_id="999"),
                    lambda rows: rows[0].update(vehicle_type_id=True),
                    lambda rows: rows[0]["credits"].update(gross=0),
                    lambda rows: rows[0]["credits"]["expenses"].update(ammo=-1),
                    lambda rows: rows[0]["credits"]["expenses"].update(repair=True),
                    lambda rows: rows[0]["credits"].update(resources={}),
                    lambda rows: rows[0].update(extra=1)]
        for mutate in mutators:
            value = record()
            mutate(value["vehicle_credits"])
            with self.assertRaises(LedgerValidationError):
                EconomyLedger().upsert_result(value)

    def test_category_mismatch_cannot_be_hidden_by_equal_net(self):
        value = record()
        value["vehicle_credits"][0]["credits"]["expenses"]["ammo"] += 1
        value["vehicle_credits"][0]["credits"]["expenses"]["repair"] -= 1
        with self.assertRaises(LedgerValidationError):
            EconomyLedger().upsert_result(value)

    def test_aggregate_reserves_are_not_repeated_or_overattributed(self):
        for amount in (7001, 10001):
            value = record()
            value["vehicle_credits"][0]["credits"]["reserves"]["personal"] = amount
            with self.assertRaises(LedgerValidationError):
                EconomyLedger().upsert_result(value)

    def test_late_legacy_callback_with_identical_finance_preserves_verified_detail(self):
        ledger = EconomyLedger()
        incoming = record()
        ledger.upsert_result(incoming)
        original = copy.deepcopy(incoming["vehicle_credits"])
        del incoming["vehicle_credits"]
        self.assertEqual(ledger.upsert_result(incoming), "unchanged")
        self.assertEqual(ledger.list_results()[0]["vehicle_credits"], original)
        self.assertEqual(ledger.summary("NA", "101")["battle_count"], 1)

    def test_corrected_final_gross_without_detail_clears_stale_attribution(self):
        ledger = EconomyLedger()
        incoming = record()
        ledger.upsert_result(incoming)
        del incoming["vehicle_credits"]
        incoming["credits"]["gross"] += 100
        self.assertEqual(ledger.upsert_result(incoming), "updated")
        self.assertNotIn("vehicle_credits", ledger.list_results()[0])
        self.assertEqual(ledger.summary("NA", "101")["net_credits"], 37100)

    def test_changed_vehicle_or_expense_category_invalidates_detail_even_with_same_net(self):
        for mutate in (lambda row: row["vehicles"][0].update(vehicle_type_id="999"),
                       lambda row: row["credits"]["expenses"].update(repair=7001, ammo=20999)):
            ledger = EconomyLedger()
            incoming = record()
            ledger.upsert_result(incoming)
            del incoming["vehicle_credits"]
            mutate(incoming)
            self.assertEqual(ledger.upsert_result(incoming), "updated")
            self.assertNotIn("vehicle_credits", ledger.list_results()[0])
            self.assertEqual(ledger.summary("NA", "101")["net_credits"], 37000)

    def test_pending_notification_keeps_complete_final_attribution(self):
        ledger = EconomyLedger()
        incoming = record()
        ledger.upsert_result(incoming)
        pending = copy.deepcopy(incoming)
        pending["status"] = "pending"
        pending["credits"] = None
        del pending["vehicle_credits"]
        self.assertEqual(ledger.upsert_result(pending), "ignored_pending")
        self.assertEqual(ledger.list_results()[0]["vehicle_credits"], incoming["vehicle_credits"])

    def test_legacy_records_and_schema_one_remain_compatible(self):
        value = record()
        del value["vehicle_credits"]
        ledger = EconomyLedger()
        ledger.upsert_result(value)
        stored = ledger.to_dict()
        self.assertEqual(stored["schema_version"], 1)
        self.assertNotIn("vehicle_credits", EconomyLedger.from_dict(stored).list_results()[0])


if __name__ == "__main__":
    unittest.main()
