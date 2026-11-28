package org.kunyu.paperscroll;

import android.app.Activity;
import android.content.Context;
import android.content.SharedPreferences;
import android.net.Uri;

import com.getcapacitor.Plugin;
import com.getcapacitor.annotation.CapacitorPlugin;

/**
 * Remembers which PaperScroll server this phone uses. Pages switch it with plain links, which work even on
 * local pages without the plugin bridge:
 *   paperscroll://set?url=http://host:port   save and load the interface from that server
 *   paperscroll://reset                      forget it and show the setup page again
 *   paperscroll://retry                      reload the saved server (from the offline page)
 */
@CapacitorPlugin(name = "ServerConfig")
public class ServerConfigPlugin extends Plugin {

    static final String PREFS = "paperscroll";
    static final String KEY = "server";

    static String saved(Context ctx) {
        return ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString(KEY, null);
    }

    @Override
    public Boolean shouldOverrideLoad(Uri url) {
        if (url == null || !"paperscroll".equals(url.getScheme())) return null;
        Activity act = getActivity();
        SharedPreferences prefs = act.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        String action = url.getHost() == null ? "" : url.getHost();
        if ("set".equals(action)) {
            String u = url.getQueryParameter("url");
            if (u != null && u.matches("^https?://[^\\s/]+(/.*)?$")) {
                prefs.edit().putString(KEY, u.replaceAll("/+$", "")).apply();
            }
        } else if ("reset".equals(action)) {
            prefs.edit().remove(KEY).apply();
        }
        // a new activity instance reads the saved server before the bridge starts (see MainActivity)
        act.runOnUiThread(act::recreate);
        return true;
    }
}
