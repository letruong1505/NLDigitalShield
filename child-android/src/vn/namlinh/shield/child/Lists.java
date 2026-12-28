package vn.namlinh.shield.child;

import android.content.Context;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

/** Danh sach ten mien bi chan (doc tu assets) va dia chi tim kiem an toan. */
public final class Lists {
    private Lists() {}

    private static final Map<String, Set<String>> CACHE = new HashMap<String, Set<String>>();

    static final String[] YOUTUBE = {"youtube.com", "youtu.be", "youtube-nocookie.com", "googlevideo.com", "ytimg.com"};

    static synchronized Set<String> asset(Context c, String name) {
        Set<String> s = CACHE.get(name);
        if (s != null) return s;
        s = new HashSet<String>();
        try {
            BufferedReader r = new BufferedReader(new InputStreamReader(c.getAssets().open(name), "UTF-8"));
            String line;
            while ((line = r.readLine()) != null) {
                line = line.trim().toLowerCase(Locale.ROOT);
                if (!line.isEmpty() && !line.startsWith("#")) s.add(line);
            }
            r.close();
        } catch (Exception ignored) {
            // thieu file thi coi nhu danh sach rong
        }
        CACHE.put(name, s);
        return s;
    }

    private static String lastKey = "";
    private static Set<String> lastSet = new HashSet<String>();

    /** Tap ten mien bi chan theo cai dat hien tai (luu tam, chi tinh lai khi cai dat doi). */
    public static synchronized Set<String> blocked(Context c, Store st) {
        String key = st.blockedSites().toString() + st.flag("block_gambling", true) + st.flag("block_adult", true)
                + st.flag("block_social", false) + st.flag("block_video", false)
                + st.flag("block_game_web", false) + st.flag("block_youtube", false);
        if (key.equals(lastKey)) return lastSet;
        Set<String> out = new HashSet<String>(st.blockedSites());
        if (st.flag("block_gambling", true)) out.addAll(asset(c, "gambling.txt"));
        if (st.flag("block_adult", true)) out.addAll(asset(c, "adult.txt"));
        if (st.flag("block_social", false)) out.addAll(asset(c, "social.txt"));
        if (st.flag("block_video", false)) out.addAll(asset(c, "video.txt"));
        if (st.flag("block_game_web", false)) out.addAll(asset(c, "games_web.txt"));
        if (st.flag("block_youtube", false)) for (String y : YOUTUBE) out.add(y);
        lastKey = key;
        lastSet = out;
        return out;
    }

    static final byte[] GOOGLE_SAFE = {(byte) 216, (byte) 239, 38, 120};   // forcesafesearch.google.com
    static final byte[] BING_STRICT = {(byte) 204, 79, (byte) 197, (byte) 220}; // strict.bing.com
    static final byte[] YT_MODERATE = {(byte) 216, (byte) 239, 38, 119};  // restrictmoderate.youtube.com

    /** Dia chi thay the de bat tim kiem an toan, hoac null. */
    public static byte[] safeSearch(String host, Store st) {
        if (!st.flag("safe_search", true) || host == null) return null;
        if (host.equals("www.google.com") || host.equals("google.com")
                || host.equals("www.google.com.vn") || host.equals("google.com.vn")) return GOOGLE_SAFE;
        if (host.equals("www.bing.com") || host.equals("bing.com")) return BING_STRICT;
        if (host.equals("www.youtube.com") || host.equals("m.youtube.com")
                || host.equals("youtubei.googleapis.com") || host.equals("youtube.googleapis.com")) return YT_MODERATE;
        return null;
    }
}
