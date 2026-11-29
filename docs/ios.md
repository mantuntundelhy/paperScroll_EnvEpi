# iPhone and iPad

On iPhone and iPad PaperScroll runs as a **web app added to the Home Screen**: it opens full screen from its own
icon, like an app, with the same interface as Android. Nothing to install from the App Store, no Mac and no
Apple developer account needed.

## Set up

1. On the computer: PaperScroll tray icon → **连接手机…** (or *Settings → 手机连接*).
2. Scan the QR code with the iPhone/iPad **Camera** and open the link in **Safari** (from WeChat etc., choose
   *Open in Safari* first — WeChat's own browser cannot add to the Home Screen). Tap **开始使用**: this pairs the
   device.
3. In Safari tap **Share** (the square with an arrow) → **Add to Home Screen** → **Add**, and open PaperScroll from
   the new icon from now on.

Same Wi-Fi as the computer is enough. Away from home: on the computer follow *Settings → 手机连接 → 在外面也能用*
(installs and signs in to Tailscale, turns on access), install [Tailscale](https://apps.apple.com/app/tailscale/id1470499037)
on the iPhone / iPad with the same account, then scan the code again and add the new link to the Home Screen
(remove the old icon first) so it knows both addresses.

iPad: the same steps. Portrait shows the reading column; landscape (and any window 1024 px or wider) shows the
two-column spread with the sidebar, like the desktop app.

A Home Screen app keeps its own cookies, separate from Safari, so the address it is added with carries the pairing
token (PaperScroll puts it there for you). If the Home Screen app ever shows *先和电脑配对*, delete the icon, scan
the code again and re-add it.

## Recommended: HTTPS

Over plain `http://` iOS disables a few browser features (the share sheet and copying to the clipboard; the app
falls back to an older copy method). With HTTPS everything works. Tailscale can provide a certificate for your
tailnet name:

1. In the Tailscale admin console enable **MagicDNS** and **HTTPS certificates** (DNS page).
2. On the computer:

   ```bash
   tailscale serve --bg --https=443 http://127.0.0.1:<port>   # the port shown in Settings → 手机连接
   ```

3. Use `https://<computer-name>.<tailnet>.ts.net` on the iPhone (the 手机连接 section lists it once it works),
   then *Add to Home Screen* again.

## Differences from the Android app

| | Android app | iPhone / iPad (Home Screen) |
|---|---|---|
| Interface, ranking, translation, library | same | same |
| Haptic feedback on like | yes | no (iOS does not allow it for web apps) |
| Export files (BibTeX etc.) | system share sheet | download in Safari |
| Install | APK from the computer or GitHub | Safari → Add to Home Screen (no App Store version) |
| UI updates | automatic | automatic |

## A native iOS app?

The Android shell is built with Capacitor, which also supports iOS, so a native app is possible — but building
and installing one requires a Mac with Xcode, and distributing it requires an Apple Developer Program membership
(USD 99/year) or re-installing every 7 days with a free account. The project does not ship an iOS build for that
reason. If you have a Mac and want to try: `cd app && npm i @capacitor/ios && npx cap add ios && npx cap open ios`,
then apply the same idea as the Android `ServerConfigPlugin` (save the server address, use it as `server.url`).
Contributions are welcome.
