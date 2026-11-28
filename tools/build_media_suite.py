"""Build the NagramXF suite from its maintained plugin sources."""

import ast
from io import StringIO
import json
from pathlib import Path
import re
import tokenize

plugins = Path("plugins")
header = '''# SPDX-License-Identifier: GPL-3.0-only
# This combined release is distributed under GNU GPL version 3.
# The TGFastViewer component carries the upstream MIT copyright and permission notice.

from bisect import bisect_left, bisect_right
from collections import OrderedDict
from functools import lru_cache
import json
import math
import re
from time import monotonic
from uuid import uuid4

from android_utils import OnClickListener, OnLongClickListener, R, run_on_ui_thread
from base_plugin import BasePlugin, HookFilter
from client_utils import RequestCallback
from java import cast, dynamic_proxy, jarray, jbyte, jclass, jfloat, jint

__id__ = "nagramxf_media_suite"
__name__ = "NagramXF Enhancements"
__description__ = "Media playback, filters and chat UI · 播放器、消息过滤与聊天界面"
__author__ = "ztszts777 / TGFastViewer by dunxuan"
__version__ = "1.8.0"
__app_version__ = ">=13.2.2"

LANGUAGE_AUTO, LANGUAGE_CHINESE, LANGUAGE_ENGLISH = range(3)
plugin_language = "zh"
ENGLISH_STRINGS = {}


def tr(text):
    return ENGLISH_STRINGS.get(text, text) if plugin_language == "en" else text


def choose_language(mode, system_language):
    if mode == LANGUAGE_CHINESE:
        return "zh"
    if mode == LANGUAGE_ENGLISH:
        return "en"
    code = str(system_language).lower().replace("_", "-").split("-")[0]
    return "zh" if code == "zh" else "en"


def system_language_code():
    if int(jclass("android.os.Build$VERSION").SDK_INT) >= 33:
        context = jclass("org.telegram.messenger.ApplicationLoader").applicationContext
        manager = context.getSystemService("locale")
        if manager is not None:
            locales = cast(jclass("android.app.LocaleManager"), manager).getSystemLocales()
            if not locales.isEmpty():
                return locales.get(0).getLanguage()
    locales = jclass("android.content.res.Resources").getSystem().getConfiguration().getLocales()
    return locales.get(0).getLanguage() if not locales.isEmpty() else "en"


class PluginFeature:
    def __init__(self, owner, flags):
        self.flags = flags
        self.log = owner.log
        self.hook_method = owner.hook_method
        self.hook_all_constructors = owner.hook_all_constructors
        self.unhook_method = owner.unhook_method
        self.get_setting = owner.get_setting
        self.set_setting = owner.set_setting
'''


def component(filename, drop=()):
    path = plugins / filename
    source = path.read_text(encoding="utf-8")
    lines = source.splitlines()
    for node in reversed(ast.parse(source).body):
        removable = isinstance(node, (ast.Import, ast.ImportFrom))
        if isinstance(node, ast.Assign):
            removable = all(isinstance(target, ast.Name) and (
                target.id.startswith("__") or target.id in drop) for target in node.targets)
        if isinstance(node, ast.FunctionDef):
            removable = node.name in drop
        if removable:
            del lines[node.lineno - 1:node.end_lineno]
    combined = ("\n".join(lines).strip().replace("(BasePlugin):", "(PluginFeature):")
                .replace("(MediaCapsule, BasePlugin):", "(MediaCapsule, PluginFeature):"))
    if filename == "media_sleep_timer.plugin":
        combined = combined.replace("resolve_method(", "method(")
        combined = combined.replace('any(member.getName() == "pipHidePrimaryWindowView" for member in viewer.getDeclaredMethods())',
                                    'has_native_method(viewer, "pipHidePrimaryWindowView")')
    elif filename == "system_video_pip.plugin":
        combined = combined.replace('any(member.getName() == "ensurePipSession" for member in self.viewer_type.getDeclaredMethods())',
                                    'has_native_method(self.viewer_type, "ensurePipSession")')
    elif filename == "tgfastviewer_nagramxf.plugin":
        combined = combined.replace("declared_method(", "method(")
    return combined


