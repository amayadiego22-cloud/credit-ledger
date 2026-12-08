# -*- coding: utf-8 -*-
"""Native multi-vehicle splits remain one battle with exact independent filters."""
import copy
import unittest

from capture.presentation import build_payload, _history_row
from capture.wallet import WalletBook
from core import EconomyLedger
from timezone_fixtures import mock_local_timezone


WHEN = "2026-10-19T14:00:00Z"
NOW = "2026-10-20T15:00:00Z"
CLOCK = {"cycle_start_utc": "2026-10-20T10:00:00Z",
         "next_reset_utc": "2026-10-21T10:00:00Z", "server_now_utc": NOW}


def frontline(identity="1", mode=27, when=WHEN, detail=True):
    vehicles, split = [], []
    data = (("321", "XM57", 245000, 22000, 30000, 20000, 60000, 40000),
            ("654", "Type 5 Ka-Ri", 230000, 18500, 18000, 10000, 55000, 30000),
            ("987", "BZ-176", 90000, 22500, 64500, 20000, 20000, 15900),
            ("123", "Rheinmetall Skorpion", 158651, 10000, 23000, 10000, 41501, 20000))
    aggregate = {"gross": 0, "expenses": {"repair": 0, "ammo": 0, "consumables": 0, "other": 0},
                 "reserves": {"personal": 0, "clan": 0}}
    for key, name, gross, repair, ammo, consumables, personal, clan in data:
        vehicles.append({"vehicle_type_id": key, "name": name, "tier": 8,
            "icon": "coui://gui/maps/icons/vehicle/usa-A01_T1_Cunningham.png"})
        credits = {"gross": gross, "expenses": {"repair": repair, "ammo": ammo,
                   "consumables": consumables, "other": 0}, "reserves": {"personal": personal, "clan": clan}}
        split.append({"vehicle_type_id": key, "credits": credits})
        aggregate["gross"] += gross
        for category, amount in credits["expenses"].items():
            aggregate["expenses"][category] += amount
        for kind, amount in credits["reserves"].items():
            aggregate["reserves"][kind] += amount
    row = {"region": "NA", "account_id": "101", "battle_id": identity,
           "occurred_at": when, "status": "final", "vehicles": vehicles,
           "battle_mode": {"bonus_type": mode}, "credits": aggregate,
           "resources": {"bonds": {"earned": 10, "spent": 0}}}
    if detail:
        # The financial rows need not have the metadata/snapshot order.
        row["vehicle_credits"] = list(reversed(split))
    return row


