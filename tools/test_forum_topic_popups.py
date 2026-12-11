from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest
from functools import cache
from unittest.mock import patch


class Preferences(dict):
    getBoolean = dict.get
    getInt = dict.get


@cache
def load_plugin():
    loader = SourceFileLoader("forum_topic_popups", str(
        Path(__file__).resolve().parents[1] / "plugins" / "nagramxf_media_suite.plugin"
    ))
    module = module_from_spec(spec_from_loader(loader.name, loader))
    with patch.dict(sys.modules, {
        "android_utils": SimpleNamespace(OnClickListener=lambda callback: callback, OnLongClickListener=None,
                                          R=lambda runnable: runnable, run_on_ui_thread=None),
        "base_plugin": SimpleNamespace(BasePlugin=object, HookFilter=None),
        "client_utils": SimpleNamespace(RequestCallback=None),
        "java": SimpleNamespace(jclass=lambda _: object, dynamic_proxy=lambda _: object,
                                cast=lambda _, obj: obj, jint=int, jlong=int,
                                jarray=lambda _: list, jbyte=int, jfloat=float),
    }):
        loader.exec_module(module)
    return module


def topic_popups():
    return load_plugin().ForumTopicPopups(SimpleNamespace(
        log=lambda value: None, hook_method=lambda *args, **kwargs: None,
        hook_all_constructors=lambda *args, **kwargs: [], unhook_method=lambda hook: None,
        get_setting=lambda *args: None, set_setting=lambda *args: None,
    ), {})


def bind_native_topic_resolver(plugin):
    controller = object()
    plugin.object_args = list
    plugin.messages = SimpleNamespace(getInstance=lambda account: SimpleNamespace(
        isForum=lambda message: message.is_forum,
    ))
    plugin.push_topic = SimpleNamespace(invoke=lambda owner, args:
        args[0].messageOwner.topic if owner is controller else 0)
    return controller


def shared_key(dialog, topic, background):
    assert background
    return f"{dialog}_{topic}" if topic else str(dialog)


def native_popup_mode(dialog, preferences, is_channel=False):
    custom = preferences.getBoolean(f"custom_{dialog}", False)
    mode = preferences.getInt(f"popup_{dialog}", 0) if custom else 0
    if mode:
        return 3 if mode == 1 else 0
    defaults = "popupChannel" if is_channel else ("popupGroup" if dialog < 0 else "popupAll")
    return preferences.getInt(defaults, 0)


class ForumTopicPopupsTest(unittest.TestCase):
    def setUp(self):
        sdk = load_plugin()
        self.plugin = topic_popups()
        self.plugin.preferences_type = sdk.topic_popup_preferences_type()
        self.plugin.notifications = SimpleNamespace(getSharedPrefKey=shared_key)
        self.controller = bind_native_topic_resolver(self.plugin)

    def check(self, prefs, expected, *, topic=42, parent=-10, route=None, is_forum=True, is_channel=False):
        original = Preferences(prefs)
        message = SimpleNamespace(
            getDialogId=lambda: parent, currentAccount=0, is_forum=is_forum,
            messageOwner=SimpleNamespace(topic=topic), isStoryReactionPush=False,
        )
        param = SimpleNamespace(thisObject=self.controller, args=[[], message, parent if route is None else route,
                                      is_channel, original])
        self.plugin.apply_topic_preference(param)
        self.assertEqual(native_popup_mode(param.args[2], param.args[4], is_channel), expected)
        self.assertEqual(original, prefs)
        return param.args[4] is not original

    def test_explicit_topic_on_even_if_group_disabled(self):
        self.assertTrue(self.check({"custom_-10": True, "popup_-10": 2, "popup_-10_42": 1}, 3))

    def test_explicit_topic_off_even_if_group_enabled(self):
        self.assertTrue(self.check({"custom_-10": True, "popup_-10": 1, "popup_-10_42": 2}, 0))

    def test_missing_topic_inherits_group_then_global(self):
        self.assertFalse(self.check({"custom_-10": True, "popup_-10": 2, "popupGroup": 3}, 0))
        self.assertFalse(self.check({"popupGroup": 2}, 2))

    def test_general_topic(self):
        self.assertTrue(self.check({"popup_-10_1": 1}, 3, topic=1))

    def test_mention_uses_the_original_forum_and_topic(self):
        self.assertTrue(self.check({"popup_-10_42": 1}, 3, route=201))
        self.assertTrue(self.check({"custom_-10": True, "popup_-10": 1}, 3, route=201))
        self.assertFalse(self.check({"popupAll": 1}, 1, route=201))

    def test_ordinary_group_and_channel_keep_native_modes(self):
        self.assertFalse(self.check({"popup_-10_42": 1, "popupGroup": 1}, 1, is_forum=False))
        self.assertFalse(self.check({"popup_-10_42": 1, "popupChannel": 2}, 2, is_channel=True))


