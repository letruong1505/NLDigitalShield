package vn.namlinh.shield.parent;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import org.json.JSONArray;
import org.json.JSONObject;

/** Goi relay (Cloudflare Worker, sau nay la VPS) bang token phu huynh. Chi dung HTTPS. */
public final class RelayClient {
    private RelayClient() {}

    public static String get(String baseUrl, String token, String path) throws Exception {
        return call("GET", baseUrl, token, path, null);
    }

    public static String post(String baseUrl, String token, String path, String body) throws Exception {
        return call("POST", baseUrl, token, path, body);
    }

    private static String call(String method, String baseUrl, String token, String path, String body)
            throws Exception {
        String base = baseUrl.trim();
        if (!base.startsWith("https://")) {
            throw new IllegalArgumentException("Dia chi relay phai bat dau bang https://");
        }
        while (base.endsWith("/")) base = base.substring(0, base.length() - 1);
        HttpURLConnection conn = (HttpURLConnection) new URL(base + path).openConnection();
        conn.setRequestMethod(method);
        conn.setConnectTimeout(15000);
        conn.setReadTimeout(20000);
        conn.setRequestProperty("Authorization", "Bearer " + token.trim());
        if (body != null) {
            conn.setDoOutput(true);
            conn.setRequestProperty("Content-Type", "application/json");
            OutputStream out = conn.getOutputStream();
            out.write(body.getBytes("UTF-8"));
            out.close();
        }
        int code = conn.getResponseCode();
        BufferedReader in = new BufferedReader(new InputStreamReader(
                code >= 400 ? conn.getErrorStream() : conn.getInputStream(), "UTF-8"));
        StringBuilder sb = new StringBuilder();
        String line;
        while ((line = in.readLine()) != null) sb.append(line);
        in.close();
        if (code == 401) throw new IllegalStateException("Token phu huynh khong dung");
        if (code >= 400) throw new IllegalStateException("Relay tra ve loi " + code);
        return sb.toString();
    }

    /** Mot yeu cau xin them gio dang cho duyet. */
    public static final class Pending {
        public final String id;
        public final String device;
        public final int minutes;
        /** "app" = dien thoai cua con vua cai ung dung moi, cho phu huynh duyet. */
        public final String type;
        public final String pkg;
        public final String label;
        public final String deviceId;

        Pending(String id, String device, int minutes) {
            this(id, device, minutes, "", "", "", "");
        }

        Pending(String id, String device, int minutes, String type, String pkg, String label, String deviceId) {
            this.id = id;
            this.device = device;
            this.minutes = minutes;
            this.type = type;
            this.pkg = pkg;
            this.label = label;
            this.deviceId = deviceId;
        }

        public boolean isApp() { return "app".equals(type); }
    }

    public static java.util.List<Pending> pendingRequests(String json) throws Exception {
        java.util.List<Pending> out = new java.util.ArrayList<Pending>();
        JSONArray devices = new JSONObject(json).optJSONArray("devices");
        if (devices == null) return out;
        for (int i = 0; i < devices.length(); i++) {
            JSONObject d = devices.getJSONObject(i);
            JSONArray reqs = d.optJSONArray("requests");
            if (reqs == null) continue;
            for (int j = 0; j < reqs.length(); j++) {
                JSONObject r = reqs.getJSONObject(j);
                out.add(new Pending(r.optString("id"), d.optString("name", "May con"), r.optInt("minutes"),
                        r.optString("type"), r.optString("pkg"), r.optString("label"), d.optString("id")));
            }
        }
        return out;
    }

    /** Dung de hien thi: chuyen JSON danh sach thiet bi thanh chuoi de doc. */
    public static String formatDevices(String json) throws Exception {
        JSONObject root = new JSONObject(json);
        JSONArray devices = root.optJSONArray("devices");
        if (devices == null || devices.length() == 0) return "Chua co may con nao lien ket.";
        StringBuilder out = new StringBuilder();
        for (int i = 0; i < devices.length(); i++) {
            JSONObject d = devices.getJSONObject(i);
            JSONObject st = d.optJSONObject("status");
            out.append("== ").append(d.optString("name", "May con")).append(" ==\n");
            if (st == null) {
                out.append("Chua co du lieu.\n\n");
                continue;
            }
            out.append("Dung may: ").append(st.optInt("used_minutes")).append("/")
               .append(st.optInt("limit_minutes")).append(" phut (").append(st.optString("state")).append(")\n");
            JSONObject sn = st.optJSONObject("snapshot");
            if (sn == null) {
                out.append("\n");
                continue;
            }
            JSONObject gq = sn.optJSONObject("game_quota");
            if (gq != null && gq.optInt("limit_minutes") > 0) {
                out.append("Gio game: ").append(gq.optDouble("used_minutes")).append("/")
                   .append(gq.optInt("limit_minutes")).append(" phut\n");
            }
            JSONArray apps = sn.optJSONArray("top_apps");
            if (apps != null && apps.length() > 0) {
                out.append("Ung dung dung nhieu:\n");
                for (int j = 0; j < apps.length(); j++) {
                    JSONObject a = apps.getJSONObject(j);
                    out.append("  ").append(a.optString("name")).append(" - ")
                       .append(a.optDouble("minutes")).append(" phut\n");
                }
            }
            JSONArray hits = sn.optJSONArray("dns_hits");
            if (hits != null && hits.length() > 0) {
                out.append("Ten mien trong danh sach chan:\n");
                for (int j = 0; j < hits.length(); j++) {
                    JSONObject h = hits.getJSONObject(j);
                    out.append("  ").append(h.optString("host")).append(" x")
                       .append(h.optInt("count")).append(" (").append(h.optString("first"))
                       .append(" - ").append(h.optString("last")).append(")\n");
                }
            }
            JSONArray games = sn.optJSONArray("games");
            if (games != null) {
                out.append("Game da cai: ").append(games.length()).append("\n");
            }
            out.append("\n");
        }
        return out.toString();
    }
}
