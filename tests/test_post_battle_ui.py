"""Covering WoT windows and queued reward presentations gate the credit count."""
import sys
import types
import unittest
from unittest.mock import patch

from capture.post_battle_ui import post_battle_ui_state


class PostBattleWindowsTests(unittest.TestCase):
    def setUp(self):
        self.windows = []
        self.machine = types.SimpleNamespace(visibleState=types.SimpleNamespace(getFlags=lambda: 1))
        self.gui = object()
        self.notifications = object()
        self.own_window = self.window(modal=True)
        self.windows.append(self.own_window)
        self.locked = False
        self.queue = types.SimpleNamespace(activeQueueLength=0, postponedCount=0, isEnabled=lambda: True,
                                           isExecuting=lambda: False, hasLock=self.has_lock)
        services = {
            self.gui: types.SimpleNamespace(windowsManager=types.SimpleNamespace(
                findWindows=lambda predicate: [window for window in self.windows if predicate(window)])),
            self.notifications: self.queue,
        }
        modules = {
            "helpers": types.SimpleNamespace(dependency=types.SimpleNamespace(instance=services.__getitem__)),
            "skeletons.gui.impl": types.SimpleNamespace(IGuiLoader=self.gui,
                                                        INotificationWindowController=self.notifications),
            "gui.lobby_state_machine.states": types.SimpleNamespace(
                LobbyStateFlags=types.SimpleNamespace(POST_BATTLE_RESULTS=2)),
            "frameworks.wulf.gui_constants": types.SimpleNamespace(
                ShowingStatus=types.SimpleNamespace(HIDDEN=0),
                WindowStatus=types.SimpleNamespace(LOADING=2, LOADED=3),
                WindowLayer=types.SimpleNamespace(FULLSCREEN_WINDOW=8),
                WindowFlags=types.SimpleNamespace(WINDOW_FULLSCREEN=64)),
        }
        native_modules = patch.dict(sys.modules, modules)
        native_modules.start()
        self.addCleanup(native_modules.stop)

    def has_lock(self, name):
        self.assertEqual(name, "gui.impl.pub.notification_window_controller")
        return self.locked

    def window(self, alias=None, layer=7, status=3, showing=1, modal=False):
        return types.SimpleNamespace(windowStatus=status, showingStatus=showing, layer=layer,
                                     windowFlags=0, isModal=lambda: modal, loadParams=types.SimpleNamespace(
                                         viewKey=types.SimpleNamespace(alias=alias)))

    def check_state(self):
        return post_battle_ui_state(self.machine, self.own_window)

    def test_results_reward_transition_and_final_uncover(self):
        self.assertEqual(self.check_state(), (False, False))
        self.windows.append(self.window("postBattleResults", status=2))
        self.assertEqual(self.check_state(), (True, False))
        self.windows.pop()
        self.queue.activeQueueLength = 1
        self.assertEqual(self.check_state(), (True, False))
        self.queue.activeQueueLength = 0
        self.windows.append(self.window(layer=8))
        self.assertEqual(self.check_state(), (True, False))
        self.windows[-1].showingStatus = 0
        self.assertEqual(self.check_state(), (False, False))

    def test_results_route_and_loading_lock(self):
        self.machine.visibleState.getFlags = lambda: 2
        self.assertEqual(self.check_state(), (True, False))
        self.machine.visibleState.getFlags = lambda: 1
        self.locked = True
        self.assertEqual(self.check_state(), (False, True))

    def test_native_rewards_block_without_treating_tooltips_or_postponed_awards_as_dialogs(self):
        module = "gui.impl.lobby.reward_window"
        base = type("RewardWindowBase", (), {"__module__": module})
        reward = type("EventReward", (base,), {})()
        reward.__dict__.update(self.window().__dict__)
        self.windows.append(self.window("vehicleTooltip", layer=14))
        self.queue.postponedCount = 4
        self.assertEqual(self.check_state(), (False, False))
        with patch.dict(sys.modules, {module: types.SimpleNamespace(RewardWindowBase=base)}):
            self.windows.append(reward)
            self.assertEqual(self.check_state(), (True, False))
