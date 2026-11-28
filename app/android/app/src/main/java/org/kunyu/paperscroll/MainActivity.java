package org.kunyu.paperscroll;

import android.os.Bundle;
import android.webkit.WebView;

import com.getcapacitor.BridgeActivity;
import com.getcapacitor.CapConfig;

import org.json.JSONObject;

import java.io.InputStream;
import java.nio.charset.StandardCharsets;

public class MainActivity extends BridgeActivity {

    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(ServerConfigPlugin.class);
        useSavedServer();
        super.onCreate(savedInstanceState);
        lockTextZoom();
    }

    /**
     * One APK for everyone: the server address is not built in. Without a saved address the bundled setup page
     * opens; with one, the interface is loaded from that server (so UI updates need no reinstall).
     */
    private void useSavedServer() {
        String server = ServerConfigPlugin.saved(this);
        if (server == null) return;
        try (InputStream in = getAssets().open("capacitor.config.json")) {
            java.io.ByteArrayOutputStream buf = new java.io.ByteArrayOutputStream();
            byte[] chunk = new byte[8192];
            for (int n; (n = in.read(chunk)) > 0; ) buf.write(chunk, 0, n);   // readAllBytes() needs API 33
            JSONObject json = new JSONObject(new String(buf.toByteArray(), StandardCharsets.UTF_8));
            JSONObject srv = json.optJSONObject("server");
            if (srv == null) { srv = new JSONObject(); json.put("server", srv); }
            srv.put("url", server);
            config = new CapConfig(getAssets(), json);
        } catch (Exception e) {
            config = null;   // fall back to the setup page
        }
    }

    @Override
    public void onResume() {
        super.onResume();
        lockTextZoom();   // the system font size may have changed while we were in the background
    }

    /** The WebView scales all text by the system font size, which breaks the card layout; the app has its own 字号 setting. */
    private void lockTextZoom() {
        if (bridge == null) return;
        WebView wv = bridge.getWebView();
        if (wv != null) wv.getSettings().setTextZoom(100);
    }
}
