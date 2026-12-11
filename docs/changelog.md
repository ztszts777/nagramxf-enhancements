# Changelog

This page summarizes major changes. The [full development history](/zh-cn/changelog) includes intermediate versions. Downloadable packages and individual release notes are listed on [GitHub Releases](https://github.com/ztszts777/nagramxf-enhancements/releases).

## v1.9.1 · Forum notifications and NagramXF 13.4.4 {#v191}

Changes since the previous public release, v1.8.19.

- Merge per-topic pop-ups, priority overrides, and message navigation into **Notifications → Forum topic notifications**. The pop-ups use rounded cards with a translucent backdrop.
- Refresh Android notifications for newly accepted forum messages even when the group already has unread messages. Sound, vibration, and banners follow the existing notification settings.
- Update viewer and playback hooks for NagramXF 13.4.4. This restores viewer controls, the sleep timer, Android picture-in-picture, background video audio, and system media controls on build 1257.

Requires NagramXF 13.4.4 or newer with the plugin engine. Automated regression tests and APK interface checks passed for build 1257 (`d13c0a3`, arm64). Live incoming-message delivery is pending verification. [NagramXF 13.4.4](https://github.com/Keeperorowner/NagramXF/releases/tag/1257)

## v1.8.19 · Picture-in-picture and media loading {#v1819}

Changes since v1.8.1.

- Hide viewer controls and menus when the system starts shrinking the video. Reuse the video surface between fullscreen and PiP to reduce flicker.
- Fix the crop when expanding PiP on a landscape tablet. Keep the chat at its original position on leaving the viewer after a PiP round trip.
- Respect NagramXF's **Auto-pause video** setting in Recents.
- Restore adjacent-media preloading and resume shared-media preloading after temporary errors.
- Show ztszts777 as the suite's author in the plugin list. The source retains TGFastViewer's original attribution and MIT notice.

Requires NagramXF 13.2.2 or newer with the plugin engine. APK interfaces were checked against build 1253. [Install or update](/installation#install) · [GitHub Release](https://github.com/ztszts777/nagramxf-enhancements/releases/tag/v1.8.19)

### Development builds between v1.8.1 and v1.8.19

#### v1.8.18 · Picture-in-picture crop timing {#v1818}

- Refresh the expand crop once Android reports the small window's position.

#### v1.8.17 · Picture-in-picture expansion and chat position {#v1817}

- Use the video bounds for the system expand animation so a portrait video opens without squeezing the landscape window's black bars into the small window.
- Skip the native 1 ms refresh seek when the video surface is reused, reducing black flashes during rapid picture-in-picture cycles.
- Restore the tablet's chat scroll position after expanding picture-in-picture. If playback moved to another message, return to that message.

#### v1.8.16 · Continuous picture-in-picture video handoff {#v1816}

- Transfer the original video surface using NagramXF's native path. Hide controls when shrinking starts and hand off playback when the system finishes shrinking the window.

#### v1.8.15 · Keep the video frame through the picture-in-picture handoff {#v1815}

- Prepare the transition frame before the old video surface is released and keep it until the first picture-in-picture frame is committed.

#### v1.8.14 · Cover the picture-in-picture handoff {#v1814}

- Show the last video frame during handoff until the picture-in-picture view draws a new frame. Keep the original control timing.

#### v1.8.13 · Restore picture-in-picture control timing {#v1813}

- Restore the video rendering and picture-in-picture path from 1.8.10 so the controls hide when the system animation starts.

#### v1.8.12 · Video surface reuse in picture-in-picture {#v1812}

- With system picture-in-picture enabled, use the native TextureView path to carry the same video surface between full-screen and picture-in-picture playback.

#### v1.8.11 · Picture-in-picture final-frame handoff {#v1811}

- Keep the last frame in the old window until the picture-in-picture view has drawn its first video frame.

#### v1.8.10 · Picture-in-picture first-frame handoff {#v1810}

- Hide the controls at the start of the system animation without toggling the status bar. Keep the original video surface attached during the shrink and restore the controls as soon as the native player window returns.

#### v1.8.9 · Video playback in Recents {#v189}

- Video audio keeps playing in Recents when NagramXF's native auto-pause setting is off.

#### v1.8.8 · Automatic picture-in-picture animation {#v188}

- Restore the full-screen shrink animation on a quick Home swipe. Keep the player controls visible in Recents. Hide them when Android confirms picture-in-picture entry and restore them when the player returns.

#### v1.8.7 · Picture-in-picture handoff on a quick Home swipe {#v187}

- When the system requests picture-in-picture for a full-screen video, dismiss the menus and hide the playback controls before opening the system window. Restore the previous controls on return.

#### v1.8.6 · Picture-in-picture control timing {#v186}

- Use the window-focus event to hide menus, captions, and playback controls at the start of the Home gesture. Restore their previous state on return.

#### v1.8.5 · Picture-in-picture menu dismissal {#v185}

- Dismiss open playback settings and overflow menus through their native immediate-close path before handing the player window to picture-in-picture.

#### v1.8.4 · Native picture-in-picture handoff {#v184}

- Advance NagramXF's native video and window handoff when Android requests picture-in-picture. NagramXF restores the player window on return.

#### v1.8.3 · Picture-in-picture controls {#v183}

- Hide playback controls, the seek bar, and the caption as the picture-in-picture transition begins. Restore their previous visibility when returning to the player.

#### v1.8.2 · Compatibility cleanup and fixes {#v182}

- Remove compatibility code for older picture-in-picture, ExoPlayer, and glass rendering paths. The minimum client version is NagramXF 13.2.2.
- Fix fast-viewer initialization in the combined plugin and restore shared media preloading after temporary failures.
- Prepare Android picture-in-picture before leaving a playing video for Home or Recents. Hide viewer controls during the transition, and preserve the native media-service path if notification publication fails.

## v1.8.1 · Client requirement and feature updates {#v181}

This version requires NagramXF 13.2.2 or newer with the plugin engine. APK interface checks use build 1253. The changes below are relative to the previous public release, v1.7.1.

- **Client and tablet layouts.** Support the newer NagramXF beta. Use a compact toolbar in large windows and offer separate rotation settings for opening and switching media.
- **Player and shared media.** Refine speed, quality, playback mode, and sleep timer menus. Preload thumbnails and shared media pages. Skip deleted entries with missing local files. Support the newer picture-in-picture and media controls, and preserve the video aspect ratio in grid previews.
- **Chats and files.** Add optional three-line filenames that keep both ends visible. Add separate switches for bookmark enhancements, chat-folder return, cache limit checks, and shared media preloading. The plugin settings provide a shortcut to the native Show full numbers setting for K-to-W formatting. The chat bookmark uses the same 32 dp diameter as Forward, including grouped files, with a matching touch target.
- **Settings and documentation.** Use native settings controls. Both languages list every setting and its default. Importing an update keeps saved plugin preferences.

Files can still deselect immediately in NagramXF 13.2.2.1253 with the plugin disabled.

## v1.7.39 · Restore native file selection (test build) {#v1739}

- Revert selection background and checkmark adjustments. NagramXF handles file icon positioning and touch coordinates in selection mode.

## v1.7.38 · Filename alignment and partial selection (test build) {#v1738}

- Align the download button and selection marker to the filename area and preserve native spacing between files.
- Keep each selected file’s highlight within its own row when only part of a group is selected.

## v1.7.37 · Chat bookmarks and file layout (test build) {#v1737}

- Expand the chat bookmark’s touch target to match the native forward button, with the midpoint of the gap separating the two controls.
- Center file icons on multiline filenames and tighten the space below file details based on their measured height.

## v1.7.36 · Settings groups and documentation links (test build) {#v1736}

- Group layout, gestures, rotation, and brightness and volume haptics under the photo and video viewer. Separate top-level settings groups with dividers.
- Use NagramXF’s native setting sliders for hold-speed presets and haptics.
- Add switches for bookmark enhancements, chat-folder return, cache limit checks, and shared media preloading. Expose the shared native **Show full numbers** setting.
- Open project links in the system browser and show the project’s display name on the repository row.
- Expand the feature guides with bookmarks, duplicate handling, and how K-to-W formatting follows the native full-number setting.

## v1.7.35 · Native chat arrow (test build) {#v1735}

- Remove jump undo and restore NagramXF’s native arrow and read flow.

## v1.7.34 · Unread count after jump undo (test build) {#v1734}

- Keep the unread count in the chat list when you undo a jump and leave the chat immediately.
- Cancel read updates queued by that jump. Normal read checks resume when you scroll again or use the arrow again.

## v1.7.33 · Repeated arrow taps and scrolling (test build) {#v1733}

- The undo arrow becomes active after the latest position finishes laying out. Further taps are blocked while the list is locating a destination.
- Restore the down arrow and unread badge together after undo. The down arrow also returns when the countdown ends after scrolling away from the newest messages.

## v1.7.32 · Jump undo and settings groups (test build) {#v1732}

- Jump straight to the destination in both directions. Undo restores the position saved before the original tap and immediately restores the unread badge.
- Group chat and list settings together. Keep player layout, playback and timer, screen orientation, and background and system controls in separate sections.

## v1.7.31 · Feature inventory and project links (test build) {#v1731}

- Open the repository, localized documentation, or the author’s GitHub profile from plugin settings.
- Complete the English and Chinese feature guides with defaults and automatic behavior.

## v1.7.30 · Undo arrow fade (test build) {#v1730}

- Fade the undo arrow over the five-second countdown and submit read status when it disappears.
- Document the existing K-to-W number formatting.

## v1.7.29 · Undo arrow badge (test build) {#v1729}

- Hide the unread badge while the arrow points up and restore the current count after undo.

## v1.7.28 · Undo jump to latest (test build) {#v1728}

- The jump-to-latest arrow reverses for five seconds. Tap again to return to the previous position and keep unread messages. Read status is submitted when the arrow disappears.

## v1.7.27 · Performance and code review (test build) {#v1727}

- Reuse shortened filenames to reduce text layout work and let file-list rows wrap.
- Coalesce filter refreshes, reduce repeated work in media counts and thumbnail drawing, and use the native strip after repeated thumbnail errors.
- Omit deleted media without a local copy from the media library and thumbnail strip.
- Correct native glass capability detection on older clients.
- Remove an unused icon helper, an unreachable layout branch, and an obsolete APK assertion.

## v1.7.26 · Bottom thumbnail shadow (test build) {#v1726}

- Keep the bottom shadow continuous as the thumbnail strip opens, closes, or changes height.

## v1.7.25 · File rows and media viewer (test build) {#v1725}

- Center download buttons against multiline file text and tighten spacing between grouped files.
- Hide the duplicate media library entry when the viewer toolbar button is available.
- Recheck the current gravity direction against the new media aspect ratio after swiping.

## v1.7.24 · Grouped file layout (test build) {#v1724}

- Give filenames more room where the file row has no menu, and fit the spacing between files to the actual text height.

## v1.7.23 · Sleep Timer reveal (test build) {#v1723}

- Reveal the Sleep Timer controls row by row with the native popup animation.

## v1.7.22 · Video menu fixes (test build) {#v1722}

- Restore the native More menu animation for Sleep Timer, Settings, and More, with the reveal direction based on popup placement.
- Fall back to native menu positioning if the adjusted popup fails to open.

## v1.7.21 · Playback mode and menu animations (test build) {#v1721}

- Keep the white playback mode indicator in all three positions. The blue circle or rounded fill surrounds the center tick.
- Use the same native fade animation for Sleep Timer, Settings, and More.

## v1.7.20 · Playback mode slider (test build) {#v1720}

- Highlight only the selected half for Loop or Continuous. Stop after playback shows a centered blue dot.

## v1.7.19 · Media library paging (test build) {#v1719}

- Prefetch the next media page while preserving native fast-scroll state and list positioning.

## v1.7.18 · Sidebar scrolling and prefetch (test build) {#v1718}

- Prefetch earlier during quick scrolling, and keep the sidebar anchored while a page arrives.

## v1.7.17 · Media library and sidebar prefetch (test build) {#v1717}

- Trigger native media library pagination before reaching the end of the loaded items.
- Load more sidebar items from the viewer opened through the media library.

## v1.7.16 · Video media controls and thumbnail proportions (test build) {#v1716}

- Restore system media controls for ordinary videos on the newer PiP implementation and hand off background audio on Home.
- Center-crop moving thumbnails without stretching the video.
- Prefetch sidebar pages based on the visible sidebar position, including after pagination retries.

## v1.7.15 · Playback mode slider (test build) {#v1715}

- Restore the shared gear slider for playback modes, with a fully blue track and all three labels below it.

## v1.7.14 · Two-way playback switch (test build) {#v1714}

- Slide left to loop, right to autoplay, or back to the middle to stop after playback. A grey dot marks the middle when either side is active.

## v1.7.13 · Plugin loading stability (test build) {#v1713}

- Share a native method index across features and retain fewer JNI references during reloads.

## v1.7.12 · Native playback switch and viewer header (test build) {#v1712}

- Use the app’s own pill switch for the three playback positions.
- Preserve the measured header height during sidebar animation to prevent titles and buttons from jumping vertically.

## v1.7.11 · Playback modes and video settings (test build) {#v1711}

- Choose autoplay, stop after this, or loop using a three-segment pill.
- Align the background audio icon and use the same press feedback as other menu rows.
- Correct popup sizing for the native switch row and reduce duplicate layout during sidebar slides.

## v1.7.10 · Tablet toolbar and native switch row (test build) {#v1710}

Changes since v1.7.9.

- Use NagramXF's native settings row for background video listening.
- Balance the tablet toolbar's spacing above and below the buttons. Use the same icon size for shared media and video settings.

## v1.7.9 · Playback control animations (test build) {#v179}

Changes since v1.7.8.

- Update opacity during control animations and update the fullscreen icon when the layout or media changes.
- Reuse the speed slider when reopening video settings with the same speed.

## v1.7.8 · Timer width and shared media (test build) {#v178}

Changes since v1.7.7.

- Cap the video timer menu width at 304 dp and shrink it in narrower windows.
- Use the native capsule switch for background video listening.
- Attach the eye marker and video preview to the thumbnail. Visible previews keep playing while the grid scrolls.

## v1.7.7 · Video timer menu (test build) {#v177}

Since v1.7.6, the video timer opens next to the clock button with the same menu style as video settings and overflow.

## v1.7.6 · Volume gesture (test build) {#v176}

Since v1.7.5, volume and brightness gestures both use the full playback window height. A 0–100% change takes a swipe of 55% of that height.

## v1.7.5 · Rotation settings (test build) {#v175}

Changes since v1.7.4.

- Set rotation on open and rotation when switching media independently.
- Phones rotate on video open by default. Tablets default to both auto-rotation switches and aspect-ratio orientation lock off. Saved preferences are preserved.
- With auto-rotation off, opening or switching media no longer applies the last recorded device orientation.

## v1.7.4 · Media header and settings (test build) {#v174}

Changes since v1.7.3.

- Keep the header height and side margins consistent when switching between photos and videos in an album.
- Scale media icons, timestamps and margins on larger screens.
- Shorten English and Chinese setting labels and explain features such as filter enhancements and orientation lock in their descriptions.

## v1.7.3 · Tablet player (test build) {#v173}

Changes since v1.7.2.

- Use one row of playback buttons and a thumbnail sidebar in portrait tablet windows.
- Clarify the labels for aspect-ratio orientation lock and rotation when switching media.

## v1.7.2 · Beta compatibility and long filenames (test build) {#v172}

Changes since v1.7.1.

- Support Media3 in NagramXF Beta and retain support for the older player.
- Fix opening and returning from shared media on tablets. Place menus where there is space and shorten the Original quality label.
- Add three-line filenames with middle truncation so both ends stay visible.
- Schedule the built-in cache cleanup using the app's configured limit.

## v1.7.1 · Project rename {#v171}

- The plugin list now displays **NagramXF Enhancements**.
- The repository and documentation site moved to `nagramxf-enhancements`. The plugin ID and download filename are unchanged, so existing installations can update in place.

## v1.7.0 · Language and settings {#v170}

- The plugin follows the Android system language by default, with a manual choice of English or Simplified Chinese.
- Settings switches save in place and preserve the current scroll position.
- Portrait thumbnails default to the bottom edge. Gesture haptics default to 60% strength and a cap of 30 pulses per second.
- Includes fixes for disappearing seek bars after rotation and clipped lines in folded captions.

[Read the v1.7.0 release notes](https://github.com/ztszts777/nagramxf-enhancements/releases/tag/v1.7.0)

## v1.6.x · Filter previews and playback modes {#v16}

- Start preparing filtered chat previews in batches and prioritize the first screen of each chat folder.
- Switch between stop after current, continuous playback, and loop in the video settings.
- Improve fullscreen transitions, keep the bottom controls synchronized with the thumbnails, and fix caption and seek-bar rendering.

## v1.5.x · Portrait thumbnails and chat navigation {#v15}

- Add a bottom thumbnail strip in portrait, with an adjustable height.
- Restore the previous chat position when returning from landscape playback in a linked chat.
- Reuse pinned-message filter results to reduce work while scrolling through chats.

## v1.3.x–v1.4.x · Bookmarks, rotation, and music controls {#v13-v14}

- Add per-chat background audio and continuous video playback, and preserve the playback state on exit.
- Recognize saved messages and support bookmark controls in the viewer and in chats.
- Improve landscape and portrait layouts, thumbnail preloading, rotation, and navigation back to the chat or folder.
- Add a two-row music toolbar with speed, sleep timer, and a shortcut back to the chat.

## v1.2.x · Viewer and shared media {#v12}

- Add playback gestures, thumbnail browsing across messages, and separate landscape and portrait layouts.
- Open shared media near the current item and return through the viewer to the chat.
- Refine AyuGram filter handling and keep plugin settings on upgrade.

## v1.1.0–v1.1.1 · The combined plugin {#v11}

- Combine fast media browsing, AyuGram filter fixes, and audio/video controls into one plugin under GPLv3, while preserving the original MIT notice.
- Fix the unread badge when jumping to the latest position and the latest loaded message is filtered out.

## v1.0.1 · TGFastViewer for NagramXF {#v101}

- Release the standalone NagramXF adaptation with the original author’s credit and the full MIT license.