class FrontlinePresentationTests(unittest.TestCase):
    def setUp(self):
        zone = mock_local_timezone("America/Bogota")
        zone.__enter__()
        self.addCleanup(zone.__exit__, None, None, None)
        self.ledger = EconomyLedger()
        self.ledger.upsert_result(frontline())

    def payload(self, **kwargs):
        return build_payload(self.ledger, "NA", "101", {}, 25000000,
                             now_utc=NOW, server_clock=CLOCK, **kwargs)

    def selected(self, identity="321", mode="all", **kwargs):
        return self.payload(vehicle_filter={"vehicle_key": "vehicle:" + identity,
            "mode_key": mode, "request_id": 7}, **kwargs)["vehicle_selection"]

    def test_global_history_has_one_battle_and_complete_per_tank_breakdown(self):
        before = self.ledger.to_dict()
        payload = self.payload()
        self.assertEqual(payload["summary"]["battle_count"], 1)
        self.assertEqual(payload["summary"]["net_credits"], 455151)
        self.assertEqual(len(payload["history"]), 1)
        row = payload["history"][0]
        self.assertTrue(row["vehicle_breakdown_available"])
        self.assertEqual([part["vehicle_type_id"] for part in row["vehicle_breakdown"]], ["321", "654", "987", "123"])
        self.assertEqual([part["net_credits"] for part in row["vehicle_breakdown"]], [173000, 183500, -17000, 115651])
        self.assertEqual(sum(part["gross_credits"] for part in row["vehicle_breakdown"]), row["gross_credits"])
        self.assertEqual(sum(part["net_credits"] for part in row["vehicle_breakdown"]), row["net_credits"])
        self.assertEqual(row["vehicle_breakdown"][1]["vehicle"]["name"], "Type 5 Ka-Ri")
        self.assertEqual(self.ledger.to_dict(), before)

    def test_vehicle_groups_use_each_native_share_without_multi_bucket_or_duplicate_money(self):
        payload = self.payload()
        groups = dict((group["key"], group) for group in payload["vehicle_groups"])
        self.assertEqual(set(groups), {"vehicle:321", "vehicle:654", "vehicle:987", "vehicle:123"})
        for field in ("gross_credits", "total_expenses", "net_credits"):
            self.assertEqual(sum(group["summary"][field] for group in groups.values()), payload["summary"][field])
        self.assertTrue(all(group["history_total"] == 1 for group in groups.values()))
        self.assertEqual(groups["vehicle:987"]["summary"]["net_credits"], -17000)
        # A battle involved four tanks, but is still one battle globally.
        self.assertEqual(payload["summary"]["battle_count"], 1)

    def test_mode_and_vehicle_filter_return_own_credits_and_preserve_native_identity(self):
        self.ledger.upsert_result(frontline("2", mode=20))
        selected = self.selected("987", "mode:27")
        self.assertEqual(selected["summary"]["battle_count"], 1)
        self.assertEqual(selected["summary"]["gross_credits"], 90000)
        self.assertEqual(selected["summary"]["net_credits"], -17000)
        row = selected["history"][0]
        self.assertEqual(row["battle_id"], "1")
        self.assertEqual(row["vehicles"][0]["vehicle_type_id"], "987")
        self.assertEqual(row["projection_context"], "vehicle")
        self.assertEqual(row["reserves"], {"personal": 20000, "clan": 15900})
        self.assertEqual(row["expenses"]["ammo"], 64500)
        self.assertEqual(selected["summary"]["resources"], {})
        self.assertEqual(self.selected("987")["history_total"], 2)

    def test_legacy_multi_vehicle_record_stays_unattributed_and_never_uses_equal_shares(self):
        self.ledger.upsert_result(frontline("2", detail=False))
        payload = self.payload()
        legacy = next(row for row in payload["history"] if row["battle_id"] == "2")
        self.assertFalse(legacy["vehicle_breakdown_available"])
        self.assertEqual(legacy["vehicle_breakdown"], [])
        groups = dict((group["key"], group) for group in payload["vehicle_groups"])
        self.assertEqual(groups["multiple"]["summary"]["net_credits"], 455151)
        self.assertEqual(groups["vehicle:321"]["summary"]["net_credits"], 173000)
        self.assertEqual(self.selected()["history_total"], 1)
        self.assertEqual(payload["summary"]["net_credits"], 910302)

    def test_included_battle_receipts_not_attributed_to_each_tank(self):
        wallet = WalletBook()
        wallet.upsert_receipt("NA", "101", {"id": "battle:1", "kind": "battleResults",
            "occurred_at": WHEN, "battle_id": "1", "credits": 1000,
            "included_in_battle": True, "title": "Battle missions",
            "parts": [{"quest_id": "quest", "title": "Crisol", "credits": 1000, "name_resolved": True}]})
        payload = self.payload(wallet=wallet, vehicle_filter={"vehicle_key": "vehicle:321", "request_id": 1})
        self.assertEqual(payload["history"][0]["rewards"][0]["credits"], 1000)
        self.assertEqual(payload["vehicle_selection"]["history"][0]["rewards"], [])
        self.assertEqual(payload["vehicle_selection"]["summary"]["net_credits"], 173000)

    def test_archive_tank_selection_uses_native_share_without_changing_day_total(self):
        selection = self.payload(archive_filter={"day_key": "2026-10-19T10:00:00Z",
            "mode_key": "mode:27", "vehicle_key": "vehicle:654", "request_id": 9})["history_archive"]["selection"]
        self.assertTrue(selection["available"])
        self.assertEqual(selection["summary"]["net_credits"], 183500)
        self.assertEqual(selection["history_total"], 1)
        self.assertEqual(selection["history"][0]["projection_context"], "vehicle")
        self.assertEqual(selection["history"][0]["vehicles"][0]["name"], "Type 5 Ka-Ri")
        archive = self.payload()["history_archive"]
        self.assertEqual(archive["days"][0]["net_credits"], 455151)
        self.assertEqual(archive["days"][0]["battle_count"], 1)

    def test_projection_and_breakdown_are_defensive_copies(self):
        before = copy.deepcopy(self.ledger.to_dict())
        payload = self.payload(vehicle_filter={"vehicle_key": "vehicle:321", "request_id": 1})
        payload["history"][0]["vehicle_breakdown"][0]["vehicle"]["name"] = "changed"
        payload["history"][0]["vehicle_breakdown"][0]["expenses"]["ammo"] = 0
        payload["vehicle_selection"]["history"][0]["reserves"]["clan"] = 0
        self.assertEqual(self.ledger.to_dict(), before)
        self.assertEqual(self.selected()["history"][0]["reserves"]["clan"], 40000)

    def test_duplicate_callbacks_and_corrected_share_keep_one_battle(self):
        self.assertEqual(self.ledger.upsert_result(frontline()), "unchanged")
        corrected = frontline()
        for part in corrected["vehicle_credits"]:
            if part["vehicle_type_id"] == "321":
                part["credits"]["gross"] += 1000
        corrected["credits"]["gross"] += 1000
        self.assertEqual(self.ledger.upsert_result(corrected), "updated")
        self.assertEqual(self.ledger.upsert_result(corrected), "unchanged")
        payload = self.payload()
        self.assertEqual(payload["summary"]["battle_count"], 1)
        self.assertEqual(payload["summary"]["net_credits"], 456151)
        self.assertEqual(self.selected()["summary"]["net_credits"], 174000)
        self.assertEqual(self.selected()["history_total"], 1)
        self.assertEqual(sum(group["summary"]["net_credits"]
                             for group in payload["vehicle_groups"]), 456151)

    def test_unknown_per_tank_reserves_stay_unknown_while_net_is_exact(self):
        row = frontline()
        for part in row["vehicle_credits"]:
            if part["vehicle_type_id"] == "654":
                del part["credits"]["reserves"]
        self.ledger.upsert_result(row)
        selected = self.selected("654")
        self.assertEqual(selected["summary"]["net_credits"], 183500)
        self.assertEqual(selected["summary"]["reserves"]["known_battles"], 0)
        self.assertEqual(selected["summary"]["reserves"]["total_battles"], 1)
        self.assertIsNone(selected["history"][0]["reserves"])
        self.assertIsNone(selected["history"][0]["vehicle_breakdown"][0]["reserves"])
        self.assertEqual(self.payload()["summary"]["reserves"]["personal"], 176501)

    def test_presentation_defensively_omits_incomplete_or_unreconciled_external_detail(self):
        for mutate in (lambda row: row["vehicle_credits"].pop(),
                       lambda row: row["vehicle_credits"][0]["credits"].update(gross=1),
                       lambda row: row["vehicle_credits"][0].update(vehicle_type_id="999")):
            row = frontline()
            mutate(row)
            shown = _history_row(row, {})
            self.assertFalse(shown["vehicle_breakdown_available"])
            self.assertEqual(shown["vehicle_breakdown"], [])
            self.assertEqual(shown["net_credits"], 455151)


if __name__ == "__main__":
    unittest.main()
