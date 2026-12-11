# NagramXF Enhancements

**English** · [简体中文](README.zh-CN.md)

A plugin for faster media browsing, better AyuGram filter integration, more playback controls, and per-topic notification fixes in NagramXF.

**[Download a public release](https://github.com/ztszts777/nagramxf-enhancements/releases/latest/download/nagramxf_media_suite.plugin)** · [Documentation site](https://ztszts777.github.io/nagramxf-enhancements/) · [Release notes](https://github.com/ztszts777/nagramxf-enhancements/releases/latest) · [Version history (简体中文)](CHANGELOG.md) · [Report an issue](https://github.com/ztszts777/nagramxf-enhancements/issues)

## Install or update

1. In NagramXF, open **N Settings → Plugins** and enable the plugin engine.
2. Use the attached `.plugin` file or download a compatible release. Tap **+** in the Plugins screen, and import the file. Enable **NagramXF Enhancements**.
3. If you already use the suite, choose **Update** when importing to keep your settings. Disable overlapping standalone plugins, including **Forum Topic Notifications**.

v1.9.1 requires **NagramXF 13.4.4 or newer** with the plugin engine. APK interfaces were checked against **13.4.4.1257** (`d13c0a3`, arm64). [NagramXF 13.4.4](https://github.com/Keeperorowner/NagramXF/releases/tag/1257) · [v1.8.19 for NagramXF 13.2.2](https://github.com/ztszts777/nagramxf-enhancements/releases/tag/v1.8.19)

## Features

| Area | Features |
| --- | --- |
| Chats and files | AyuGram filter integration, filtered chat previews and read state, bookmarks and duplicate prevention, three-line filenames, K-to-W counts, glass tabs, folder restoration, and cache-limit checks. |
| Notifications | Per-topic pop-up settings and priority, rounded pop-up cards, and links to the notifying message. |
| Media browsing | TGFastViewer preloading, intact albums, resizable thumbnail strips, shared media preloading, grid video previews, and viewer and chat return positions. |
| Photo and video viewer | Portrait and landscape layouts, expandable captions, fullscreen and rotation, double-tap controls, hold speed, pinch to zoom, and brightness and volume gestures. |
| Playback and controls | Video speed, quality and playback modes, two-row music toolbar, sleep timer, background video audio, Android picture-in-picture, and system media controls. |

Settings are grouped by feature. English and Simplified Chinese share one package, and upgrades keep saved preferences. [Settings and defaults](docs/features.md)

## Changes since the last public release

v1.9.1 merges Forum Topic Notifications into the suite and restores viewer controls, the sleep timer, picture-in-picture, and background video audio on NagramXF 13.4.4. New forum messages refresh Android notifications even when the group already has unread messages. [Changes since v1.8.19](docs/changelog.md#v191)

## Troubleshooting

- **Plugins menu missing** — Check that your NagramXF build includes the plugin engine and that the engine is enabled.
- **Picture-in-picture unavailable** — Allow picture-in-picture for NagramXF in Android settings and enable **System picture-in-picture** in the plugin.
- **Duplicate controls** — Disable any standalone plugin that provides the same feature.
- **Something else** — Include your NagramXF build, Android version, plugin version, affected settings, and steps to reproduce. [Report an issue](https://github.com/ztszts777/nagramxf-enhancements/issues)

## Source and license

The release asset is a readable Python `.plugin` file. The suite is generated from [the component sources](plugins/) and [the English translation catalog](plugins/i18n/en.json). Run `python tools/build_media_suite.py` from the repository root to rebuild `plugins/nagramxf_media_suite.plugin`.

The suite is licensed under [GNU GPLv3](LICENSE) (`GPL-3.0-only`). TGFastViewer was created by **dunxuan**. The suite includes the original copyright and [full MIT notice](LICENSES/TGFastViewer-MIT.txt). The standalone [v1.0.1 adaptation](https://github.com/ztszts777/nagramxf-enhancements/releases/tag/v1.0.1) remains MIT-licensed. [Upstream TGFastViewer](https://github.com/dunxuan/tgfastviewer)
