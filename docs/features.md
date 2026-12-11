# Features

This inventory describes v1.9.1. Switches are in **NagramXF Enhancements** settings. Player-menu options and automatic behavior are listed here as well.

## Forum topic notifications {#forum-notifications}

**Notifications → Forum topic notifications** is on by default.

- Pop-ups follow each forum topic’s custom setting. A topic with no override inherits the native defaults.
- Notification priority is stored for the selected topic. Tapping a pop-up opens its topic and locates the message when available.
- New forum messages refresh Android notifications even if the forum is already unread.
- Pop-up cards use rounded corners and a dimmed backdrop. Android still controls notification sounds and vibration.

## Media browsing {#media-browsing}

| Feature | How it works |
| --- | --- |
| Preload nearby media | Opening a photo or video prioritizes nearby items. The viewer loads another page as you approach an edge and keeps grouped albums together. |
| Media thumbnails | The viewer strip crosses message boundaries and includes single-item posts. Dividers separate message groups and chats. Tap the handle to toggle it, drag it to resize it, and tap a thumbnail to switch items. Fast scrolling preloads ahead in the direction of travel. |
| Thumbnail preferences | The strip starts collapsed and remembers its state per chat. You can start it expanded, share one state across chats, or put it on the right in narrow portrait windows. Landscape and wide layouts use a side strip. Portrait and landscape widths are saved separately, as is the bottom strip height. |
| Open shared media from the viewer | Use the video toolbar’s media-grid button or choose **Show all media** in the overflow menu. When possible, the grid centers the current item and marks it with an eye. Near an edge, it scrolls as far as the list allows. |
| Live video preview in shared media | An eligible video that was playing can continue in its grid thumbnail. The preview retains the video’s aspect ratio and stops when the thumbnail leaves the visible area. |
| Return to the viewer or chat | Back from shared media attempts to reopen the same item and restore video progress, speed, and play or pause state. Leaving the viewer attempts to restore the chat’s message position, including after playback changes screen orientation. |
| Preload shared media | Enabled by default. The plugin uses the client’s next-page request before reaching the end of loaded media. |
| Deleted media with missing files | Shared media and the thumbnail strip skip deleted entries when their local media is missing. Deleted entries with a local copy and ordinary undownloaded media remain available. This runs automatically. |

## AyuGram filters {#ayugram-filters}

**AyuGram filter enhancements** uses each chat’s active rules and exclusions for chat-list previews, date headers, pinned messages, shared media and files, and swiping through media in the fullscreen viewer.

- A date header is hidden when every message under it is filtered out. Pinned-message navigation skips filtered entries.
- The chat list tries to use the latest visible message as its preview. The plugin warms known chat previews in batches and retains a visible preview when it has already found one.
- If NagramXF has loaded the newest message and it is filtered out, jumping to the latest position can still use the native read flow.

## Bookmarks and duplicate prevention {#bookmarks}

Turn **Bookmark enhancements** on or off under **Chats and lists**. Turning it off keeps your saved items and native bookmark actions.

| Feature | How it works |
| --- | --- |
| Viewer bookmarks | Tap the bookmark in the photo or video header to save or remove an item. For an album, choose the current item or the whole group. When all items have native bookmarks, tapping removes the group. When only the current item was bookmarked, it removes that item. |
| Chat message bookmarks | Eligible messages show a bookmark above the native forward button. An album shares one button. Tap to save missing items or remove the whole group if it is already saved. The side button stays out of your own Saved Messages chat. |
| Saved status and duplicates | A white outline indicates an unsaved item. A filled yellow bookmark indicates a saved item. The plugin recognizes native bookmarks and matching entries in Saved Messages. Supported native save actions warn about duplicates and offer to jump to the existing entry. |
| Find a saved item and return | Hold a bookmark in the viewer or chat to open the collection and locate an existing entry. After opening the collection from the viewer, system Back can restore that media and attempt to restore video progress and playback state. |

## Chat interface and files {#chat-controls}

| Feature | How it works |
| --- | --- |
| Three-line filenames | Enable **Three-line filenames** for chat attachments and file lists. Long names are shortened in the middle to preserve both ends, including extensions or APK architecture suffixes. Icons center on multiline filenames, and spacing between files follows the native layout. |
| Glass chat tab bar | **Glass chat tab bar** makes the chat list’s bottom tabs and search button more compact. It adjusts the native blur and glass styling where the client supports it. |
| Return to the original chat folder | Enabled by default. Back from a chat attempts to restore the custom chat folder it was opened from. |
| Cache limit checks | Enabled by default. With a finite limit, the plugin schedules a native cache check after startup, after lowering the limit, or after downloads when a check is due. NagramXF retains control over which files are kept. |

### K-to-W number formatting {#number-formatting}

**Show full numbers** under **Chats and lists** shares the native preference in NagramXF General settings. When off, counts the client would abbreviate use units of ten thousand and one hundred million. Counts below ten thousand appear in full. When on, the client shows full numbers.

| Native abbreviation | Plugin display |
| --- | --- |
| `9.8K` | `9800` |
| `48K` | `4.8W` |
| `190M` | `1.9亿` |

## Photo and video viewer {#viewer}

- **Photo viewer layout** controls top captions, shading, and shared media positioning. The video layout also uses top captions and can share them across an album. Use the arrow below a long caption to expand or collapse it. Collapsed captions show up to four complete lines and skip trailing blank lines. The header shows the chat title and time.
- **Video viewer layout** rearranges the playback buttons, time, and scrubber. It also controls video settings and shared media positioning. Narrow portrait windows use separate rows, while landscape and large windows use a compact layout. When controls are hidden, supported players retain a thin progress line near the bottom.
- **Video settings** uses a capsule speed slider with the client’s range, 0.1× steps, and snapping at presets. When multiple qualities are available, choose a quality or automatic selection. A single available quality appears as text. Menus open in a direction that fits the window and anchor button.
- **Fullscreen and Show in chat** share a video button. It switches orientation when the current direction and the video’s aspect ratio differ. When they match, it can return to the source message. Shared media has its own entry.

