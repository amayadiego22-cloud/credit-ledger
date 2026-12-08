"""Identify native results and reward presentations that can cover the widget."""
import sys


_RESULT_AND_REWARD_ALIASES = frozenset((
    "battleResults", "postBattleResults", "mapsTrainingBattleResults",
    "awardWindow", "awardWindowModal", "missionAwardWindow",
))
_REWARD_WINDOW_BASES = frozenset((
    ("gui.impl.lobby.reward_window", "RewardWindowBase"),
    ("gui.impl.pub.lobby_window", "LobbyNotificationWindow"),
))
_NOTIFICATION_CONTROLLER = "gui.impl.pub.notification_window_controller"


def _is_results_route(machine):
    try:
        from gui.lobby_state_machine.states import LobbyStateFlags
        state = machine.visibleState
        return state is not None and bool(state.getFlags() & LobbyStateFlags.POST_BATTLE_RESULTS)
    except (AttributeError, ImportError, TypeError):
        return False


def _is_reward_window(window):
    # Match the client classes already loaded by the GUI. Importing a rewards
    # feature here could initialize lobby UI unrelated to the current mode.
    for cls in type(window).__mro__:
        module_name, class_name = cls.__module__, cls.__name__
        if ((module_name, class_name) in _REWARD_WINDOW_BASES and
                getattr(sys.modules.get(module_name), class_name, None) is cls):
            return True
    return False


def _has_covering_window(windows, own_window):
    from frameworks.wulf.gui_constants import ShowingStatus, WindowFlags, WindowLayer, WindowStatus

    def covers(window):
        if window is own_window:
            return False
        try:
            status = window.windowStatus
            if status not in (WindowStatus.LOADING, WindowStatus.LOADED):
                return False
            if status == WindowStatus.LOADED and window.showingStatus == ShowingStatus.HIDDEN:
                return False
            if (window.layer == WindowLayer.FULLSCREEN_WINDOW or
                    window.windowFlags & WindowFlags.WINDOW_FULLSCREEN or window.isModal()):
                return True
            load_params = getattr(window, "loadParams", None)
            alias = getattr(getattr(load_params, "viewKey", None), "alias", None)
            return alias in _RESULT_AND_REWARD_ALIASES or _is_reward_window(window)
        except (AttributeError, RuntimeError, TypeError):
            # Wulf can destroy a window while enumerating its Python proxies.
            return False

    return bool(windows.findWindows(covers))


def post_battle_ui_state(machine, own_window):
    """Return whether the lobby is covered and whether native results are loading."""
    covered = _is_results_route(machine)
    if not covered:
        try:
            from helpers import dependency
            from skeletons.gui.impl import IGuiLoader
            windows = dependency.instance(IGuiLoader).windowsManager
            covered = _has_covering_window(windows, own_window)
        except Exception:
            # The loader may not exist during lobby startup or shutdown.
            pass
    try:
        from helpers import dependency
        from skeletons.gui.impl import INotificationWindowController
        queue = dependency.instance(INotificationWindowController)
        results_pending = queue.hasLock(_NOTIFICATION_CONTROLLER)
        # A postponed award in the notification center is not about to cover
        # the widget. The active queue bridges successive visible reward windows.
        queued = queue.isExecuting() or (queue.isEnabled() and queue.activeQueueLength > 0 and
                                         not results_pending)
        return covered or queued, results_pending
    except Exception:
        return covered, False
