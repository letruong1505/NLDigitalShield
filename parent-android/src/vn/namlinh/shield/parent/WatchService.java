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
                    Notifier.request(this, 1000 + (n++ % 50), p.device, p.minutes);
                    seen.add(p.id);
                }
            }
            // Chi giu id dang cho duyet. Yeu cau da duyet/tu choi bien mat, neu xin lai se co id moi.
            prefs.edit().putStringSet(KEY_SEEN, current).apply();
            checkNewGames(prefs, json);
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
