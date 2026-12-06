# BRAVIA Control Room

Use your Mac or phone as a remote for Android TV. Swipe to move between tiles, tap to select, or launch a streaming app from the dock. The Mac serves the dashboard on your home network. You pair it with your own TV.

**[Download for Mac](https://github.com/pmcodernoob/bravia-control-room/releases/latest/download/BRAVIA-Control-Room-macOS.zip)** · [Releases and checksums](https://github.com/pmcodernoob/bravia-control-room/releases) · [Report a problem](https://github.com/pmcodernoob/bravia-control-room/issues)

![Control Room dashboard showing a sample TV connection, directional pad, trackpad and app dock](docs/control-room.png)

## Pair your first TV

1. **On the TV**, join the same home network as the Mac. In Settings → About, press the build number seven times if Developer options are hidden. Enable network debugging or Wireless debugging if your TV offers it. Find the TV’s IP address in Network settings.
2. **On the Mac**, unzip the release and double-click **Open Control Room.command**. The launcher finds Python 3.9+ and Android Platform-Tools or helps you install them. It opens the dashboard in your browser.
3. **In Connection**, enter the TV’s address. If the TV shows **Pair device with pairing code**, use that part of the form first, then connect with the separate **connection port** the TV displays. For fixed-port debugging, use the port your TV exposes, often 5555. Approve this Mac when prompted on the TV.
4. When the badge reads **Connected**, try an arrow or **OK**. Keep the launcher window open while using the remote. Press Control-C there to stop it. Next time, open the same launcher again.

**Add a phone.** On the Mac, choose **Phone access**, enable it, then open the displayed address on your phone’s browser on the same Wi-Fi. Enter the six-digit code within five minutes. Generate a new code for each additional phone. Turning off phone access revokes the phones paired to that launcher window. Keep one launcher window open per TV.

## Controls

| Where | What you can do |
| --- | --- |
| Navigation | Use the directional pad, Home, Back, playback and volume. On the Mac, arrow keys navigate, Enter selects and Escape goes back. |
| Trackpad | Swipe to move the TV highlight. Tap to select. Compatible TVs also offer a Mac mouse pointer. Apps decide which pointer actions they accept. |
| App dock | Launch an installed YouTube, Netflix, Prime Video, JioHotstar, Sony LIV, Apple TV or YouTube Music app when its TV package is supported. |
| TV appearance → Wallpaper, on Mac | Choose a local image and add it to CleanYourTV’s wallpaper collection. In launcher settings on the TV, pick the new image. Requires Android TV 10+ with a compatible CleanYourTV theme provider. |
| TV appearance → Screensaver settings, on Mac | Open the TV’s built-in settings to choose an installed screensaver. Some manufacturers place it under Display or Ambient mode. |

The remote can be used with the TV’s existing Home app. The wallpaper picker requires the CleanYourTV launcher. This first community release uses the TV’s existing screensavers. The original household setup also had a custom screensaver and poster collections.

## How the connection works

The Mac holds the ADB connection. Phone commands stop when the Mac sleeps or closes the board. A wallpaper already copied to the TV stays there. The fast key helper can be copied to the TV’s temporary directory on the first keypress. It has buildable Java source in `fast_input/`; no APK installation is required.

The Mac board starts on loopback. Enabling phone access opens a second listener on the home network. The phone connection uses **local HTTP**, so enable it on Wi-Fi you trust. A paired phone can send remote keys and launch apps. TV pairing, wallpaper changes and phone access are managed on the Mac. Sessions expire when the bridge stops. The TV address and port are stored under `~/Library/Application Support/BRAVIA Control Room/`. Android Platform-Tools manages the Mac’s normal ADB authorization keys.

During use, the board communicates with your Mac, paired browser and selected TV. There are no accounts, analytics, trackers or cloud relay. Optional first-time installation can contact Google for Platform-Tools or open python.org for Python. Streaming apps use their own services.

## Troubleshooting

| Symptom | What to do |
| --- | --- |
| Cannot connect | Wake the TV and recheck its current IP and debugging port. Look for a debugging prompt on the TV. Some TVs support only USB debugging or block network ADB. |
| Pairing succeeded but the TV is offline | Reopen Wireless debugging. The port beside the six-digit code is only for pairing. Enter the connection port in the top form. |
| Mac works but phone will not connect | Use the address in **Phone access**. Allow local network access when prompted. Guest Wi-Fi may isolate devices even when both have internet. |
| The Mac browser asks you to reopen Control Room | Use the tab opened by the launcher. If another browser already consumed the one-time owner link, stop and reopen the launcher. |
| macOS asks whether to open the downloaded launcher | Review the source or checksum. If you trust it, approve this individual launcher in System Settings → Privacy & Security. |
| Pointer is unavailable | Use swipe navigation. Mouse support depends on the TV firmware. |

## Development

Python 3.9+ and Android SDK Platform-Tools are sufficient to run the source. The user interface runs directly in the browser. There are no pip or npm dependencies for users.

```sh
python3 bridge.py
python3 -m unittest discover -s tests -v
```

For headless setup, use `python3 bridge.py --port 0 --no-browser` and open the one-time owner link on the Mac. See `scripts/package.py` for the release archive and `fast_input/build.sh` to rebuild the key helper.

The original setup was used on a **Sony BRAVIA VU1, Android TV 11**. The [release notes](https://github.com/pmcodernoob/bravia-control-room/releases) identify the checks performed on the community build. For a compatibility report, include your TV model, Android version, macOS version, board version and the step that failed. Omit private photos and pairing codes.

Independent community project by [pmcodernoob](https://github.com/pmcodernoob), built for use alongside [CleanYourTV](https://github.com/Gathin23/cleanyourtv). MIT licensed.
