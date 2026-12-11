# SPDX-License-Identifier: GPL-3.0-only

# Native dialog order: global default, low, medium, high, urgent.
PRIORITY_VALUES = (3, 4, 5, 0, 1)


def topic_popup_preferences_type():
    class TopicPopupPreferences(dynamic_proxy(jclass("android.content.SharedPreferences"))):
        # The native popup helper only reads these two preference types.
        def __init__(self, preferences, dialog_id, mode):
            super().__init__()
            self.preferences = preferences
            self.custom_key = f"custom_{dialog_id}"
            self.popup_key = f"popup_{dialog_id}"
            self.mode = mode

        def getBoolean(self, key, default):
            if key == self.custom_key:
                return True
            return self.preferences.getBoolean(key, default)

        def getInt(self, key, default):
            if key == self.popup_key:
                return self.mode
            return self.preferences.getInt(key, default)

    return TopicPopupPreferences


class ForumTopicPopups(PluginFeature):
    def on_plugin_load(self):
        self.hooks = []
        self.active = False
        self.notifications = jclass("org.telegram.messenger.NotificationsController")
        self.messages = jclass("org.telegram.messenger.MessagesController")
        notification_controller = self.notifications.getClass()
        self.push_topic = method(notification_controller, "getPushTopicId", 1)
        self.object_args = jarray(jclass("java.lang.Object"))
        self.preferences_type = topic_popup_preferences_type()
        self.message_type = jclass("org.telegram.messenger.MessageObject")
        self.bind(method(notification_controller, "addToPopupMessages", 5),
                  before=self.apply_topic_preference)

        self.accounts = jclass("org.telegram.messenger.UserConfig")
        self.linear_layout = jclass("android.widget.LinearLayout")
        self.priority_row_type = jclass("org.telegram.ui.Cells.RadioColorCell")
        self.priority_content = field(jclass("org.telegram.ui.ActionBar.AlertDialog").getClass(), "customView")
        alerts = jclass("org.telegram.ui.Components.AlertsCreator").getClass()
        self.bind(method(alerts, "createPrioritySelectDialog", 6), after=self.bind_topic_priority)
        self.hook_popup_appearance()
        self.hook_popup_navigation()
        self.notifications_queue = field(notification_controller, "notificationsQueue").get(None)
        self.delayed_pushes = field(notification_controller, "delayedPushMessages")
        self.notification_delay = field(notification_controller, "notificationDelayRunnable")
        self.other_device_online = field(notification_controller, "lastOnlineFromOtherDevice")
        self.schedule_delay = method(notification_controller, "scheduleNotificationDelay", 1)
        self.connections = jclass("org.telegram.tgnet.ConnectionsManager")
        self.boolean = jclass("java.lang.Boolean")
        self.has_callback_query = int(jclass("android.os.Build$VERSION").SDK_INT) >= 29
        self.bind(method(notification_controller, "processNewMessages", 4), after=self.after_new_messages)
        self.active = True

    def bind(self, target, **callbacks):
        handle = self.hook_method(target, **callbacks)
        if handle is None:
            raise RuntimeError(f"Could not hook {target.getName()}")
        self.hooks.append(handle)

    def on_plugin_unload(self):
        self.active = False
        for hook in reversed(self.hooks):
            self.unhook_method(hook)
        self.hooks.clear()

    def after_new_messages(self, param):
        messages, is_last, _, _ = param.args
        if not self.active or not is_last or messages is None or messages.isEmpty():
            return
        controller = param.thisObject
        candidates = []
        for index in range(messages.size()):
            message = messages.get(index)
            if message is not None and message.messageOwner is not None and message.getDialogId() < 0:
                candidates.append(message)
        if candidates:
            # processNewMessages has already posted the native worker to this same queue.
            self.notifications_queue.postRunnable(R(lambda: self.refresh_pending_topics(controller, candidates)))

    def refresh_pending_topics(self, controller, candidates):
        if not self.active:
            return
        try:
            delayed = self.delayed_pushes.get(controller)
            if delayed.isEmpty():
                return
            for message in candidates:
                if not delayed.contains(message):
                    continue
                if self.forum_topic_id(controller, message, message.getDialogId()) > 0:
                    self.schedule_pending_topics(controller, message.currentAccount)
                    break
        except Exception as error:
            self.log(f"Could not refresh a pending forum notification: {type(error).__name__}")

    def schedule_pending_topics(self, controller, account):
        if self.has_callback_query and self.notifications_queue.getHandlerSync().hasCallbacks(
                self.notification_delay.get(controller)):
            return
        # An unread forum contributes one to the badge even when it has more new messages.
        # Reuse the host's delay runnable so reads, clears, and alert rules stay on the native path.
        online = self.other_device_online.getInt(controller) > self.connections.getInstance(account).getCurrentTime()
        self.schedule_delay.invoke(controller, self.object_args([self.boolean(online)]))

    def apply_topic_preference(self, param):
        _, message, routing_id, is_channel, preferences = param.args
        if is_channel or message.isStoryReactionPush:
            return
        parent_id = message.getDialogId()
        topic_id = self.forum_topic_id(param.thisObject, message, parent_id)
        if topic_id <= 0:
            return

        topic_key = self.notifications.getSharedPrefKey(parent_id, topic_id, True)
        mode = preferences.getInt(f"popup_{topic_key}", 0)
        # The native mention path can use the sender ID for routing.
        if mode == 0 and routing_id != parent_id:
            group_key = self.notifications.getSharedPrefKey(parent_id, 0, True)
            if preferences.getBoolean(f"custom_{group_key}", False):
                mode = preferences.getInt(f"popup_{group_key}", 0)

        if mode in (1, 2):
            param.args[4] = self.preferences_type(preferences, routing_id, mode)

    def forum_topic_id(self, controller, message, dialog_id):
        if dialog_id >= 0 or not self.messages.getInstance(message.currentAccount).isForum(message):
            return 0
        return int(self.push_topic.invoke(controller, self.object_args([message])))

    def bind_topic_priority(self, param):
        _, dialog_id, topic_id, _, on_select, _ = param.args
        if dialog_id == 0 or topic_id <= 0:
            return
        dialog = param.getResult()
        if dialog is None:
            return
        rows = cast(self.linear_layout, self.priority_content.get(dialog))
        if rows is None or rows.getChildCount() != len(PRIORITY_VALUES):
            return

        account = self.accounts.selectedAccount
        preferences = self.messages.getNotificationsSettings(account)
        key = self.notifications.getSharedPrefKey(dialog_id, topic_id)
        priority_key = f"priority_{key}"
        current_value = preferences.getInt(priority_key, PRIORITY_VALUES[0])
        if current_value == 2:  # Legacy value also shown as Urgent in the native UI.
            current_value = PRIORITY_VALUES[-1]

        def select(value):
            editor = preferences.edit()
            editor.putInt(priority_key, value)
            editor.putBoolean(f"custom_{key}", True)
            editor.apply()
            self.notifications.getInstance(account).deleteNotificationChannel(dialog_id, topic_id)
            dialog.dismiss()
            if on_select is not None:
                on_select.run()

        for index, value in enumerate(PRIORITY_VALUES):
            row = cast(self.priority_row_type, rows.getChildAt(index))
            row.setChecked(current_value == value, False)
            row.setOnClickListener(OnClickListener(lambda _, value=value: select(value)))

    def hook_popup_appearance(self):
        self.popup_activity = jclass("org.telegram.ui.PopupNotificationActivity")
        popup = self.popup_activity.getClass()
        self.popup_card = popup.getDeclaredField("popupContainer")
        self.popup_card.setAccessible(True)
        self.relative_layout = jclass("android.widget.RelativeLayout")
        self.relative_layout_params = jclass("android.widget.RelativeLayout$LayoutParams")
        self.view_type = jclass("android.view.View")
        self.ui = jclass("org.telegram.messenger.AndroidUtilities")
        self.theme = jclass("org.telegram.ui.ActionBar.Theme")
        window_flags = jclass("android.view.WindowManager$LayoutParams")
        self.dim_flag = window_flags.FLAG_DIM_BEHIND
        self.wallpaper_flag = window_flags.FLAG_SHOW_WALLPAPER
        self.keyguard_type = jclass("android.app.KeyguardManager")
        self.power_type = jclass("android.os.PowerManager")
        self.color_drawable = jclass("android.graphics.drawable.ColorDrawable")
        self.weak_reference = jclass("java.lang.ref.WeakReference")
        methods = (
            ("onCreate", ("android.os.Bundle",)),
            ("onNewIntent", ("android.content.Intent",)),
            ("onConfigurationChanged", ("android.content.res.Configuration",)),
            ("onResume", ()),
        )
        for name, parameters in methods:
            parameter_types = [jclass(parameter).getClass() for parameter in parameters]
            target = popup.getDeclaredMethod(name, *parameter_types)
            target.setAccessible(True)
            self.bind(target, after=self.style_popup)

    def style_popup(self, param):
        activity = param.thisObject
        card = cast(self.relative_layout, self.popup_card.get(activity))
        if card is None:
            return
        outer = cast(self.relative_layout, card.getParent())
        root = cast(self.view_type, outer.getParent())
        theme_color = self.theme.getColor(self.theme.key_windowBackgroundWhite)
        card.setBackground(self.theme.createRoundRectGradientDrawable(
            self.ui.dp(22), theme_color, theme_color
        ))
        card.setClipToOutline(True)

        window_width = activity.getResources().getConfiguration().screenWidthDp
        margin = self.ui.dp(max(16, (window_width - 440) // 2))
        params = cast(self.relative_layout_params, card.getLayoutParams())
        params.setMargins(margin, params.topMargin, margin, params.bottomMargin)
        card.setLayoutParams(params)

        window = activity.getWindow()
        window.clearFlags(self.dim_flag)
        keyguard = cast(self.keyguard_type, activity.getSystemService("keyguard"))
        power = cast(self.power_type, activity.getSystemService("power"))
        if keyguard.isKeyguardLocked() or not power.isInteractive():
            window.addFlags(self.wallpaper_flag)
            # A neutral tint remains visible when Android has no wallpaper surface to compose.
            root.setBackgroundColor(0x99465060 - (1 << 32))
        else:
            window.clearFlags(self.wallpaper_flag)
            root.setBackgroundColor(0x2E000000)

        if param.method.getName() == "onCreate":
            window.setBackgroundDrawable(self.color_drawable(0))
            card.setClickable(True)
            activity_ref = self.weak_reference(activity)

            def dismiss_outside(_):
                current = cast(self.popup_activity, activity_ref.get())
                if current is not None:
                    current.onBackPressed()

            outer.setOnClickListener(OnClickListener(dismiss_outside))

    def hook_popup_navigation(self):
        popup = self.popup_activity.getClass()
        self.popup_message = popup.getDeclaredField("currentMessageObject")
        self.popup_message.setAccessible(True)
        self.popup_finish = popup.getDeclaredMethod("onFinish")
        self.popup_finish.setAccessible(True)
        self.launch_activity = jclass("org.telegram.ui.LaunchActivity")
        self.intent_type = jclass("android.content.Intent")
        self.clear_task_flag = self.intent_type.FLAG_ACTIVITY_CLEAR_TASK
        target = popup.getDeclaredMethod("openCurrentMessage")
        target.setAccessible(True)
        self.bind(target, before=self.route_popup_message)

    def route_popup_message(self, param):
        activity = param.thisObject
        message = cast(self.message_type, self.popup_message.get(activity))
        if message is None:
            return
        dialog_id = message.getDialogId()
        if dialog_id >= 0:
            return
        controller = self.notifications.getInstance(message.currentAccount)
        topic_id = self.forum_topic_id(controller, message, dialog_id)
        if topic_id <= 0:
            return

        # Use the native launcher contract so cached and unloaded topics follow the same path.
        intent = self.intent_type(activity, self.launch_activity.getClass())
        intent.putExtra("chatId", jlong(-dialog_id))
        intent.putExtra("topicId", jlong(topic_id))
        message_id = message.getId()
        if message_id > 0:
            intent.putExtra("message_id", jint(message_id))
        intent.putExtra("currentAccount", jint(message.currentAccount))
        intent.setAction(f"com.tmessages.openchat{monotonic_ns()}")
        intent.setFlags(self.clear_task_flag)
        activity.startActivity(intent)
        param.setResult(None)
        try:
            self.popup_finish.invoke(activity)
        finally:
            activity.finish()
