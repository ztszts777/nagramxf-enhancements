# SPDX-License-Identifier: GPL-3.0-only
"""Keep attachment labels readable using the host's text layout and cache worker."""


class AttachmentNames(BasePlugin):
    def on_plugin_load(self):
        self.hooks = []
        self.rows = jclass("java.util.WeakHashMap")()
        self.measured_rows = jclass("java.util.WeakHashMap")()
        self.filename_cache = OrderedDict()
        sdk = int(jclass("android.os.Build$VERSION").SDK_INT)
        self.paint_snapshot = jclass("android.graphics.Paint") if sdk >= 28 else None
        self.previous_rows = []
        self.measuring = False
        self.filename_centers = jclass("java.util.WeakHashMap")()
        self.file_touch_offsets = []
        self.integer = jclass("java.lang.Integer")
        self.arguments = jarray(jclass("java.lang.Object"))
        self.layout_builder = jclass("android.text.StaticLayout$Builder")
        self.layout_direction = jclass("android.text.Layout$Alignment").ALIGN_NORMAL
        self.text_builder = jclass("android.text.SpannableStringBuilder")
        self.text_utils = jclass("android.text.TextUtils")
        self.dp = jclass("org.telegram.messenger.AndroidUtilities").dp
        self.files = jclass("org.telegram.messenger.FileLoader")
        self.doc_paint = jclass("org.telegram.ui.ActionBar.Theme")
        self.row_type = jclass("org.telegram.ui.Cells.SharedDocumentCell").getClass()
        self.row_label = field(self.row_type, "nameTextView")
        self.row_kind = field(self.row_type, "viewType")
        self.row_icon = field(self.row_type, "placeholderImageView")
        self.row_icon_overlays = tuple(field(self.row_type, name) for name in ("extTextView", "checkBox"))
        self.measure_row = method(self.row_type, "onMeasure", 2)
        self.set_size = method(jclass("android.view.View").getClass(), "setMeasuredDimension", 2)
        self.weak = jclass("java.lang.ref.WeakReference")
        cell = jclass("org.telegram.ui.Cells.ChatMessageCell").getClass()
        self.bubble_kind = field(cell, "documentAttachType")
        self.bubble_layout = field(cell, "docTitleLayout")
        self.bubble_offset = field(cell, "docTitleOffsetX")
        self.bubble_menu = method(cell, "shouldDrawMenuDrawable", 0)
        self.file_button_y = field(cell, "buttonY")
        message = jclass("org.telegram.messenger.MessageObject")
        self.file_type = message.TYPE_FILE
        self.hooks.append(self.hook_method(method(cell, "createDocumentLayout", 2), after=self.update_bubble))
        self.hooks.append(self.hook_method(method(cell, "setMessageContent", 6), after=self.layout_file_content))
        self.hooks.append(self.hook_method(method(cell, "onLayout", 5), after=self.place_file_button))
        self.hooks.append(self.hook_method(method(cell, "drawRadialProgress", 1), before=self.place_file_button))
        self.hooks.append(self.hook_method(method(cell, "checkPhotoImageMotionEvent", 1),
                                           before=self.offset_file_button_touch, after=self.restore_file_button_touch))
        self.hooks.append(self.hook_method(method(self.row_type, "setDocument", 2),
                                           before=self.reset_row, after=self.bind_row))
        self.hooks.append(self.hook_method(self.measure_row, after=self.update_row))
        self.hooks.append(self.hook_method(method(self.row_type, "onLayout", 5), after=self.align_row_icon))

    def original_filename(self, message):
        if message is None:
            return ""
        document = message.getDocument()
        return str(self.files.getDocumentFileName(document) or "") if document is not None else ""

    def native_layout(self, title, paint, width, include_pad):
        return (self.layout_builder.obtain(title, 0, title.length(), paint, width)
                .setAlignment(self.layout_direction).setIncludePad(include_pad).build())

    def fit(self, title, paint, width, include_pad):
        full = self.native_layout(title, paint, width, include_pad)
        if full.getLineCount() <= 3:
            return title, full
        name = str(title)
        breaker = jclass("android.icu.text.BreakIterator").getCharacterInstance()
        breaker.setText(name)
        points = [0]
        while (boundary := breaker.next()) != -1:
            points.append(boundary)
        total = len(points) - 1

        def candidate(prefix, suffix):
            value = self.text_builder()
            if prefix:
                value.append(title, 0, points[prefix])
            value.append("…")
            if suffix:
                value.append(title, points[total - suffix], points[-1])
            return value, self.native_layout(value, paint, width, include_pad)

        def can_display(prefix, suffix):
            return candidate(prefix, suffix)[1].getLineCount() <= 3

        def max_fit(high, predicate):
            low = 0
            while low < high:
                middle = (low + high + 1) // 2
                if predicate(middle):
                    low = middle
                else:
                    high = middle - 1
            return low

        # Keep the architecture and extension together when they fit.
        architecture = re.search(r"(?i)(?:arm64|arm32|armeabi|aarch64|x86|universal).*$", name)
        extension = name.rfind(".")
        tail_start = architecture.start() if architecture else (extension if extension >= 0 else len(name))
        tail_length = len(name[tail_start:].encode("utf-16-le")) // 2
        wanted_suffix = total - bisect_right(points, points[-1] - tail_length) + 1
        preferred = max(1, min(total - 1, wanted_suffix))
        if can_display(1, preferred):
            suffix = preferred
        else:
            suffix = max_fit(preferred, lambda count: can_display(1, count))
        prefix = max_fit(total - suffix - 1, lambda count: can_display(count, suffix))
        if not prefix and not suffix:
            prefix = max_fit(total - 1, lambda count: can_display(count, 0))
        return candidate(prefix, suffix)

    def fit_cached(self, title, paint, width, include_pad):
        if self.paint_snapshot is None:
            return self.fit(title, paint, width, include_pad)
        key = str(title), width, include_pad
        cached = self.filename_cache.get(key)
        if cached is not None and paint.equalsForTextMeasurement(cached[0]):
            self.filename_cache.move_to_end(key)
            adjusted = cached[1]
            return adjusted, self.native_layout(adjusted, paint, width, include_pad)

        adjusted, layout = self.fit(title, paint, width, include_pad)
        if adjusted is title:
            self.filename_cache.pop(key, None)
        else:
            self.filename_cache[key] = self.paint_snapshot(paint), adjusted
            self.filename_cache.move_to_end(key)
            if len(self.filename_cache) > 96:
                self.filename_cache.popitem(last=False)
        return adjusted, layout

    def update_bubble(self, param):
        cell = param.thisObject
        if self.bubble_kind.getInt(cell) != 1:
            return
        original = self.bubble_layout.get(cell)
        message = param.args[1]
        name = self.original_filename(message)
        if original is None or not name or original.getWidth() <= 0:
            return
        title = self.text_builder(name)
        width = original.getWidth()
        if self.grouped_file(cell, message) and not cell.drawPhotoImage:
            if not self.bubble_menu.invoke(cell, self.arguments([])):
                # The native title begins at the download button's x + 53 dp.
                # Keep its leading space and a right inset inside the existing bubble.
                room = cell.getBackgroundDrawableRight() - cell.getBackgroundDrawableLeft() - self.dp(20 + 53 + 10)
                width = max(width, room)
        _, layout = self.fit_cached(title, self.doc_paint.chat_docNamePaint, width, False)
        width = min(layout.getWidth(), max(math.ceil(layout.getLineWidth(line)) for line in range(layout.getLineCount())))
        offset = max(math.ceil(-layout.getLineLeft(line)) for line in range(layout.getLineCount()))
        self.bubble_layout.set(cell, layout)
        self.bubble_offset.setInt(cell, offset)
        param.setResult(self.integer(width))

    def grouped_file(self, cell, message):
        if message is None or message.type != self.file_type:
            return False
        group = cell.getCurrentMessagesGroup()
        return group is not None and group.isDocuments and cell.getCurrentPosition() is not None

    def layout_file_content(self, param):
        cell, message = param.thisObject, param.args[0]
        self.filename_centers.remove(cell)
        if message is None or message.type != self.file_type or self.bubble_kind.getInt(cell) != 1 or cell.drawPhotoImage:
            return
        title = self.bubble_layout.get(cell)
        if title is not None and title.getLineCount() > 1:
            center = self.dp(4) + self.filename_center_y(title)
            self.filename_centers.put(cell, self.integer(round(center)))

    @staticmethod
    def filename_center_y(layout):
        return (layout.getLineTop(0) + layout.getLineBottom(layout.getLineCount() - 1)) / 2

    def place_file_button(self, param):
        self.position_file_button(param.thisObject)

    def position_file_button(self, cell):
        center = self.filename_centers.get(cell)
        if center is not None:
            rect = cell.getRadialProgress().getProgressRect()
            top = self.file_button_y.getInt(cell)
            if not cell.isCheckBoxVisible():
                top += int(center) - rect.height() / 2
            if rect.top != top:
                rect.offsetTo(rect.left, float(top))
            return round(top)

    def offset_file_button_touch(self, param):
        cell = param.thisObject
        top = None
        if int(param.args[0].getActionMasked()) == 0 and not cell.isCheckBoxVisible():
            top = self.position_file_button(cell)
        previous = self.file_button_y.getInt(cell) if top is not None else None
        self.file_touch_offsets.append(previous)
        if previous is not None:
            self.file_button_y.setInt(cell, top)

    def restore_file_button_touch(self, param):
        previous = self.file_touch_offsets.pop()
        if previous is not None:
            self.file_button_y.setInt(param.thisObject, previous)

    def reset_row(self, param):
        label = self.row_label.get(param.thisObject)
        self.measured_rows.remove(label)
        if self.rows.remove(label) is not None:
            self.restore_native_lines(param.thisObject, label)

    def restore_native_lines(self, row, label):
        if self.row_kind.getInt(row) == 2:
            label.setMaxLines(2)
        else:
            label.setSingleLine(True)
            label.setMaxLines(1)

    def bind_row(self, param):
        row = param.thisObject
        kind = self.row_kind.getInt(row)
        if kind not in (0, 2):
            return
        name = self.original_filename(param.args[0])
        label = self.row_label.get(row)
        if name and str(label.getText()) == name:
            self.rows.put(label, label.getText())
            if kind == 0:
                label.setSingleLine(False)
            label.setMaxLines(3)
            self.previous_rows = [ref for ref in self.previous_rows if ref.get() not in (None, row)]
            self.previous_rows.append(self.weak(row))

    def update_row(self, param):
        if self.measuring:
            return
        row = param.thisObject
        label = self.row_label.get(row)
        title = self.rows.get(label)
        if title is None:
            return
        width = label.getMeasuredWidth() - label.getCompoundPaddingLeft() - label.getCompoundPaddingRight()
        if width <= 0:
            return
        paint = label.getPaint()
        metrics = f"{width}:{paint.getTextSize()}:{paint.getTextScaleX()}:{label.getLetterSpacing()}"
        if metrics != self.measured_rows.get(label):
            adjusted, _ = self.fit_cached(self.text_builder(title), paint, width, label.getIncludeFontPadding())
            if not self.text_utils.equals(label.getText(), adjusted):
                self.measuring = True
                try:
                    label.setText(adjusted)
                    self.measure_row.invoke(row, self.arguments([self.integer(int(value)) for value in param.args]))
                finally:
                    self.measuring = False
            self.measured_rows.put(label, metrics)
        if self.row_kind.getInt(row) == 0 and label.getLineCount() > 1:
            # SharedDocumentCell moves the metadata by this same amount in onLayout.
            extra = label.getMeasuredHeight() - self.dp(22)
            if extra > 0:
                self.set_size.invoke(row, self.arguments([
                    self.integer(row.getMeasuredWidth()), self.integer(row.getMeasuredHeight() + extra)]))

    def align_row_icon(self, param):
        row = param.thisObject
        label = self.row_label.get(row)
        if self.rows.get(label) is None or label.getLineCount() < 2:
            return
        layout = label.getLayout()
        if layout is None:
            return
        parent = label.getParent()
        title_top = label.getTop() + (parent.getTop() if parent != row else 0)
        center = title_top + label.getTotalPaddingTop() - label.getScrollY() + self.filename_center_y(layout)
        icon = self.row_icon.get(row)
        offset = round(center - (icon.getTop() + icon.getBottom()) / 2)
        if offset:
            for view in (icon, row.getImageView(), *(part.get(row) for part in self.row_icon_overlays)):
                view.offsetTopAndBottom(offset)

    def on_plugin_unload(self):
        for hook in self.hooks:
            self.unhook_method(hook)
        for reference in self.previous_rows:
            row = reference.get()
            if row is not None:
                label = self.row_label.get(row)
                original = self.rows.remove(label)
                if original is not None:
                    label.setText(original)
                    self.restore_native_lines(row, label)
                    row.requestLayout()
        self.previous_rows.clear()
        self.filename_cache.clear()


