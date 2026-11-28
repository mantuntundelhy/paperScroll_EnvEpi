# iPhone and iPad

On iPhone and iPad PaperScroll runs as a **web app added to the Home Screen**: it opens full screen from its own
icon, like an app, with the same interface as Android. Nothing to install from the App Store, no Mac and no
Apple developer account needed.

## Set up

1. Make the server reachable from the iPhone/iPad — install [Tailscale](https://apps.apple.com/app/tailscale/id1470499037)
   and sign in with the same account as the computer (see [server.md](server.md#reach-it-from-your-phone)).
2. On the computer, open PaperScroll → *Settings* → **手机连接 (phone connection)** and scan the QR code with
   the iPhone camera, or type the address (e.g. `http://100.x.y.z:8766`) in **Safari**.
3. In Safari tap **Share** → **Add to Home Screen** → **Add**.
4. Open PaperScroll from the new Home Screen icon.

iPad: the same steps; the feed is shown as a centred reading column in both orientations.

## Recommended: HTTPS

Over plain `http://` iOS disables a few browser features (the share sheet and copying to the clipboard; the app
falls back to an older copy method). With HTTPS everything works. Tailscale can provide a certificate for your
tailnet name:

1. In the Tailscale admin console enable **MagicDNS** and **HTTPS certificates** (DNS page).
2. On the computer:

   ```bash
   tailscale serve --bg --https=443 http://127.0.0.1:8765
   ```

3. Use `https://<computer-name>.<tailnet>.ts.net` on the iPhone (the 手机连接 section lists it once it works),
   then *Add to Home Screen* again.

## Differences from the Android app

| | Android app | iPhone / iPad (Home Screen) |
|---|---|---|
| Interface, ranking, translation, library | same | same |
| Haptic feedback on like | yes | no (iOS does not allow it for web apps) |
| Export files (BibTeX etc.) | system share sheet | download in Safari |
| UI updates | automatic | automatic |

## A native iOS app?

The Android shell is built with Capacitor, which also supports iOS, so a native app is possible — but building
and installing one requires a Mac with Xcode, and distributing it requires an Apple Developer Program membership
(USD 99/year) or re-installing every 7 days with a free account. The project does not ship an iOS build for that
reason. If you have a Mac and want to try: `cd app && npm i @capacitor/ios && npx cap add ios && npx cap open ios`,
then apply the same idea as the Android `ServerConfigPlugin` (save the server address, use it as `server.url`).
Contributions are welcome.