### Playback and zoom gestures {#gestures}

| Setting | Gesture or behavior |
| --- | --- |
| Double-tap to play or pause | Double-tap the center of a video. |
| Double-tap to seek | Double-tap the left or right edge. The interval and displayed feedback follow NagramXF’s native seek setting. |
| Hold to speed up | Press and hold the video or an empty part of the viewer. Release to restore speed. The default is 2.5×, with 1.5×, 2×, 2.5×, 3×, 4×, and custom choices. |
| Pinch to zoom | Pinch to zoom and drag to pan. Tap reset after zooming in. |
| Swipe on the left for brightness | Swipe vertically on the left to change brightness. |
| Swipe on the right for volume | Swipe vertically on the right to change media volume. |

Brightness and volume show a level indicator during the swipe. The adjusted levels carry across items in the viewer and reset when you leave.

### Fullscreen and rotation {#viewer-orientation}

| Setting | Gesture or behavior |
| --- | --- |
| Swipe in the center for fullscreen | Swipe down on a wide video in a narrow window to enter fullscreen. Swipe up in fullscreen to leave. |
| Rotate on open | Uses the aspect ratio when opening a video. Photos open in the current device orientation. |
| Rotate when switching media | Rechecks orientation when swiping to another photo or video. Off by default. |
| Lock orientation to the media aspect ratio | Locks to the matching axis when you turn the device to it. Both directions on that axis are available. |

### Video brightness and volume haptics {#video-adjustment-haptics}

Set the interval, strength, and rate limit for brightness and volume ticks. Defaults are one tick per 1% change, 60% strength, and up to 30 ticks per second. Double-tap, hold-to-speed-up, and speed stops use system haptic feedback.

## Video, music, and media controls {#video-and-music}

| Feature | How it works |
| --- | --- |
| Video playback mode choices | Enable the switch to choose **Loop**, **Stop after this**, or **Continuous play** in the gear menu. Only one mode can be active. Continuous play skips non-video items and continues to the next available video in the same chat, both in the viewer and when listening in the background. |
| Listen in background | Turn on the headphone switch in the gear menu. The choice is remembered per chat. Use the in-app top playback bar or Android media controls after leaving the viewer. Enabling it also suppresses automatic picture-in-picture when you go to the home screen. Paused video stays paused, and tapping the playback bar can return you to the video. |
| System picture-in-picture | Enter Android picture-in-picture from the video menu after granting permission. Play, pause, and 15-second skips are available. Docking or undocking the floating window preserves playback state. Viewer controls hide as the Home gesture starts shrinking the video and restore when the window expands. |
| System controls for video | The separate switch enables Android media controls for video, including play, pause, and 15-second skips. Where available, the caption supplies the title, the chat name supplies the artist, and the card shows artwork. Videos without their own caption can use the album caption. |
| Music player layout | The two-row toolbar includes playback, track navigation, seeking, speed, and **Show in chat**. The clock appears when the sleep timer is enabled. The top mini player also keeps a speed control. |
| Hide Add to Profile | A separate switch hides **Add to Profile** in the full music player. |
| Sleep timer | Tap the clock in the video or music player. Choose 15, 30, 45, 60, 90, or 120 minutes, or enter 1–1440 minutes. Stop at the deadline or let the current item finish. The active clock is highlighted and shows the remaining time. Reopen it to change or cancel the timer. The next timer remembers the last duration and finish option. |

## Settings and defaults {#defaults}

The settings page has **28 plugin switches** and a **Show full numbers** control that shares the preference in NagramXF General settings.

| Section | Controls |
| --- | --- |
| Chats and lists | AyuGram filter enhancements, bookmark enhancements, three-line filenames, glass chat tab bar, chat-folder return, cache limit checks, and Show full numbers. |
| Media browsing | Preload nearby media, media thumbnails, and preload shared media. Choose the thumbnail strip's initial state, memory scope, and portrait position. |
| Photo and video viewer · Layout and shortcuts | Video viewer layout and photo viewer layout. |
| Photo and video viewer · Playback and zoom gestures | Double-tap to play or pause, double-tap to seek, hold to speed up, pinch to zoom, and brightness and volume swipes. Choose a preset or custom hold speed. |
| Photo and video viewer · Fullscreen and rotation | Swipe in the center for fullscreen, rotate on open, rotate when switching media, and lock orientation to the media aspect ratio. |
| Photo and video viewer · Video brightness and volume haptics | Vibration strength, rate limit, and interval. |
| Music player | Music player layout and Hide Add to Profile. |
| Playback modes and timer | Video playback mode choices and sleep timer. Choose the active mode and timer duration in the player. |
| Background video and system controls | Listen in background, system picture-in-picture, and system controls for video. Background listening is remembered per chat. |

- **Fresh installs** leave Three-line filenames and Rotate when switching media off. Phones enable Rotate on open and Lock orientation to the media aspect ratio by default. Tablets start with both off. The other feature switches default to on. Playback mode, background audio, and the sleep timer are selected through their own controls.
- **Language and saved settings** follow Android by default, with manual English and Simplified Chinese choices. Toggling a switch keeps the settings page in place. Import an update to keep saved plugin preferences. **Project links** at the bottom opens the repository, this guide in your selected language, or the author’s GitHub profile.