class CacheLimitSchedule(BasePlugin):
    COOLDOWN_SECONDS = 30 * 60
    START_DELAY_MS = 30_000
    BATCH_DELAY_MS = 15_000
    UNLIMITED = 2**31 - 1

    def on_plugin_load(self):
        config = jclass("org.telegram.messenger.SharedConfig")
        self.preferences = config.getPreferences()
        self.last_check = field(config.getClass(), "lastKeepMediaCheckTime")
        self.cleaner = jclass("org.telegram.messenger.AutoDeleteMediaTask")
        self.clock = jclass("java.lang.System")
        self.active = True
        self.pending = False
        self.limit_changed = False
        self.last_limit = self.preferences.getInt("cache_limit", self.UNLIMITED)
        loader = jclass("org.telegram.messenger.ImageLoader").getClass()
        self.hook = self.hook_method(method(loader, "fileDidLoaded", 3), after=self.after_download)

        component = self
        listener_type = jclass("android.content.SharedPreferences$OnSharedPreferenceChangeListener")

        class LimitListener(dynamic_proxy(listener_type)):
            def onSharedPreferenceChanged(self, _preferences, key):
                if key == "cache_limit":
                    limit = component.preferences.getInt("cache_limit", component.UNLIMITED)
                    component.limit_changed |= limit < component.last_limit
                    component.last_limit = limit
                    component.schedule(component.BATCH_DELAY_MS)

        self.listener = LimitListener()
        self.preferences.registerOnSharedPreferenceChangeListener(self.listener)
        self.schedule(self.START_DELAY_MS)

    def after_download(self, _):
        if self.last_limit != self.UNLIMITED and not self.pending and self.due():
            self.schedule(self.BATCH_DELAY_MS)

    def due(self):
        now = self.clock.currentTimeMillis() // 1000
        return abs(now - self.last_check.getInt(None)) >= self.COOLDOWN_SECONDS

    def schedule(self, delay):
        if self.pending or self.last_limit == self.UNLIMITED:
            return
        self.pending = True
        run_on_ui_thread(self.check, delay)

    def check(self):
        self.pending = False
        if self.active and self.last_limit != self.UNLIMITED and (self.limit_changed or self.due()):
            self.limit_changed = False
            # Native worker owns file selection, locks, retention and the background queue.
            self.last_check.setInt(None, 0)
            self.cleaner.run()

    def on_plugin_unload(self):
        self.active = False
        if hasattr(self, "hook"):
            self.unhook_method(self.hook)
        if hasattr(self, "listener"):
            self.preferences.unregisterOnSharedPreferenceChangeListener(self.listener)