class ForumSystemNotificationsTest(unittest.TestCase):
    def setUp(self):
        self.plugin = topic_popups()
        self.plugin.active = True
        self.controller = bind_native_topic_resolver(self.plugin)
        self.pending = []
        self.queued = []
        self.scheduled = []
        self.native_delay = object()
        self.already_scheduled = False
        self.last_online = 99
        self.plugin.notifications_queue = SimpleNamespace(
            postRunnable=self.queued.append,
            getHandlerSync=lambda: SimpleNamespace(
                hasCallbacks=lambda callback: callback is self.native_delay and self.already_scheduled),
        )
        self.plugin.delayed_pushes = SimpleNamespace(
            get=lambda owner: SimpleNamespace(
                isEmpty=lambda: not self.pending,
                contains=lambda candidate: any(candidate is message for message in self.pending)))
        self.plugin.notification_delay = SimpleNamespace(get=lambda owner: self.native_delay)
        self.plugin.has_callback_query = True
        self.plugin.boolean = bool
        self.plugin.other_device_online = SimpleNamespace(getInt=lambda owner: self.last_online)
        self.plugin.connections = SimpleNamespace(getInstance=lambda account: SimpleNamespace(getCurrentTime=lambda: 100))
        self.plugin.schedule_delay = SimpleNamespace(
            invoke=lambda owner, args: self.scheduled.append((owner, args[0])))

    def message(self, forum=True, topic=42):
        return SimpleNamespace(
            currentAccount=1, getDialogId=lambda: -10, is_forum=forum,
            messageOwner=SimpleNamespace(topic=topic))

    def batch(self, *messages, final=True):
        java_list = SimpleNamespace(isEmpty=lambda: not messages, size=lambda: len(messages), get=messages.__getitem__)
        self.plugin.after_new_messages(SimpleNamespace(thisObject=self.controller,
                                                      args=[java_list, final, False, None]))

    def drain(self):
        for work in self.queued:
            work()
        self.queued.clear()

    def test_existing_unread_forum_reuses_the_native_delay(self):
        message = self.message()
        self.batch(message)
        self.assertEqual(self.scheduled, [])
        self.pending.append(message)  # The native worker accepted the message but the badge stayed at one.
        self.drain()
        self.assertEqual(self.scheduled, [(self.controller, False)])

    def test_general_topic_preserves_other_device_delay(self):
        message = self.message(topic=1)
        self.last_online = 101
        self.batch(message)
        self.pending.append(message)
        self.drain()
        self.assertEqual(self.scheduled, [(self.controller, True)])

    def test_no_duplicate_when_native_delay_is_pending(self):
        message = self.message()
        self.already_scheduled = True
        self.batch(message)
        self.pending.append(message)
        self.drain()
        self.assertEqual(self.scheduled, [])

    def test_mute_filter_read_or_native_delivery_leave_no_new_message_pending(self):
        message = self.message()
        self.pending.append(self.message())
        self.batch(message)
        self.drain()
        self.assertEqual(self.scheduled, [])

    def test_nonforum_and_intermediate_batches_are_not_rescheduled(self):
        nonforum = self.message(forum=False)
        self.batch(nonforum)
        self.pending.append(nonforum)
        self.drain()
        self.batch(self.message(), final=False)
        self.assertEqual(self.queued, [])
        self.assertEqual(self.scheduled, [])

    def test_disabling_the_plugin_cancels_the_extra_check(self):
        message = self.message()
        self.batch(message)
        self.pending.append(message)
        self.plugin.active = False
        self.drain()
        self.assertEqual(self.scheduled, [])


