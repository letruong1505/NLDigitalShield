package vn.namlinh.shield.child;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import org.json.JSONObject;

/** Goi relay bang danh tinh cua may con (x-device-id + secret). Chi HTTPS. */
public final class Relay {
    private Relay() {}

    public static final class HttpError extends Exception {
        public final int code;
        HttpError(int code) { super("HTTP " + code); this.code = code; }
    }

    public static JSONObject post(Store s, String path, JSONObject body) throws Exception {
        String base = s.relay();
        if (!base.startsWith("https://")) throw new IllegalStateException("relay phai la https");
        HttpURLConnection c = (HttpURLConnection) new URL(base + path).openConnection();
        c.setRequestMethod("POST");
        c.setConnectTimeout(15000);
        c.setReadTimeout(20000);
        c.setRequestProperty("Authorization", "Bearer " + s.secret());
        c.setRequestProperty("x-device-id", s.deviceId());
        c.setRequestProperty("Content-Type", "application/json");
        c.setRequestProperty("User-Agent", "NamLinhShieldChild/1.0");
        c.setDoOutput(true);
        OutputStream out = c.getOutputStream();
        out.write(body.toString().getBytes("UTF-8"));
        out.close();
        int code = c.getResponseCode();
        if (code >= 400) {
            c.disconnect();
            throw new HttpError(code);
        }
        BufferedReader in = new BufferedReader(new InputStreamReader(c.getInputStream(), "UTF-8"));
        StringBuilder sb = new StringBuilder();
        String line;
        while ((line = in.readLine()) != null) sb.append(line);
        in.close();
        return new JSONObject(sb.length() == 0 ? "{}" : sb.toString());
    }
}