wrapper = '''
def compact_count_by_ten_thousand(number):
    for unit, suffix in ((100_000_000, "亿"), (10_000, "W")):
        if number >= unit:
            whole, decimal = divmod(number // (unit // 10), 10)
            label = f"{whole}.{decimal}" if decimal else str(whole)
            return label + suffix, (whole * 10 + decimal) * (unit // 10)
    return str(number), number


class TenThousandCounts(PluginFeature):
    def on_plugin_load(self):
        locale = jclass("org.telegram.messenger.LocaleController").getClass()
        self.hook = self.hook_method(method(locale, "formatShortNumber", 2), after=self.after_format)

    def after_format(self, param):
        number = int(param.args[0])
        if number < 1_000 or str(param.getResult()) == str(number):
            return  # Preserve the client's full-number preference.
        label, rounded = compact_count_by_ten_thousand(number)
        if param.args[1] is not None:
            param.args[1][0] = rounded
        param.setResult(label)

    def on_plugin_unload(self):
        if hasattr(self, "hook"):
            self.unhook_method(self.hook)


class MainTabsGlass(PluginFeature):
    HEIGHT = 48
    NATIVE_HEIGHT = 56
    GLASS_TINT_ALPHA = 158

    def on_plugin_load(self):
        self.hooks = []
        self.fragments = []
        self.active = True
        self.tabs_type = jclass("org.telegram.ui.MainTabsActivity")
        self.dialogs_type = jclass("org.telegram.ui.DialogsActivity").getClass()
        self.launch = jclass("org.telegram.ui.LaunchActivity")
        self.weak = jclass("java.lang.ref.WeakReference")
        self.integer = jclass("java.lang.Integer")
        self.dp = jclass("org.telegram.messenger.AndroidUtilities").dp
        self.refresh_dialogs = method(self.dialogs_type, "refreshSearchSettingsUi", 0)
        self.no_args = jarray(jclass("java.lang.Object"))([])
        owner = self.tabs_type.getClass()
        self.refresh_tab_source = method(owner, "blur3_invalidateBlur", 0)
        self.refresh_dialog_source = (method(self.dialogs_type, "blur3_InvalidateBlur", 0)
                                      if has_native_method(self.dialogs_type, "blur3_InvalidateBlur") else None)
        self.views = tuple(field(owner, name) for name in ("tabsView", "tabsBarContainer", "searchTabButton"))
        self.margin = jclass("tw.nekomimi.nekogram.helpers.MainTabsHelper").getMainTabsMargin()
        self.render_node = None
        self.blurred_drawable = jclass("org.telegram.ui.Components.blur3.drawable.BlurredBackgroundDrawable")
        self.enabled_effects = []
        if self.refresh_dialog_source is not None and jclass("android.os.Build$VERSION").SDK_INT >= 33:
            self.render_node = jclass("org.telegram.ui.Components.blur3.drawable.BlurredBackgroundDrawableRenderNode")
            render_type = self.render_node.getClass()
            self.effect = field(render_type, "liquidGlassEffect")
            self.fill = field(render_type, "renderNodeFill")
            self.glass_tint = field(self.blurred_drawable.getClass(), "backgroundColor")
            self.glass_provider = field(self.blurred_drawable.getClass(), "colorProvider")
            self.chat_glass = jclass("org.telegram.ui.Components.blur3.drawable.color.impl.BlurredBackgroundProviderImpl")
            self.hooks.append(self.hook_method(method(render_type, "updateColors", 0), after=self.after_glass_colors))
        helper = jclass("tw.nekomimi.nekogram.helpers.MainTabsHelper").getClass()
        for name, height in (("getMainTabsHeight", self.HEIGHT),
                             ("getMainTabsHeightWithMargins", self.HEIGHT + 2 * self.margin)):
            self.hooks.append(self.hook_method(method(helper, name, 0),
                before=lambda param, value=height: param.setResult(self.integer(value))))
        for name, arity in (("createView", 1), ("onResume", 0)):
            self.hooks.append(self.hook_method(method(owner, name, arity), after=self.after_tabs))
        activity = self.launch.instance
        if activity is not None and activity.getActionBarLayout() is not None:
            stack = activity.getActionBarLayout().getFragmentStack()
            for index in range(stack.size()):
                fragment = stack.get(index)
                if owner.isInstance(fragment):
                    self.style_tabs(fragment)

    def after_tabs(self, param):
        self.style_tabs(param.thisObject)

    def style_tabs(self, fragment, enabled=True):
        tabs, bar, search = (part.get(fragment) for part in self.views)
        if tabs is None or bar is None or search is None:
            return
        self.fragments = [ref for ref in self.fragments if ref.get() is not None]
        if enabled and not any(ref.get() == fragment for ref in self.fragments):
            self.fragments.append(self.weak(fragment))
        height = self.HEIGHT if enabled else self.NATIVE_HEIGHT
        changed = False
        for view, size in ((tabs, height + 2 * self.margin), (bar, height + 2 * self.margin),
                           (search, height)):
            params = view.getLayoutParams()
            if params.height != self.dp(size) or (view == search and params.width != self.dp(size)):
                params.height = self.dp(size)
                if view == search:
                    params.width = self.dp(size)
                view.setLayoutParams(params)
                changed = True
        icon = search.getChildAt(0)
        padding = self.dp(12 if enabled else 14)
        if icon is not None and icon.getPaddingTop() != padding:
            icon.setPadding(padding, padding, padding, padding)
        background_changed = False
        for view in (tabs, search):
            background = view.getBackground()
            if background is not None:
                provider = fragment.getResourceProvider() if self.render_node is not None else None
                if self.style_background(background, height, enabled, provider):
                    background_changed = True
        if changed or background_changed:
            fragment = cast(self.tabs_type, fragment)
            dialogs = fragment.getCurrentVisibleFragment()
            is_dialogs = dialogs is not None and self.dialogs_type.isInstance(dialogs)
            if changed and is_dialogs:
                self.refresh_dialogs.invoke(dialogs, self.no_args)
            root = fragment.getFragmentView()
            if root is not None:
                if changed:
                    root.requestApplyInsets()
                if self.render_node is not None:
                    # Rebuild native capture from the compact bounds after the next layout.
                    def refresh():
                        if self.active != enabled or fragment.getFragmentView() != root or not root.isAttachedToWindow():
                            return
                        try:
                            if is_dialogs and dialogs == fragment.getCurrentVisibleFragment():
                                self.refresh_dialog_source.invoke(dialogs, self.no_args)
                            self.refresh_tab_source.invoke(fragment, self.no_args)
                            tabs.invalidate()
                            search.invalidate()
                        except Exception as error:
                            self.log(f"Could not refresh main-tabs glass: {type(error).__name__}: {error}")

                    run_on_ui_thread(refresh, 32)

    def after_glass_colors(self, param):
        node = param.thisObject
        if any(state[0].get() == node for state in self.enabled_effects):
            self.apply_glass_tint(node)

    def apply_glass_tint(self, node):
        color = self.glass_tint.getInt(node)
        if ((color >> 24) & 255) > self.GLASS_TINT_ALPHA:
            tinted = (self.GLASS_TINT_ALPHA << 24) | (color & 0xFFFFFF)
            self.glass_tint.setInt(node, jint(tinted - (1 << 32)))

    def style_background(self, drawable, height, enabled, provider=None):
        if not self.blurred_drawable.getClass().isInstance(drawable):
            return False
        drawable = cast(self.blurred_drawable, drawable)
        if self.render_node is not None and self.render_node.getClass().isInstance(drawable):
            node = cast(self.render_node, drawable)
            self.enabled_effects = [state for state in self.enabled_effects if state[0].get() is not None]
            state = next((state for state in self.enabled_effects if state[0].get() == node), None)
            if enabled == (state is not None):
                return False
            if enabled and state is None:
                added = self.effect.get(node) is None
                if added:
                    node.setLiquidGlassEffectAllowed()
                original = self.glass_provider.get(node)
                self.enabled_effects.append((self.weak(node), added, original))
                node.setColorProvider(self.chat_glass.bottomPanelChatActivity(provider))
                self.apply_glass_tint(node)
            elif not enabled and state is not None:
                self.enabled_effects.remove(state)
                if state[1]:
                    self.effect.set(node, None)
                    self.fill.get(node).setRenderEffect(None)
                node.setColorProvider(state[2])
            node.invalidateDisplayList()
        drawable.setRadius(jfloat(self.dp(height / 2)))
        drawable.invalidateSelf()
        return self.render_node is not None

    def on_plugin_unload(self):
        self.active = False
        for hook in self.hooks:
            self.unhook_method(hook)
        for ref in self.fragments:
            fragment = ref.get()
            if fragment is not None:
                self.style_tabs(fragment, enabled=False)


def settings_groups():
    return (
        ("聊天与列表", ((None, (
            ("filter_display", "AyuGram 过滤增强", "将既有过滤规则应用到聊天预览、置顶消息和媒体库"),
            ("bookmarks", "收藏增强", "在聊天和媒体查看器添加书签，识别已有收藏并防止重复"),
            ("long_attachment_names", "三行文件名", "最多显示三行，过长时省略中间并保留首尾"),
            ("main_tabs_glass", "聊天列表玻璃底栏", "聊天列表底部的标签和搜索"),
            ("chat_folder_return", "返回原聊天文件夹", "退出聊天时恢复进入前所在的文件夹"),
            ("cache_limit_check", "缓存上限检查", "到达检查条件时启动 NagramXF 原生缓存清理"),
        )),)),
        ("媒体浏览", ((None, (
            ("fast_viewer", "相邻媒体预加载", "打开媒体时预载前后内容，保持相册完整"),
            ("album_thumbnails", "媒体缩略图", "点击把手展开或收起，拖动可调大小"),
            ("media_library_prefetch", "媒体库预加载", "接近已加载区域末尾时提前请求下一页"),
        )),)),
        ("照片与视频查看器", (
            ("界面与入口", (
                ("video_toolbar", "视频查看器界面", "播放控件、顶部说明、视频设置和媒体库定位"),
                ("photo_shadows", "照片查看器界面", "顶部说明、阴影和媒体库定位"),
            )),
            ("播放与缩放手势", (
                ("double_tap", "双击播放或暂停", "双击视频中央"),
                ("double_tap_seek", "双击快退或快进", "双击视频两侧"),
                ("hold_speed", "长按加速", "松手恢复原速"),
                ("pinch", "双指缩放", None),
                ("brightness_swipe", "左侧竖滑调亮度", "退出播放器后恢复"),
                ("volume_swipe", "右侧竖滑调音量", "退出播放器后恢复"),
            )),
            ("全屏与旋转", (
                ("fullscreen_swipe", "中央竖滑切换全屏", "视频中央下滑进入，上滑退出"),
                ("auto_fullscreen", "打开媒体时自动旋转", "打开视频时按比例调整方向，打开照片时保持当前方向"),
                ("auto_fullscreen_on_switch", "切换媒体时自动旋转", "左右切换照片或视频时按比例调整方向"),
                ("orientation", "按媒体比例锁定方向", "转动设备至与媒体相符的方向后锁定"),
            )),
            ("视频亮度与音量振动", ()),
        )),
        ("音乐播放器", ((None, (
            ("audio_toolbar", "音乐播放器布局", "双行控件、倍速和在聊天中查看"),
            ("hide_audio_profile_button", "隐藏音乐资料页按钮", None),
        )),)),
        ("播放方式与定时", ((None, (
            ("video_autoplay", "视频播放模式选项", "在视频设置中选择播完停止、循环播放或连续播放"),
            ("timer", "睡眠定时", "在视频与音乐播放器显示定时时钟"),
        )),)),
        ("视频后台与系统播控", ((None, (
            ("background_audio", "后台听视频", "退出视频页后保留音频和播放状态"),
            ("system_pip", "系统画中画", None),
            ("media_controls", "视频系统播控", None),
        )),)),
    )


SETTINGS = tuple(setting for _, sections in settings_groups() for _, group in sections for setting in group)

DEFAULTS = {"auto_fullscreen_on_switch": False, "long_attachment_names": False}
TABLET_DEFAULTS = dict(DEFAULTS, auto_fullscreen=False, orientation=False)
ROTATION_SETTINGS = ("auto_fullscreen", "auto_fullscreen_on_switch", "orientation")


def switch_defaults():
    if jclass is not None:
        context = jclass("org.telegram.messenger.ApplicationLoader").applicationContext
        if context is not None and context.getResources().getConfiguration().smallestScreenWidthDp >= 600:
            return TABLET_DEFAULTS
    return DEFAULTS

SUITE_DEFAULTS = {"thumbnail_portrait_position": THUMBNAIL_POSITION_BOTTOM,
                  "adjustment_tick_strength": 60, "adjustment_tick_rate": 30}
SWITCH_KEYS = frozenset(key for key, _, _ in SETTINGS)


class ChatFolderReturn(PluginFeature):
    def on_plugin_load(self):
        dialogs = jclass("org.telegram.ui.DialogsActivity").getClass()
        self.chat = jclass("org.telegram.ui.ChatActivity").getClass()
        page = jclass("org.telegram.ui.DialogsActivity$ViewPage").getClass()
        self.tabs = field(dialogs, "filterTabsView")
        self.pages = field(dialogs, "viewPages")
        self.selected = field(page, "selectedType")
        self.dialogs_type = dialogs
        self.main_tabs_type = jclass("org.telegram.ui.MainTabsActivity").getClass()
        self.weak = jclass("java.lang.ref.WeakReference")
        self.origins = []
        self.hooks = []
        self.hooks.append(self.hook_method(method(self.chat, "onResume", 0), after=self.remember_folder))
        self.hooks.append(self.hook_method(method(dialogs, "onResume", 0), after=self.restore_folder))
        self.hooks.append(self.hook_method(method(dialogs, "onBecomeFullyVisible", 0),
                                           after=lambda param: self.restore_folder(param, committed=True)))

    def visible_fragment(self, fragment):
        return fragment.getCurrentVisibleFragment() if self.main_tabs_type.isInstance(fragment) else fragment

    def remember_folder(self, param):
        chat = param.thisObject
        navigation = chat.getParentLayout()
        if navigation is None or chat.isInPreviewMode():
            return
        stack = navigation.getFragmentStack()
        count = stack.size()
        if count < 2 or stack.get(count - 1) != chat:
            return
        dialogs = self.visible_fragment(stack.get(count - 2))
        if not self.dialogs_type.isInstance(dialogs) or dialogs.getCurrentAccount() != chat.getCurrentAccount():
            return
        self.origins = [entry for entry in self.origins if entry[0].get() is not None]
        if any(entry[0].get() == dialogs and entry[1].get() == chat for entry in self.origins):
            return
        self.origins = [entry for entry in self.origins if entry[0].get() != dialogs]
        tabs = self.tabs.get(dialogs)
        if tabs is not None and tabs.getTabsCount() > 1 and not tabs.isFirstTabSelected():
            stable_id = tabs.getCurrentTabStableId()
            if stable_id >= 0:
                self.origins.append((self.weak(dialogs), self.weak(chat), dialogs.getCurrentAccount(), stable_id))

    def restore_folder(self, param, committed=False):
        dialogs = param.thisObject
        entry = next((entry for entry in self.origins if entry[0].get() == dialogs), None)
        if entry is None:
            return
        if dialogs.getCurrentAccount() != entry[2]:
            self.origins.remove(entry)
            return
        navigation = dialogs.getParentLayout()
        if navigation is None:
            return
        top = navigation.getLastFragment()
        if self.visible_fragment(top) != dialogs and (committed or top != entry[1].get()):
            return
        if committed:
            self.origins.remove(entry)
        tabs, pages = self.tabs.get(dialogs), self.pages.get(dialogs)
        if tabs is None or tabs.getVisibility() != 0 or pages is None or not len(pages) or pages[0] is None:
            return
        self.select_folder(dialogs, tabs, pages[0], entry[3])

    def select_folder(self, dialogs, tabs, page, stable_id):
        for position in range(tabs.getTabsCount()):
            if tabs.getStableId(position) != stable_id:
                continue
            tab = tabs.getTab(position)
            filters = dialogs.getMessagesController().getDialogFilters()
            if tab.isLocked or not 0 <= tab.id < filters.size():
                return
            current = filters.get(tab.id)
            if (0 if current.isDefault() else current.localId) != stable_id:
                return
            if self.selected.getInt(page) == tab.id and tabs.getCurrentTabStableId() == stable_id:
                return
            if tabs.selectTabWithStableId(stable_id):
                self.selected.setInt(page, tab.id)
                dialogs.switchToCurrentSelectedMode(False)
                tabs.finishAddingTabs(False)
                tabs.getTabsContainer().scrollToPosition(position)
            return

    def on_plugin_unload(self):
        self.origins.clear()
        for hook in self.hooks:
            self.unhook_method(hook)


class PluginSettingRows(PluginFeature):
    def on_plugin_load(self):
        screen = jclass("com.exteragram.messenger.plugins.ui.PluginSettingsActivity").getClass()
        cell = jclass("org.telegram.ui.Cells.TextCheckCell").getClass()
        controller = jclass("com.exteragram.messenger.plugins.PluginsController").getClass()
        self.settings_engine_type = jclass("com.exteragram.messenger.plugins.PluginsController$PluginsEngine")
        self.screen_plugin = field(screen, "plugin")
        self.screen_list = field(screen, "listView")
        self.screen_reset = next((member for member in screen.getDeclaredFields()
                                  if member.getName() == "resetItem"), None)
        if self.screen_reset is not None:
            self.screen_reset.setAccessible(True)
        self.row_title = field(cell, "textView")
        self.row_detail = field(cell, "valueTextView")
        self.measure_spec = jclass("android.view.View$MeasureSpec")
        self.dp = jclass("org.telegram.messenger.AndroidUtilities").dp
        self.weak_reference = jclass("java.lang.ref.WeakReference")
        self.lists = []
        self.settings_reset = None
        self.hooks = [
            self.hook_method(method(screen, "createView", 1), after=self.track_settings_list),
            self.hook_method(method(cell, "onMeasure", 2), before=self.measure_text_rows),
            self.hook_method(method(controller, "setPluginSetting", 3), before=self.save_switch_without_rebind),
        ]

    def track_settings_list(self, param):
        screen = param.thisObject
        plugin = self.screen_plugin.get(screen)
        listing = self.screen_list.get(screen)
        if plugin is not None and plugin.getId() == __id__ and listing is not None:
            self.lists = [ref for ref in self.lists if ref.get() not in (None, listing)]
            self.lists.append(self.weak_reference(listing))
            reset = self.screen_reset.get(screen) if self.screen_reset is not None else None
            self.settings_reset = self.weak_reference(reset) if reset is not None else None

    def save_switch_without_rebind(self, param):
        plugin_id, key, value = param.args
        if plugin_id != __id__ or key not in SWITCH_KEYS:
            return
        engine = param.thisObject.getPluginEngine(plugin_id)
        if engine is None:
            return
        # The native row and its UItem have already toggled; the caller still runs its on-change callback.
        cast(self.settings_engine_type, engine).setPluginSetting(plugin_id, key, value)
        param.setResult(None)
        reset = self.settings_reset
        if reset is not None:
            def show_reset():
                item = reset.get()
                if item is not None and item.getVisibility() != 0:
                    item.setVisibility(0)

            run_on_ui_thread(show_reset)

    def measure_text_rows(self, param):
        cell = param.thisObject
        parent = cell.getParent()
        if parent is None or not any(ref.get() == parent for ref in self.lists):
            return
        detail = self.row_detail.get(cell)
        if detail.getVisibility() != 0:
            return
        title = self.row_title.get(cell)
        title_params, detail_params = title.getLayoutParams(), detail.getLayoutParams()
        for label in (title, detail):
            if label.getMaxLines() != 2147483647 or label.getEllipsize() is not None:
                label.setSingleLine(False)
                label.setMaxLines(2147483647)
                label.setEllipsize(None)
        spec = self.measure_spec
        width = spec.getSize(int(param.args[0])) - cell.getPaddingLeft() - cell.getPaddingRight()
        title_width = max(1, width - title_params.leftMargin - title_params.rightMargin)
        title.measure(spec.makeMeasureSpec(title_width, spec.EXACTLY), spec.makeMeasureSpec(0, spec.UNSPECIFIED))
        detail_params.topMargin = title_params.topMargin + title.getMeasuredHeight() + self.dp(3)

    def on_plugin_unload(self):
        for hook in getattr(self, "hooks", ()):
            self.unhook_method(hook)


class MediaLibraryPrefetch(PluginFeature):
    def on_plugin_load(self):
        layout = jclass("org.telegram.ui.Components.SharedMediaLayout").getClass()
        page = jclass("org.telegram.ui.Components.SharedMediaLayout$MediaPage").getClass()
        data = jclass("org.telegram.ui.Components.SharedMediaLayout$SharedMediaData").getClass()
        controller = jclass("org.telegram.messenger.MediaDataController")
        self.media_types = (controller.MEDIA_PHOTOVIDEO, controller.MEDIA_FILE, controller.MEDIA_AUDIO,
                            controller.MEDIA_URL, controller.MEDIA_MUSIC, controller.MEDIA_GIF)
        self.photo_types = (controller.MEDIA_PHOTOVIDEO, controller.MEDIA_PHOTOS_ONLY,
                            controller.MEDIA_VIDEOS_ONLY)
        self.pages = field(layout, "mediaPages")
        self.data = field(layout, "sharedMediaData")
        self.selected = field(page, "selectedType")
        self.searching = field(layout, "searching")
        self.search_was = field(layout, "searchWas")
        self.changing_columns = field(layout, "photoVideoChangeColumnsAnimation")
        self.pending_jump = field(layout, "jumpToRunnable")
        self.parent = field(layout, "profileActivity")
        self.dialog = field(layout, "dialog_id")
        self.merge_dialog = field(layout, "mergeDialogId")
        self.topic = field(layout, "topicId")
        self.skip_photos = field(layout, "skipPhotos")
        self.loading = field(data, "loading")
        self.fast_scroll_loading = field(data, "loadingAfterFastScroll")
        self.looper = jclass("android.os.Looper")
        self.ui_thread = self.looper.getMainLooper()
        self.request_failed = False
        events = jclass("org.telegram.messenger.NotificationCenter")
        self.hooks = [
            self.hook_method(method(layout, "checkLoadMoreScroll", 3), after=self.after_scroll_check),
            self.hook_method(method(events.getClass(), "postNotificationNameInternal", 3),
                             before=self.filter_missing_deleted_media,
                             before_filters=[HookFilter.ArgumentEqual(0, jclass("java.lang.Integer")(events.mediaDidLoad))]),
        ]

    def filter_missing_deleted_media(self, param):
        payload = param.args[2]
        if len(payload) < 8 or int(payload[4]) not in (0, 1, 2, 4, 5, 6, 7):
            return
        media = payload[2]
        if media is None:
            return
        # The client has already checked local availability on its file queue.
        for index in range(media.size() - 1, -1, -1):
            if unavailable_deleted_media(media.get(index)):
                media.remove(index)

    def after_scroll_check(self, param):
        if self.request_failed or self.looper.myLooper() != self.ui_thread:
            return
        layout, (page, listing, manager) = param.thisObject, param.args
        kind = self.selected.getInt(page)
        if (not 0 <= kind < len(self.media_types) or self.pages.get(layout)[0] != page
                or not listing.isShown() or (self.searching.getBoolean(layout) and self.search_was.getBoolean(layout))
                or self.changing_columns.getBoolean(layout) or self.pending_jump.get(layout) is not None):
            return
        data = self.data.get(layout)[kind]
        if self.loading.getBoolean(data) or self.fast_scroll_loading.getBoolean(data):
            return
        scrollbar = listing.getFastScroll()
        if scrollbar is not None and scrollbar.isPressed():
            return
        first, last = manager.findFirstVisibleItemPosition(), manager.findLastVisibleItemPosition()
        if first < 0 or last < first:
            return
        if kind in (0, 1, 2, 4):
            start = data.getStartOffset()
            end = start + data.getMessages().size()
        else:
            adapter = listing.getAdapter()
            if adapter is None:
                return
            start, end = 0, adapter.getItemCount()
        remaining = end - last - 1
        if last < start or not 0 < remaining <= min(48, max(12, last - first + 1)):
            return
        self.request_next_page(layout, data, kind)

    def request_next_page(self, layout, data, kind):
        source = int(bool(data.endReached[0]))
        dialog = self.merge_dialog.getLong(layout) if source else self.dialog.getLong(layout)
        parent = self.parent.get(layout)
        if not dialog or data.endReached[source] or parent is None:
            return
        photo_filter = int(data.filterType) if kind == 0 else 0
        media_type = self.photo_types[photo_filter] if photo_filter in (1, 2) else self.media_types[kind]
        # Reuse the host cursor and request identity. Only the real date jump owns its loading flag.
        self.loading.setBoolean(data, True)
        try:
            parent.getMediaDataController().loadMedia(
                dialog, 50, int(data.max_id[source]), 0, media_type, self.topic.getLong(layout),
                1, parent.getClassGuid(), int(data.requestIndex), None, None, self.skip_photos.getBoolean(None))
        except Exception as error:
            self.loading.setBoolean(data, False)
            self.request_failed = True
            self.log(f"Media library prefetch fell back to native scrolling: {type(error).__name__}")

    def on_plugin_unload(self):
        for hook in self.hooks:
            self.unhook_method(hook)


FEATURES = (
    (PluginSettingRows, ()),
    (AttachmentNames, ("long_attachment_names",)),
    (CacheLimitSchedule, ("cache_limit_check",)),
    (MediaLibraryPrefetch, ("media_library_prefetch",)),
    (FastViewerPlugin, ("fast_viewer",)),
    (AyuFilterDisplayFix, ("filter_display",)),
    (MainTabsGlass, ("main_tabs_glass",)),
    (ChatFolderReturn, ("chat_folder_return",)),
    (TenThousandCounts, ()),
    (VideoSeekbarGestureInsets, ("video_toolbar", "photo_shadows", "album_thumbnails", "bookmarks",
                               "double_tap", "double_tap_seek", "hold_speed",
                               "pinch", "fullscreen_swipe", "orientation",
                               "brightness_swipe", "volume_swipe", "auto_fullscreen", "auto_fullscreen_on_switch")),
    (MediaSleepTimer, ("timer", "audio_toolbar", "hide_audio_profile_button")),
    (SystemVideoPip, ("system_pip", "media_controls", "background_audio", "video_autoplay")),
)


class NagramXFMediaSuite(BasePlugin):
    def select_language(self, mode):
        global plugin_language
        language = system_language_code() if mode == LANGUAGE_AUTO and jclass is not None else "zh"
        plugin_language = choose_language(mode, language)

    def change_language(self, mode):
        mode = int(mode)
        self.select_language(mode)
        self.set_setting("plugin_language", mode, reload_settings=True)
        player = self.components.get(SystemVideoPip)
        if player is not None:
            run_on_ui_thread(player[1].refresh_language)

    def settings_backup(self):
        if not hasattr(self, "settings_preferences"):
            context = jclass("org.telegram.messenger.ApplicationLoader").applicationContext
            self.settings_preferences = context.getSharedPreferences("nagramxf_media_suite_settings", 0)
        return self.settings_preferences

    def get_setting(self, key, default=None):
        saved = super().get_setting(key, None)
        backup = self.settings_backup()
        cached = backup.getString(key, None)
        if saved is not None:
            encoded = json.dumps(saved, ensure_ascii=False)
            if cached != encoded:
                backup.edit().putString(key, encoded).apply()
            return saved
        if cached is not None:
            try:
                return json.loads(str(cached))
            except ValueError:
                pass
        return SUITE_DEFAULTS.get(key, default)

    def set_setting(self, key, value, reload_settings=False):
        self.settings_backup().edit().putString(key, json.dumps(value, ensure_ascii=False)).apply()
        return super().set_setting(key, value, reload_settings)

    def on_plugin_load(self):
        self.select_language(self.get_setting("plugin_language", LANGUAGE_AUTO))
        defaults = switch_defaults()
        self.flags = {key: bool(self.get_setting(key, defaults.get(key, True))) for key, _, _ in SETTINGS}
        self.components = {}
        self.running = True
        run_on_ui_thread(lambda: self.apply_settings(stagger=True), 24)

    def create_settings(self):
        from ui.settings import Custom, Divider, Header, Input, Selector, Switch, Text

        self.select_language(self.get_setting("plugin_language", LANGUAGE_AUTO))
        native_item = jclass("org.telegram.ui.Components.UItem")
        rows = [Selector(key="plugin_language", text="插件语言", default=LANGUAGE_AUTO,
                         items=["跟随系统语言", "简体中文", "English"],
                         on_change=self.change_language)]
        defaults = switch_defaults()
        for title, sections in settings_groups():
            rows.extend((Divider(), Header(text=title)))
            for index, (subtitle, group) in enumerate(sections, 1):
                if subtitle is not None:
                    rows.append(Custom(item=native_item.asBlackHeader(subtitle).setId(index)))
                for key, label, detail in group:
                    default = defaults.get(key, True)
                    if key in ROTATION_SETTINGS:
                        default = bool(self.get_setting(key, default))
                    rows.append(Switch(key=key, text=label, subtext=detail, default=default,
                                       on_change=lambda enabled, name=key: self.change_feature(name, enabled)))
                    if key == "hold_speed":
                        speeds = (*[f"{speed:g}×" for speed in HOLD_SPEED_PRESETS], "自定义")
                        rows.extend((Header(text="长按倍速预设"), self.slider_setting(
                            5, "hold_speed_preset", 0, len(speeds) - 1, DEFAULT_HOLD_SPEED_INDEX, choices=speeds)))
                        rows.append(Input(key="hold_speed_custom", text="长按自定义倍速", default="2.5",
                                          subtext="预设选「自定义」后使用",
                                          on_change=lambda value: self.change_video_value("hold_speed_custom", value)))
                    elif key == "album_thumbnails":
                        rows.append(thumbnail_default_state_setting(
                            lambda value: self.change_video_value("thumbnail_default_state", value)))
                        rows.append(thumbnail_state_scope_setting(
                            lambda value: self.change_video_value("thumbnail_state_scope", value)))
                        rows.append(thumbnail_position_setting(
                            lambda value: self.change_video_value("thumbnail_portrait_position", value),
                            SUITE_DEFAULTS["thumbnail_portrait_position"]))
                if subtitle == "视频亮度与音量振动":
                    rows.extend([
                        Header(text="振动强度"),
                        self.slider_setting(6, "adjustment_tick_strength", 0, 100,
                                            SUITE_DEFAULTS["adjustment_tick_strength"], lambda n: f"{n}%" if n else "关闭"),
                        Header(text="振动频率上限"),
                        self.slider_setting(7, "adjustment_tick_rate", 0, 30,
                                            SUITE_DEFAULTS["adjustment_tick_rate"], lambda n: f"{n} 次/秒" if n else "关闭"),
                        Header(text="亮度与音量振动间隔"),
                        self.slider_setting(8, "adjustment_tick_percent", 1, 100,
                                            DEFAULT_ADJUSTMENT_TICK_PERCENT, lambda n: f"{n}%"),
                    ])
            if title == "聊天与列表":
                rows.append(self.full_numbers_setting(native_item))
        docs_locale = "zh-cn/" if plugin_language == "zh" else ""
        rows.extend((Divider(), Header(text="项目链接")))
        for text, detail, url in (
            ("项目仓库", "NagramXF Enhancements", "https://github.com/ztszts777/nagramxf-enhancements"),
            ("使用文档", None, f"https://ztszts777.github.io/nagramxf-enhancements/{docs_locale}features.html"),
            ("我的主页", None, "https://github.com/ztszts777"),
        ):
            rows.append(Text(text=text, subtext=detail, icon="msg_link",
                             on_click=lambda view, link=url: self.open_project_link(view, link)))
        return rows

    def open_project_link(self, view, url):
        jclass("org.telegram.messenger.browser.Browser").openUrlInSystemBrowser(view.getContext(), url)

    def full_numbers_setting(self, native_item):
        from ui.settings import Custom

        config = jclass("tw.nekomimi.nekogram.NekoConfig").disableNumberRounding
        item = native_item.asCheck(9, "显示完整数字",
                                   "关闭时使用 K 转 W，如 48K → 4.8W。与 NagramXF 通用设置同步。", True)
        item.setChecked(config.Bool())

        def toggle(view):
            checked = config.toggleConfigBool()
            item.setChecked(checked)
            cast(jclass("org.telegram.ui.Cells.TextCheckCell"), view).setChecked(checked)

        return Custom(item=item, on_click=toggle)

    def slider_setting(self, row_id, key, minimum, maximum, default, format_value=None, *, choices=None):
        from ui.settings import Custom

        native_item = jclass("org.telegram.ui.Components.UItem")
        string = jclass("java.lang.String")
        initial = adjustment_tick_value(self.get_setting(key, default), default, minimum, maximum)
        owner = self

        class Change(dynamic_proxy(jclass("org.telegram.messenger.Utilities$Callback"))):
            def run(self, value):
                value = int(value)
                if value != item.intValue:
                    item.intValue = value
                    owner.change_video_value(key, value)

        if choices is not None:
            item = native_item.asSlideView(jarray(string)(choices), initial, Change())
        else:
            class Label(dynamic_proxy(jclass("org.telegram.messenger.Utilities$CallbackReturn"))):
                def run(self, value):
                    return string(format_value(int(value)))

            item = native_item.asIntSlideView(0, minimum, initial, maximum, Label(), Change())
        return Custom(item=item.setId(row_id))

    def change_feature(self, key, enabled):
        enabled = bool(enabled)
        self.flags[key] = enabled
        if key in ROTATION_SETTINGS:
            video = self.components.get(VideoSeekbarGestureInsets)
            if video is not None:
                video[1].flags[key] = enabled
        self.set_setting(key, enabled)
        affected = tuple((feature, keys) for feature, keys in FEATURES if key in keys)
        run_on_ui_thread(lambda: self.apply_settings(affected), 32)

    def change_video_value(self, key, value):
        self.set_setting(key, value)
        entry = self.components.get(VideoSeekbarGestureInsets)
        if entry is not None:
            run_on_ui_thread(lambda: self.configure_video_values(entry[1]))

    def configure_video_values(self, component):
        component.hold_speed = selected_hold_speed(
            self.get_setting("hold_speed_preset", DEFAULT_HOLD_SPEED_INDEX), self.get_setting("hold_speed_custom", "2.5"))
        component.configure_adjustment_ticks(self.get_setting("adjustment_tick_rate", "12"),
                                             self.get_setting("adjustment_tick_percent", "1"),
                                             self.get_setting("adjustment_tick_strength", "42"))
        component.load_thumbnail_width()
        component.configure_thumbnail_state()

    def apply_settings(self, features=FEATURES, stagger=False):
        if not self.running:
            return
        if stagger and len(features) > 1:
            remaining = features[1:]
            features = features[:1]
            run_on_ui_thread(lambda: self.apply_settings(remaining, stagger=True), 24)
        for feature, keys in features:
            values = tuple(self.flags[key] for key in keys)
            previous = self.components.get(feature)
            if previous is not None and previous[0] == values:
                continue
            if (feature is VideoSeekbarGestureInsets and previous is not None
                    and any(values) and previous[0][:-1] == values[:-1]):
                component = previous[1]
                component.flags["auto_fullscreen_on_switch"] = values[-1]
                self.components[feature] = (values, component)
                continue
            if feature is MediaSleepTimer and previous is not None and previous[0][0] == values[0] and any(values):
                component = previous[1]
                component.flags.update(zip(keys, values))
                self.components[feature] = (values, component)
                if previous[0][1] and not values[1]:
                    component.restore_mini_audio_speed()
                for audio_ref, _, _ in component.audio_rows:
                    audio = audio_ref.get()
                    if audio is not None:
                        component.update_audio_footer(audio, restore=any(
                            before and not after for before, after in zip(previous[0][1:], values[1:])))
                        component.audio_layout.get(audio).requestLayout()
                continue
            if feature is SystemVideoPip and previous is not None and any(values):
                component = previous[1]
                component.flags.update(zip(keys, values))
                self.components[feature] = (values, component)
                component.refresh_features(previous[0][:2] != values[:2])
                continue
            if previous is not None:
                self.components.pop(feature)
                previous[1].on_plugin_unload()
            if not keys or any(values):
                component = feature(self, dict(zip(keys, values)))
                if feature is VideoSeekbarGestureInsets:
                    self.configure_video_values(component)
                    component.on_thumbnail_edge = self.prefetch_thumbnail_edge
                    component.open_timer_from_toolbar = self.open_timer_from_toolbar
                    component.caption_source_hidden = self.album_caption_hidden
                if feature is FastViewerPlugin:
                    component.on_sidebar_page = self.refresh_sidebar_page
                    component.on_sidebar_continue = self.continue_sidebar_page
                if feature is SystemVideoPip:
                    component.on_background_handoff = self.keep_video_timer
                    component.autoplay_timer_due = self.video_timer_due
                    component.make_playback_mode_capsule = self.make_playback_mode_capsule
                if feature is MediaSleepTimer:
                    component.make_timer_capsule = self.make_timer_capsule
                    component.make_video_timer_popup = self.make_video_timer_popup
                self.components[feature] = (values, component)
                try:
                    component.on_plugin_load()
                except Exception as error:
                    self.log(f"{feature.__name__}: {type(error).__name__}: {error}")
                    try:
                        component.on_plugin_unload()
                    except Exception:
                        pass
                    self.components.pop(feature, None)

    def get_capsule_ui(self):
        if not hasattr(self, "capsule_ui"):
            capsule = MediaCapsule()
            capsule.initialize_capsule_ui()
            self.capsule_ui = capsule
        return self.capsule_ui

    def open_timer_from_toolbar(self, anchor, viewer_ref):
        timer = self.components.get(MediaSleepTimer)
        if timer is None:
            return False
        timer[1].open_video_timer(anchor, viewer_ref)
        return True

    def make_video_timer_popup(self, anchor, rows, provider):
        context = anchor.getContext()
        native_popup = jclass("org.telegram.ui.ActionBar.ActionBarPopupWindow")
        native_layout = jclass("org.telegram.ui.ActionBar.ActionBarPopupWindow$ActionBarPopupWindowLayout")
        measure = jclass("android.view.View$MeasureSpec")
        rect = jclass("android.graphics.Rect")
        dp = jclass("org.telegram.messenger.AndroidUtilities").dp
        drawable = jclass("org.telegram.messenger.R$drawable").popup_fixed_alert4
        layout = native_layout(context, drawable, provider, 0)
        layout.setBackgroundColor(MEDIA_POPUP_COLOR)
        layout.updateAnimation = True
        layout.clipChildren = True
        for view, params in rows:
            layout.addView(view, params)
        popup = native_popup(layout, -2, -2)
        popup.setAnimationStyle(0)
        popup.setOutsideTouchable(True)
        popup.setClippingEnabled(True)
        popup.setInputMethodMode(native_popup.INPUT_METHOD_NOT_NEEDED)

        def show():
            if not anchor.isAttachedToWindow():
                return
            frame, coordinates = rect(), jarray(jint)([0, 0])
            anchor.getWindowVisibleDisplayFrame(frame)
            anchor.getLocationOnScreen(coordinates)
            x, y = coordinates
            bounds = (frame.left, frame.top, frame.right, frame.bottom)
            edge, gap = dp(8), dp(6)
            width = min(dp(304), frame.right - frame.left - 2 * edge)
            max_height = frame.bottom - frame.top - 2 * edge
            if min(width, max_height) <= 0:
                return
            layout.measure(measure.makeMeasureSpec(width, measure.EXACTLY),
                           measure.makeMeasureSpec(max_height, measure.AT_MOST))
            height = layout.getMeasuredHeight()
            anchor_width, anchor_height = anchor.getWidth(), anchor.getHeight()
            prefer_below = y + anchor_height // 2 < (frame.top + frame.bottom) // 2
            position = vertical_media_popup(*bounds, x, y, anchor_width, anchor_height,
                                            width, height, gap, edge, prefer_below)
            if position is None:
                if x - frame.left - gap - edge >= width:
                    position = side_popup_offsets(*bounds, x, y, anchor_height, width, height,
                                                  gap, edge, edge, dp(12))
                else:
                    position = vertical_media_popup(*bounds, x, y, anchor_width, anchor_height,
                                                    width, height, gap, edge, prefer_below, constrain=True)
            popup.setFocusable(True)
            if position is not None and show_anchored_media_popup(popup, layout, anchor, position):
                popup.startAnimation(False)

        return popup, show

    def make_timer_capsule(self, *args, **kwargs):
        return self.get_capsule_ui().make_gear_capsule(*args, **kwargs)

    def make_playback_mode_capsule(self, context, selected, select):
        modes, labels = zip(
            (VIDEO_PLAY_LOOP, "循环播放"),
            (VIDEO_PLAY_STOP, "播完停止"),
            (VIDEO_PLAY_CONTINUOUS, "连续播放"),
        )
        positions = (0.0, 0.5, 1.0)

        def apply(final, _, point):
            nonlocal selected
            if final and modes[point] != selected:
                selected = modes[point]
                select(selected)

        return self.get_capsule_ui().make_gear_capsule(
            context, "播放模式", positions, labels, positions[modes.index(selected)], None, apply,
            palette=(WHITE, SLIDER_LABEL, SLIDER_ACTIVE, 0x42FFFFFF, WHITE),
            discrete=True, divider=True, steps=2, centered_fill=True)

    def keep_video_timer(self, viewer):
        timer = self.components.get(MediaSleepTimer)
        if timer is not None:
            timer[1].follow_background_audio(viewer)

    def video_timer_due(self, player):
        timer = self.components.get(MediaSleepTimer)
        return timer is not None and timer[1].reached_deadline_for(player) is not None

    def refresh_sidebar_page(self, viewer):
        entry = self.components.get(VideoSeekbarGestureInsets)
        if entry is not None:
            entry[1].refresh_sidebar_page(viewer)

    def continue_sidebar_page(self, viewer, direction):
        entry = self.components.get(VideoSeekbarGestureInsets)
        if entry is not None:
            entry[1].continue_sidebar_page(viewer, direction)

    def prefetch_thumbnail_edge(self, viewer, index, direction):
        fast = self.components.get(FastViewerPlugin)
        gallery = getattr(fast[1], "gallery", None) if fast is not None else None
        if gallery is not None and gallery.viewer == viewer and fast[1].active(gallery):
            gallery.prefetch(index, direction)
            return True
        return False

    def album_caption_hidden(self, message, chat, group):
        filtering = self.components.get(AyuFilterDisplayFix)
        return filtering is not None and filtering[1].media_hidden(message, chat, group)

    def on_plugin_unload(self):
        self.running = False
        components, self.components = self.components, {}
        try:
            for _, component in reversed(tuple(components.values())):
                component.on_plugin_unload()
        finally:
            declared_methods_by_name.cache_clear()
'''