class PopupMessageRoutingTest(unittest.TestCase):
    def setUp(self):
        self.plugin = topic_popups()
        self.calls = []
        self.sent = {}
        controller = bind_native_topic_resolver(self.plugin)
        self.plugin.message_type = object
        self.plugin.notifications = SimpleNamespace(getInstance=lambda account: controller if account == 1 else None)
        self.activity = SimpleNamespace(startActivity=lambda intent: self.calls.append("launch"),
                                        finish=lambda: self.calls.append("close"))
        self.plugin.popup_message = SimpleNamespace(get=lambda activity: self.message)
        self.plugin.popup_finish = SimpleNamespace(invoke=lambda activity: self.calls.append("cleanup"))
        self.plugin.launch_activity = SimpleNamespace(getClass=lambda: object)
        self.plugin.clear_task_flag = 0x8000
        self.plugin.intent_type = lambda activity, target: SimpleNamespace(
            putExtra=lambda key, val: self.sent.update({key: val}),
            setAction=lambda action: self.sent.update(action=action),
            setFlags=lambda flags: self.sent.update(flags=flags),
        )
        self.param = SimpleNamespace(thisObject=self.activity,
                                     setResult=lambda result: self.calls.append("skip-original"))

    def route(self, topic, *, is_forum=True):
        self.message = SimpleNamespace(
            getDialogId=lambda: -10, getId=lambda: 204, currentAccount=1,
            messageOwner=SimpleNamespace(topic=topic), is_forum=is_forum,
        )
        self.plugin.route_popup_message(self.param)

    def test_click_opens_topic_at_message_in_correct_account(self):
        self.route(42)
        self.assertEqual(self.sent["chatId"], 10)
        self.assertEqual(self.sent["topicId"], 42)
        self.assertEqual(self.sent["message_id"], 204)
        self.assertEqual(self.sent["currentAccount"], 1)
        self.assertTrue(self.sent["action"].startswith("com.tmessages.openchat"))
        self.assertEqual(self.calls, ["launch", "skip-original", "cleanup", "close"])

    def test_general_keeps_topic_id_one(self):
        self.route(1)
        self.assertEqual(self.sent["topicId"], 1)

    def test_ordinary_group_preserves_original_navigation(self):
        self.route(42, is_forum=False)
        self.assertEqual(self.calls, [])


class EditablePreferences(Preferences):
    def edit(self):
        staged = {}

        def put(key, value):
            staged[key] = value
            return editor

        editor = SimpleNamespace(putInt=put, putBoolean=put, apply=lambda: self.update(staged))
        return editor


class PriorityRow:
    def setChecked(self, checked, animated):
        self.checked = checked

    def setOnClickListener(self, listener):
        self.listener = listener


class ForumTopicPriorityTest(unittest.TestCase):
    def setUp(self):
        self.plugin = topic_popups()
        self.saved = EditablePreferences({"priority_-10": 0, "priority_-10_9": 4})
        self.calls = []
        self.account = 1
        self.plugin.accounts = SimpleNamespace(selectedAccount=self.account)
        self.plugin.messages = SimpleNamespace(getNotificationsSettings=lambda account: (
            self.saved if account == self.account else None
        ))
        self.plugin.notifications = SimpleNamespace(
            getSharedPrefKey=lambda dialog, topic: f"{dialog}_{topic}",
            getInstance=lambda account: SimpleNamespace(deleteNotificationChannel=lambda dialog, topic:
                self.calls.append(("delete", account, dialog, topic, self.saved["priority_-10_42"]))
            ),
        )
        self.plugin.priority_content = SimpleNamespace(get=lambda dialog: SimpleNamespace(
            getChildCount=lambda: len(self.cells), getChildAt=self.cells_at,
        ))
        self.plugin.priority_row_type = object
        self.plugin.linear_layout = object

    def cells_at(self, index):
        return self.cells[index]

    def show_priority(self, topic):
        self.cells = [PriorityRow() for _ in range(5)]
        dialog = SimpleNamespace(dismiss=lambda: self.calls.append(("dismiss",)))
        callback = SimpleNamespace(run=lambda: self.calls.append(("refresh",)))
        param = SimpleNamespace(args=[None, -10, topic, -1, callback, None], getResult=lambda: dialog)
        self.plugin.bind_topic_priority(param)

    def test_topic_priority_is_saved_and_shown_on_reopen(self):
        self.show_priority(42)
        self.assertTrue(self.cells[0].checked)
        self.cells[4].listener(None)
        self.assertEqual(self.saved["priority_-10_42"], 1)
        self.assertTrue(self.saved["custom_-10_42"])
        self.assertEqual(self.saved["priority_-10"], 0)
        self.assertEqual(self.saved["priority_-10_9"], 4)
        self.assertEqual(self.calls, [("delete", 1, -10, 42, 1), ("dismiss",), ("refresh",)])
        self.show_priority(42)
        self.assertTrue(self.cells[4].checked)
        self.cells[0].listener(None)
        self.assertEqual(self.saved["priority_-10_42"], 3)

    def test_group_priority_picker_uses_native_listeners(self):
        self.show_priority(0)
        self.assertTrue(all(not hasattr(cell, "listener") for cell in self.cells))


