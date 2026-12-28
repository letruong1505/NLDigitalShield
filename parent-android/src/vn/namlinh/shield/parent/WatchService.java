package vn.namlinh.shield.parent;

import android.app.Service;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.IBinder;
import java.util.HashSet;
import java.util.Set;

/**
 * Dich vu nen: moi 20 giay hoi relay xem co yeu cau xin them gio moi khong.
 * Chay o che do foreground (co thong bao co dinh) de Android khong dung giua chung.
 */
public class WatchService extends Service {
    static final String PREFS = "nls_parent";
    static final String KEY_SEEN = "seen_request_ids";
    static final String KEY_GAMES = "known_games";
    static final String KEY_GAMES_SEEDED = "games_seeded";
    static final String KEY_ONLINE = "online_devices";
    static final String KEY_ONLINE_SEEDED = "online_seeded";
    private static final long INTERVAL_MS = 20000L;
    private volatile boolean running = false;
    private Thread worker;

    @Override
    public void onCreate() {
        super.onCreate();
        Notifier.ensureChannels(this);
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        try {
            startForeground(Notifier.ID_WATCH, Notifier.watching(this));
        } catch (Exception e) {
            stopSelf();
            return START_NOT_STICKY;
        }
        if (!running) {
            running = true;
            worker = new Thread(new Runnable() {
                @Override
                public void run() {
                    loop();
                }
            });
            worker.start();
        }
        return START_STICKY;
    }

    private void loop() {
        while (running) {
            poll();
            try {
                Thread.sleep(INTERVAL_MS);
            } catch (InterruptedException e) {
                break;
            }
        }
    }

    private void poll() {
        SharedPreferences prefs = getSharedPreferences(PREFS, MODE_PRIVATE);
        String relay = prefs.getString("relay_url", "");
        String token = prefs.getString("parent_token", "");
        if (relay.isEmpty() || token.isEmpty()) return;
        try {
            String json = RelayClient.get(relay, token, "/api/parent/devices");
            Set<String> seen = new HashSet<String>(prefs.getStringSet(KEY_SEEN, new HashSet<String>()));
            Set<String> current = new HashSet<String>();
            int n = 0;
            for (RelayClient.Pending p : RelayClient.pendingRequests(json)) {
                current.add(p.id);
                if (!seen.contains(p.id)) {
                    if (p.isApp()) Notifier.newApp(this, 1000 + (n++ % 50), p.device, p.label);
                    else Notifier.request(this, 1000 + (n++ % 50), p.device, p.minutes);
                    seen.add(p.id);
                }
            }
            // Chi giu id dang cho duyet. Yeu cau da duyet/tu choi bien mat, neu xin lai se co id moi.
            prefs.edit().putStringSet(KEY_SEEN, current).apply();
            checkNewGames(prefs, json);
            checkOnline(prefs, json);
            checkLimit(prefs, json);
        } catch (Exception e) {
            // Mat mang hoac sai token: thu lai o lan sau, khong dung dich vu.
        }
    }

    /**
     * Bao khi may con cai game moi. Lan dau chay chi ghi nhan danh sach hien co, khong bao,
     * de khi bat thong bao khong bi bao hang loat.
     */
    private void checkNewGames(SharedPreferences prefs, String json) throws Exception {
        boolean seeded = prefs.getBoolean(KEY_GAMES_SEEDED, false);
        Set<String> known = new HashSet<String>(prefs.getStringSet(KEY_GAMES, new HashSet<String>()));
        int n = 0;
        for (Devices.Game g : Devices.games(json)) {
            String key = g.deviceId + "|" + g.name;
            if (seeded && !known.contains(key)) {
                Notifier.gameFound(this, 2000 + (n++ % 50), g.device, g.name);
            }
            known.add(key);
        }
        prefs.edit().putStringSet(KEY_GAMES, known).putBoolean(KEY_GAMES_SEEDED, true).apply();
    }

    /** Bao khi may con bat / tat. Lan dau chi ghi nhan trang thai hien tai. */
    /** Bao phu huynh khi con vua het gio dung may trong ngay (chi bao mot lan moi lan doi trang thai). */
    private void checkLimit(SharedPreferences prefs, String json) throws Exception {
        boolean seeded = prefs.getBoolean(KEY_ONLINE_SEEDED, false);
        org.json.JSONArray devs = new org.json.JSONObject(json).optJSONArray("devices");
        if (devs == null) return;
        int n = 0;
        android.content.SharedPreferences.Editor ed = prefs.edit();
        for (int i = 0; i < devs.length(); i++) {
            org.json.JSONObject d = devs.getJSONObject(i);
            String id = d.optString("id");
            String name = d.optString("name", "Máy con");
            org.json.JSONObject st = d.optJSONObject("status");
            String state = st == null ? "" : st.optString("state");
            String key = "st_" + id;
            String prev = prefs.getString(key, "");
            if (seeded && "limit_reached".equals(state) && !"limit_reached".equals(prev)) {
                Notifier.info(this, 4000 + (n++ % 50), name, "Con đã hết giờ dùng máy hôm nay");
            }
            ed.putString(key, state);
        }
        ed.apply();
    }

    private void checkOnline(SharedPreferences prefs, String json) throws Exception {
        boolean seeded = prefs.getBoolean(KEY_ONLINE_SEEDED, false);
        Set<String> was = new HashSet<String>(prefs.getStringSet(KEY_ONLINE, new HashSet<String>()));
        Set<String> now = new HashSet<String>();
        long t = System.currentTimeMillis();
        org.json.JSONArray devs = new org.json.JSONObject(json).optJSONArray("devices");
        int n = 0;
        if (devs != null) {
            for (int i = 0; i < devs.length(); i++) {
                org.json.JSONObject d = devs.getJSONObject(i);
                String id = d.optString("id");
                String name = d.optString("name", "Máy con");
                boolean online = Devices.online(d, t);
                if (online) now.add(id);
                if (seeded && online && !was.contains(id)) {
                    Notifier.info(this, 3000 + (n++ % 50), name, "Máy con vừa bật");
                } else if (seeded && !online && was.contains(id)) {
                    Notifier.info(this, 3000 + (n++ % 50), name, "Máy con vừa tắt");
                }
            }
        }
        prefs.edit().putStringSet(KEY_ONLINE, now).putBoolean(KEY_ONLINE_SEEDED, true).apply();
    }

    @Override
    public void onDestroy() {
        running = false;
        if (worker != null) worker.interrupt();
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