def localize(source, catalog):
    """Route plugin UI literals through the shared catalog while preserving SDK metadata."""
    lines = source.splitlines(keepends=True)
    edits = []
    fstrings = []
    cjk = re.compile(r"[\u3400-\u9fff]")
    used = set()
    for token in tokenize.generate_tokens(StringIO(source).readline):
        kind, value, start, end, line = token
        if kind == tokenize.FSTRING_START:
            fstrings.append(value)
        elif kind == tokenize.FSTRING_END:
            fstrings.pop()
        elif kind in (tokenize.STRING, tokenize.FSTRING_MIDDLE) and cjk.search(value):
            if line.lstrip().startswith(("__name__ =", "__description__ =")) or "# bilingual" in line:
                continue
            if start[0] != end[0]:
                raise ValueError(f"Multiline translation at line {start[0]}")
            key = value if kind == tokenize.FSTRING_MIDDLE else ast.literal_eval(value)
            if key not in catalog:
                raise ValueError(f"Missing English translation for {key!r} at line {start[0]}")
            used.add(key)
            if kind == tokenize.FSTRING_MIDDLE:
                quote = "'" if fstrings[-1].endswith('"') else '"'
                if quote in key or "\\" in key:
                    raise ValueError(f"Unsupported translated f-string segment: {key!r}")
                replacement = "{tr(" + quote + key + quote + ")}"
            else:
                replacement = "tr(" + value + ")"
            edits.append((start[0] - 1, start[1], end[1], replacement))
    if catalog.keys() - used:
        raise ValueError(f"Unused translations: {sorted(catalog.keys() - used)}")
    for index, start, end, value in reversed(edits):
        lines[index] = lines[index][:start] + value + lines[index][end:]
    english = json.dumps(catalog, ensure_ascii=False, indent=4)
    return "".join(lines).replace("ENGLISH_STRINGS = {}", "ENGLISH_STRINGS = " + english, 1)


parts = [
    header.strip(),
    component("video_seekbar_gesture_insets.plugin"),
    component("media_sleep_timer.plugin", {"VIDEO_TIMER_CONTROL_TAG", "WHITE", "resolve_method"}),
    component("system_video_pip.plugin", {"field", "method", "STATE_ENDED"}),
    component("tgfastviewer_nagramxf.plugin", {"declared_method"}),
    component("ayufilter_display_fix.plugin", {"field", "method"}),
    component("chat_attachments.py"),
    wrapper.strip(),
]
license_text = (plugins / "COPYING").read_text(encoding="utf-8").splitlines()
parts.append("\n".join("# " + line if line else "#" for line in license_text))
source = "\n\n\n".join(parts) + "\n"
catalog = json.loads((plugins / "i18n" / "en.json").read_text(encoding="utf-8"))
source = localize(source, catalog)
filename = plugins / "nagramxf_media_suite.plugin"
compile(source, str(filename), "exec")
ast.parse(source, filename=str(filename), feature_version=(3, 11))
filename.write_text(source, encoding="utf-8", newline="\n")
print(f"Built {filename} ({len(source.encode('utf-8'))} bytes)")