class PopupAppearanceTest(unittest.TestCase):
    def setUp(self):
        self.plugin = topic_popups()
        self.calls = []
        self.state = SimpleNamespace(width=360, locked=False, interactive=True)
        self.params = SimpleNamespace(topMargin=0, bottomMargin=0, setMargins=lambda *args:
                                      self.calls.append(("margins", args)))
        root = SimpleNamespace(setBackgroundColor=lambda color: self.calls.append(("scrim", color)))
        self.outer = SimpleNamespace(getParent=lambda: root, setOnClickListener=self.set_listener)
        card = SimpleNamespace(
            getParent=lambda: self.outer, getLayoutParams=lambda: self.params,
            setLayoutParams=lambda params: None,
            setBackground=lambda drawable: self.calls.append(("background", drawable)),
            setClipToOutline=lambda enabled: self.calls.append(("clip", enabled)),
            setClickable=lambda enabled: self.calls.append(("clickable", enabled)),
        )
        self.activity = SimpleNamespace(
            getResources=lambda: SimpleNamespace(getConfiguration=lambda: SimpleNamespace(screenWidthDp=self.state.width)),
            getSystemService=lambda name: {
                "keyguard": SimpleNamespace(isKeyguardLocked=lambda: self.state.locked),
                "power": SimpleNamespace(isInteractive=lambda: self.state.interactive),
            }[name],
            getWindow=lambda: SimpleNamespace(
                clearFlags=lambda flags: self.calls.append(("clear_flags", flags)),
                addFlags=lambda flags: self.calls.append(("add_flags", flags)),
                setBackgroundDrawable=lambda drawable: self.calls.append(("window", drawable)),
            ),
            onBackPressed=lambda: self.calls.append(("back",)),
        )
        self.plugin.popup_card = SimpleNamespace(get=lambda activity: card)
        self.plugin.popup_activity = object
        self.plugin.relative_layout = object
        self.plugin.relative_layout_params = object
        self.plugin.view_type = object
        self.plugin.ui = SimpleNamespace(dp=lambda value: value)
        self.plugin.theme = SimpleNamespace(
            key_windowBackgroundWhite="theme-card",
            getColor=lambda key: key,
            createRoundRectGradientDrawable=lambda radius, color, end_color: (radius, color, end_color),
        )
        self.plugin.dim_flag = 2
        self.plugin.wallpaper_flag = 0x100000
        self.plugin.keyguard_type = object
        self.plugin.power_type = object
        self.plugin.color_drawable = lambda color: color
        self.plugin.weak_reference = lambda ref: SimpleNamespace(get=lambda: ref)

    def set_listener(self, listener):
        self.listener = listener

    def test_round_theme_card_and_outside_dismiss(self):
        self.plugin.style_popup(SimpleNamespace(
            thisObject=self.activity, method=SimpleNamespace(getName=lambda: "onCreate")
        ))
        self.assertIn(("background", (22, "theme-card", "theme-card")), self.calls)
        self.assertIn(("clip", True), self.calls)
        self.assertIn(("scrim", 0x2E000000), self.calls)
        self.assertIn(("clear_flags", 0x100000), self.calls)
        self.assertIn(("window", 0), self.calls)
        self.assertIn(("margins", (16, 0, 16, 0)), self.calls)
        self.assertIn(("clickable", True), self.calls)
        self.listener(None)
        self.assertIn(("back",), self.calls)

    def test_wide_window_and_locked_backdrop(self):
        self.state.width, self.state.locked = 1000, True
        self.plugin.style_popup(SimpleNamespace(
            thisObject=self.activity, method=SimpleNamespace(getName=lambda: "onConfigurationChanged")
        ))
        self.assertIn(("margins", (280, 0, 280, 0)), self.calls)
        self.assertIn(("scrim", 0x99465060 - (1 << 32)), self.calls)
        self.assertIn(("clear_flags", 2), self.calls)
        self.assertIn(("add_flags", 0x100000), self.calls)

    def test_sleeping_unlocked_device_uses_backdrop_until_it_wakes(self):
        param = SimpleNamespace(thisObject=self.activity, method=SimpleNamespace(getName=lambda: "onResume"))
        self.state.interactive = False
        self.plugin.style_popup(param)
        self.assertIn(("add_flags", 0x100000), self.calls)
        self.calls.clear()
        self.state.interactive = True
        self.plugin.style_popup(param)
        self.assertIn(("clear_flags", 0x100000), self.calls)
        self.assertIn(("scrim", 0x2E000000), self.calls)


if __name__ == "__main__":
    unittest.main()
