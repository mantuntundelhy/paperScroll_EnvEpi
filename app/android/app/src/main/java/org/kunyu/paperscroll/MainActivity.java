package org.kunyu.paperscroll;

import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.WebView;

import com.getcapacitor.BridgeActivity;
import com.getcapacitor.CapConfig;

import org.json.JSONObject;

import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;

public class MainActivity extends BridgeActivity {

    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(ServerConfigPlugin.class);
        takePairLink(getIntent());
        useSavedServer();
        super.onCreate(savedInstanceState);
        lockTextZoom();
    }

    /** Opened from the pairing page in a browser (paperscroll://pair?…): pair, then start over with it. */
    @Override
    protected void onNewIntent(Intent intent) {
        if (takePairLink(intent)) {
            setIntent(new Intent());
            recreate();
            return;
        }
        super.onNewIntent(intent);
    }

    private boolean takePairLink(Intent intent) {
        Uri u = intent == null ? null : intent.getData();
        if (u == null || !"paperscroll".equals(u.getScheme()) || !"pair".equals(u.getHost())) return false;
        boolean ok = ServerConfigPlugin.savePair(this, u);
        intent.setData(null);
        return ok;
    }

    /**
     * One APK for everyone: no server is built in. Without a pairing the bundled setup page opens; with one, the
     * interface is loaded from the first saved address that answers (LAN at home, Tailscale elsewhere), so UI
     * updates need no reinstall.
     */
    private void useSavedServer() {
        List<String> servers = ServerConfigPlugin.servers(this);
        if (servers.isEmpty()) return;
        String server = pickReachable(servers);
        ServerConfigPlugin.applyCookies(this);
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

    /** Probe all addresses at once; take the first in saved order that answers within ~1.5 s. */
    private static String pickReachable(List<String> servers) {
        if (servers.size() == 1) return servers.get(0);
        ExecutorService pool = Executors.newFixedThreadPool(servers.size());
        try {
            List<Future<Boolean>> probes = new ArrayList<>();
            for (String s : servers) probes.add(pool.submit(() -> answers(s)));
            long deadline = System.currentTimeMillis() + 1500;
            for (int i = 0; i < servers.size(); i++) {
                try {
                    long left = Math.max(1, deadline - System.currentTimeMillis());
                    if (probes.get(i).get(left, TimeUnit.MILLISECONDS)) return servers.get(i);
                } catch (Exception ignored) { }
            }
            return servers.get(0);   // none answered: the offline page offers a retry
        } finally {
            pool.shutdownNow();
        }
    }

    private static boolean answers(String server) {
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(server + "/api/ping").openConnection();
            c.setConnectTimeout(1300);
            c.setReadTimeout(1300);
            return c.getResponseCode() == 200;
        } catch (Exception e) {
            return false;
        } finally {
            if (c != null) c.disconnect();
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
