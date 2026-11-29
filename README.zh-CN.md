# NagramXF 增强

[English](README.md) · **简体中文**

在 NagramXF 中更快地浏览聊天媒体、补齐 AyuGram 过滤后的显示，并调整照片、视频和音乐播放器。安装一个 `.plugin` 即可使用，功能可以按需开关。

**[下载公开版](https://github.com/ztszts777/nagramxf-enhancements/releases/latest/download/nagramxf_media_suite.plugin)** · [文档站](https://ztszts777.github.io/nagramxf-enhancements/zh-cn/) · [发布说明](https://github.com/ztszts777/nagramxf-enhancements/releases/latest) · [版本记录](CHANGELOG.md) · [反馈问题](https://github.com/ztszts777/nagramxf-enhancements/issues)

## 安装与升级

1. 在 NagramXF 打开「N-设置 → 插件」，确认插件引擎已启用。
2. 选择随附的 `.plugin` 或下载适配版本，点插件页右上角的「＋」导入，然后启用「NagramXF Enhancements」。
3. 已安装「NagramXF 媒体工具」或「NagramXF 插件合集」时，直接导入新版并选择更新，原有设置可继续使用。如果还装有同功能的旧版独立插件，请先禁用对应的独立插件。

在「NagramXF Enhancements」设置中，照片和视频的界面、手势、旋转及振动集中在「照片与视频查看器」。音乐播放器、播放方式与定时、视频后台与系统播控各有分组。底部「项目链接」会通过系统浏览器打开项目仓库、当前语言的使用文档及作者 GitHub 主页。

## 功能

| 范围 | 功能 |
| --- | --- |
| 聊天与文件 | AyuGram 过滤增强、过滤后的预览和已读更新、收藏与防重复、三行文件名、K 转 W、聊天列表玻璃底栏、恢复聊天文件夹、缓存上限检查。 |
| 媒体浏览 | TG 快点滑、完整相册、可折叠和调整大小的缩略图、媒体库预加载、视频预览与返回定位。 |
| 照片与视频查看器 | 横竖屏布局、可展开说明、全屏与旋转、双击控制、长按倍速、双指缩放及亮度音量手势。 |
| 播放与播控 | 视频倍速、画质与播放模式、音乐双行工具栏、音视频睡眠定时、后台听视频、Android 画中画与系统播控。 |

设置按功能分组，支持中英文切换和升级保留。[设置入口与默认值](docs/zh-cn/features.md)

## 自上一个公开版以来的改动

v1.8.1 相比 v1.7.1 更新了新版 NagramXF 和大屏播放布局、媒体预加载与弹窗。新增可选三行文件名，并补齐收藏、返回文件夹、缓存清理和媒体库预加载的独立开关。聊天收藏按钮与原生转发按钮同尺寸，合并文件消息也能完整点击。[完整更新记录](CHANGELOG.md)

## 兼容性

v1.8.1要求 **NagramXF 13.2.2 或更新版本**及插件引擎。APK 接口核验使用 **13.2.2.1253**（`2e129a7`，`arm64-v8a`）。旧版客户端可继续使用 v1.7.1。[NagramXF 构建源码](https://github.com/Keeperorowner/NagramXF/commit/2e129a7) · [v1.7.1](https://github.com/ztszts777/nagramxf-enhancements/releases/tag/v1.7.1)

## 源码与构建

Release 里的 `.plugin` 是可直接安装和阅读的 Python 文件。维护用源码位于 `plugins/`，下载单个模块进行开发时，可在下表找到对应文件。

| 文件 | 内容 |
| --- | --- |
| [`nagramxf_media_suite.plugin`](plugins/nagramxf_media_suite.plugin) | 合集安装文件，由构建脚本生成。 |
| [`tgfastviewer_nagramxf.plugin`](plugins/tgfastviewer_nagramxf.plugin) | 媒体快速加载、补页与相册分组。 |
| [`ayufilter_display_fix.plugin`](plugins/ayufilter_display_fix.plugin) | AyuGram 过滤显示与未读更新。 |
| [`video_seekbar_gesture_insets.plugin`](plugins/video_seekbar_gesture_insets.plugin) | 照片与视频布局、手势和旋转。 |
| [`media_sleep_timer.plugin`](plugins/media_sleep_timer.plugin) | 睡眠定时、音乐工具栏和资料页按钮。 |
| [`system_video_pip.plugin`](plugins/system_video_pip.plugin) | Android 画中画、系统播控和后台听视频。 |
| [`chat_attachments.py`](plugins/chat_attachments.py) | 三行文件名和缓存上限检查。 |
| [`build_media_suite.py`](tools/build_media_suite.py) | 合集构建、设置、数字简写、玻璃底栏、文件夹恢复和媒体库预取。 |

如需修改合集，从仓库根目录运行以下命令。生成的 `plugins/nagramxf_media_suite.plugin` 可在 NagramXF 中导入测试。

```sh
python tools/build_media_suite.py
```

## 许可证与署名

合集按 GNU GPLv3 发布，许可标识为 `GPL-3.0-only`。 [完整许可证](LICENSE)

TGFastViewer 原作者为 **dunxuan**。合集保留原作者的版权声明和完整 MIT 文本，已按 MIT 发布的独立适配版 `v1.0.1` 继续适用原许可。 [上游项目](https://github.com/dunxuan/tgfastviewer) · [MIT 声明](LICENSES/TGFastViewer-MIT.txt) · [v1.0.1 旧版](https://github.com/ztszts777/nagramxf-enhancements/releases/tag/v1.0.1)
