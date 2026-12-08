# -*- coding: utf-8 -*-
"""Native bonus111 is Black Signal; GUI103 is not the bonus103 Halloween mode."""
import copy
import unittest
from capture.battle_modes import battle_mode_from_common, battle_mode_payload, battle_mode_icon
from capture.presentation import build_payload
from core import EconomyLedger
from test_frontline_presentation import frontline, CLOCK, NOW
from timezone_fixtures import mock_local_timezone

ICON = "coui://fort_rush/gui/maps/icons/battleTypes/64x64/fort_rush_battle.extend.png"


class BlackSignalTests(unittest.TestCase):
    def setUp(self):
        clock=mock_local_timezone("America/Bogota")
        clock.__enter__();self.addCleanup(clock.__exit__,None,None,None)

    def test_native_bonus_and_gui_enums_are_separate(self):
        mode=battle_mode_from_common({"bonusType":111,"guiType":103})
        self.assertEqual(battle_mode_payload(mode)["label"],u"Señal negra")
        self.assertEqual(battle_mode_payload(mode)["icon"],ICON)
        self.assertEqual(battle_mode_payload({"bonus_type":103})["label"],u"Torre oscura · Pesadilla")
        self.assertIsNone(battle_mode_from_common({"guiType":103}))
        self.assertIsNone(battle_mode_icon(112))

    def test_solo_and_platoon_steel_hunter_stay_separate(self):
        self.assertEqual(battle_mode_payload({"bonus_type":30})["label"],u"Cazador de acero · Pelotón")
        self.assertEqual(battle_mode_icon(30),battle_mode_icon(29))
        self.assertNotEqual(battle_mode_payload({"bonus_type":29})["label"],
                            battle_mode_payload({"bonus_type":30})["label"])

    def test_new_event_filter_and_per_vehicle_share_preserve_money(self):
        ledger=EconomyLedger()
        row=frontline(mode=111);row["battle_mode"]["gui_type"]=103
        # Free ammo comes from the native result, never a flat per-shot formula.
        for part in row["vehicle_credits"]:
            part["credits"]["expenses"]["ammo"]=0
        row["credits"]["expenses"]["ammo"]=0
        ledger.upsert_result(row)
        before=copy.deepcopy(ledger.to_dict())
        for language,label in (("es",u"Señal negra"),("en",u"Black Signal")):
            payload=build_payload(ledger,"NA","101",{"ui_language":language},25000000,
                                  now_utc=NOW,server_clock=CLOCK)
            group=next(g for g in payload["mode_groups"] if g["key"]=="mode:111")
            self.assertEqual(group["label"],label)
            self.assertEqual(group["icon"],ICON)
            self.assertEqual(group["summary"]["battle_count"],1)
            self.assertEqual(group["summary"]["net_credits"],590651)
            self.assertEqual(group["summary"]["expenses"]["ammo"],0)
            self.assertEqual(group["history"][0]["battle_mode"]["label"],label)
            selected=build_payload(ledger,"NA","101",{"ui_language":language},25000000,
                now_utc=NOW,server_clock=CLOCK,vehicle_filter={"vehicle_key":"vehicle:321","mode_key":"mode:111","request_id":1})
            self.assertEqual(selected["vehicle_selection"]["summary"]["net_credits"],203000)
            archive=build_payload(ledger,"NA","101",{"ui_language":language},25000000,
                now_utc=NOW,server_clock=CLOCK,archive_filter={"day_key":"2026-10-19T10:00:00Z",
                    "mode_key":"mode:111","vehicle_key":"vehicle:321","request_id":2})["history_archive"]["selection"]
            self.assertTrue(archive["available"])
            self.assertEqual(archive["summary"]["net_credits"],203000)
            self.assertEqual(archive["history"][0]["battle_mode"]["label"],label)
        self.assertEqual(ledger.to_dict(),before)

    def test_stored_native_cost_is_never_rewritten_by_a_mode_label(self):
        ledger=EconomyLedger();row=frontline(mode=111)
        ledger.upsert_result(row)
        payload=build_payload(ledger,"NA","101",{},25000000,now_utc=NOW,server_clock=CLOCK)
        self.assertEqual(payload["summary"]["expenses"]["ammo"],135500)
        self.assertEqual(payload["summary"]["net_credits"],455151)
