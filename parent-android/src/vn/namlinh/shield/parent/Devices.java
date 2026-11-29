package vn.namlinh.shield.parent;

import java.util.ArrayList;
import java.util.List;

import org.json.JSONArray;
import org.json.JSONObject;

/** Doc danh sach may con tra ve tu relay (/api/parent/devices). */
public final class Devices {
    private Devices() {}

    /** Mot game trong danh sach da cai cua mot may con. */
    public static final class Game {
        public final String deviceId;
        public final String device;
        public final String name;
        public final String source;

        Game(String deviceId, String device, String name, String source) {
            this.deviceId = deviceId;
            this.device = device;
            this.name = name;
            this.source = source;
        }
    }

    public static List<Game> games(String json) throws Exception {
        List<Game> out = new ArrayList<Game>();
        JSONArray devs = new JSONObject(json).optJSONArray("devices");
        if (devs == null) return out;
        for (int i = 0; i < devs.length(); i++) {
            JSONObject d = devs.getJSONObject(i);
            JSONObject sn = snapshot(d);
            if (sn == null) continue;
            JSONArray gs = sn.optJSONArray("games");
            if (gs == null) continue;
            for (int j = 0; j < gs.length(); j++) {
                JSONObject g = gs.getJSONObject(j);
                String name = g.optString("name", "");
                if (!name.isEmpty()) {
                    out.add(new Game(d.optString("id"), d.optString("name", "May con"),
                            name, g.optString("source", "")));
                }
            }
        }
        return out;
    }

    /** May coi la dang bat neu relay nhan duoc dong bo trong 2 phut gan day (may con dong bo moi 30 giay). */
    public static final long ONLINE_WINDOW_MS = 120000L;

    public static boolean online(JSONObject device, long nowMs) {
        long seen = device.optLong("last_seen", 0);
        return seen > 0 && nowMs - seen < ONLINE_WINDOW_MS;
    }

    /** Ung dung dang dung tren may con (rong neu khong biet hoac may dang khoa). */
    public static String currentApp(JSONObject device) {
        JSONObject sn = snapshot(device);
        if (sn == null) return "";
        JSONObject c = sn.optJSONObject("current_app");
        return c == null ? "" : c.optString("name", "");
    }

    static JSONObject snapshot(JSONObject device) {
        JSONObject st = device.optJSONObject("status");
        return st == null ? null : st.optJSONObject("snapshot");
    }

    public static String sourceLabel(String source) {
        if ("steam".equals(source)) return "Steam";
        if ("epic".equals(source)) return "Epic";
        return "Đã cài";
    }
}
