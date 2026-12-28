package vn.namlinh.shield.child;

import android.app.KeyguardManager;
import android.app.Notification;
import android.app.PendingIntent;
import android.app.Service;
import android.app.admin.DevicePolicyManager;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.os.Bundle;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.PowerManager;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.Date;
import java.util.Iterator;
import java.util.List;
import java.util.Locale;
import org.json.JSONArray;
import org.json.JSONObject;

/**
 * Dich vu chay nen (co thong bao thuong truc, dung chinh sach Google Play cho app giam sat tre em):
 * dem thoi gian dung, quyet dinh khoa/mo, dong bo voi relay, gui vi tri cho phu huynh.
 */
public class GuardService extends Service {
    static final int TICK_MS = 5000;
    static final int NOTIF_ID = 7;
    static volatile String currentPackage = "";
    private Handler handler;
    private Store st;
    private long lastSync = 0L;
    private long lastLocation = 0L;
    private boolean syncing = false;
    private final List<String> acks = new ArrayList<String>();

    public static void start(Context c) {
        c.startService(new Intent(c, GuardService.class));
    }

    @Override
    public void onCreate() {
        super.onCreate();
        st = new Store(this);
        handler = new Handler(Looper.getMainLooper());
        startForeground(NOTIF_ID, notification("Đang bảo vệ"));
        handler.post(tick);
        new Thread(new Runnable() {
            @Override
            public void run() {
                try { NewApps.scan(GuardService.this, st); } catch (Exception ignored) { }
            }
        }).start();
        lastAppScan = System.currentTimeMillis();
        try {
            appReceiver = NewApps.register(this, st);
        } catch (Exception ignored) { }
    }

    private android.content.BroadcastReceiver appReceiver;
    private long lastAppScan = 0L;

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        return START_STICKY;
    }

    @Override
    public IBinder onBind(Intent intent) { return null; }

    @Override
    public void onDestroy() {
        handler.removeCallbacks(tick);
        if (appReceiver != null) {
            try { unregisterReceiver(appReceiver); } catch (Exception ignored) { }
        }
        super.onDestroy();
    }

    private final Runnable tick = new Runnable() {
        @Override
        public void run() {
            try { step(); } catch (Exception ignored) { }
            handler.postDelayed(this, TICK_MS);
        }
    };

    private boolean screenInUse() {
        PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
        KeyguardManager km = (KeyguardManager) getSystemService(KEYGUARD_SERVICE);
        return pm.isInteractive() && !km.isKeyguardLocked();
    }

    private void step() {
        if (screenInUse() && !st.paused()) {
            String pkg = currentPackage;
            if (!pkg.equals(getPackageName())) st.addUsage(TICK_MS / 1000, pkg);
        }
        String state = st.state();
        GuardAccessibility.refresh(this);
        long left = st.remainingSeconds() / 60;
        String text;
        if (st.paused()) text = "Phụ huynh đang tạm tắt bảo vệ";
        else if (Rules.OK.equals(state)) text = "Còn " + left + " phút dùng máy hôm nay";
        else if (Rules.OUTSIDE.equals(state)) text = "Ngoài giờ được dùng máy";
        else if ("locked_by_parent".equals(state)) text = "Phụ huynh đã khóa máy";
        else text = "Đã hết giờ dùng máy hôm nay";
        if (!GuardAccessibility.enabled) text += " · Chưa bật Trợ năng";
        updateNotification(text);

        long now = System.currentTimeMillis();
        if (now - lastSync > 30000 && !syncing) {
            lastSync = now;
            syncing = true;
            new Thread(new Runnable() {
                @Override
                public void run() {
                    try { sync(); } catch (Exception ignored) { } finally { syncing = false; }
                }
            }).start();
        }
        if (now - lastLocation > 10 * 60 * 1000L && st.flag("share_location", true)) {
            lastLocation = now;
            requestLocation();
        }
    }

    // ---- Dong bo relay ----
    private void sync() throws Exception {
        long t = System.currentTimeMillis();
        if (t - lastAppScan > 10 * 60 * 1000L) {
            lastAppScan = t;
            try { NewApps.scan(this, st); } catch (Exception ignored) { }
        }
        NewApps.report(this, st);
        JSONObject status = new JSONObject();
        status.put("date", Store.today());
        status.put("used_minutes", st.usedSeconds() / 60);
        status.put("limit_minutes", st.limitMinutes() + st.bonusMinutes());
        status.put("state", st.state());
        status.put("snapshot", snapshot());
        JSONObject body = new JSONObject();
        body.put("status", status);
        JSONArray a = new JSONArray();
        synchronized (acks) { for (String id : acks) a.put(id); }
        body.put("acks", a);
        JSONObject resp;
        try {
            resp = Relay.post(st, "/api/device/sync", body);
        } catch (Relay.HttpError e) {
            if (e.code == 401) st.setLinked(false); // phu huynh chua them may nay
            return;
        }
        st.setLinked(resp.optBoolean("linked", true)); // may tu dang ky: chua lien ket den khi phu huynh quet QR
        synchronized (acks) { acks.clear(); }
        st.applyPolicy(resp.optJSONObject("policy"), resp.optInt("policy_version", 0));
        JSONArray cmds = resp.optJSONArray("commands");
        if (cmds == null) return;
        SharedPreferences p = st.prefs();
        String applied = p.getString("applied", "");
        for (int i = 0; i < cmds.length(); i++) {
            JSONObject c = cmds.getJSONObject(i);
            String id = c.optString("id");
            if (id.isEmpty()) continue;
            if (!applied.contains(id)) {
                String type = c.optString("type");
                if ("grant_minutes".equals(type)) {
                    int m = c.optInt("minutes", 0);
                    if (m >= 1 && m <= 240) st.addBonus(m);
                    st.clearParentLock();
                } else if ("lock_now".equals(type) || "emergency_lock".equals(type)) {
                    st.lockFor(60 * 60 * 1000L);
                    lockScreen();
                } else if ("emergency_unlock".equals(type)) {
                    st.clearParentLock();
                } else if ("allow_app".equals(type) || "deny_app".equals(type)) {
                    String pkg = c.optString("pkg");
                    if (!pkg.isEmpty()) st.decideApp(pkg, "allow_app".equals(type));
                }
                applied = (applied + "," + id);
                if (applied.length() > 4000) applied = applied.substring(applied.length() - 4000);
            }
            synchronized (acks) { acks.add(id); }
        }
        p.edit().putString("applied", applied).apply();
    }

    private JSONObject snapshot() throws Exception {
        JSONObject sn = new JSONObject();
        JSONObject apps = st.appSeconds();
        List<String> names = new ArrayList<String>();
        Iterator<String> it = apps.keys();
        while (it.hasNext()) names.add(it.next());
        final JSONObject fa = apps;
        Collections.sort(names, new Comparator<String>() {
            @Override
            public int compare(String x, String y) { return Long.compare(fa.optLong(y), fa.optLong(x)); }
        });
        JSONArray top = new JSONArray();
        PackageManager pm = getPackageManager();
        for (int i = 0; i < Math.min(10, names.size()); i++) {
            JSONObject o = new JSONObject();
            o.put("name", label(pm, names.get(i)));
            o.put("minutes", apps.optLong(names.get(i)) / 60);
            top.put(o);
        }
        sn.put("top_apps", top);
        if (!currentPackage.isEmpty()) sn.put("current_app", new JSONObject().put("name", label(pm, currentPackage)));
        JSONObject hits = new JSONObject(st.prefs().getString("hits_" + Store.today(), "{}"));
        JSONArray dns = new JSONArray();
        Iterator<String> hk = hits.keys();
        while (hk.hasNext() && dns.length() < 20) {
            String h = hk.next();
            JSONObject v = hits.getJSONObject(h);
            dns.put(new JSONObject().put("host", h).put("count", v.optInt("count"))
                    .put("first", v.optString("first")).put("last", v.optString("last")));
        }
        sn.put("dns_hits", dns);
        String loc = st.prefs().getString("last_location", "");
        if (!loc.isEmpty()) sn.put("location", new JSONObject(loc));
        sn.put("platform", "android");
        return sn;
    }

    static String label(PackageManager pm, String pkg) {
        try { return pm.getApplicationLabel(pm.getApplicationInfo(pkg, 0)).toString(); }
        catch (Exception e) { return pkg; }
    }

    /** DnsVpn goi khi chan mot ten mien: ghi so lan trong ngay (chi ten mien, khong ghi noi dung). */
    static synchronized void noteBlocked(Context c, String host) {
        try {
            Store s = new Store(c);
            String key = "hits_" + Store.today();
            JSONObject hits = new JSONObject(s.prefs().getString(key, "{}"));
            String hm = new SimpleDateFormat("HH:mm", Locale.ROOT).format(new Date());
            JSONObject v = hits.optJSONObject(host);
            if (v == null) {
                if (hits.length() >= 200) return;
                v = new JSONObject().put("count", 0).put("first", hm);
            }
            v.put("count", v.optInt("count") + 1).put("last", hm);
            hits.put(host, v);
            s.prefs().edit().putString(key, hits.toString()).apply();
        } catch (Exception ignored) { }
    }

    static void noteVpnOff(Context c) {
        new Store(c).prefs().edit().putLong("vpn_off_at", System.currentTimeMillis()).apply();
    }

    private void lockScreen() {
        try {
            DevicePolicyManager dpm = (DevicePolicyManager) getSystemService(DEVICE_POLICY_SERVICE);
            if (dpm.isAdminActive(new ComponentName(this, AdminReceiver.class))) dpm.lockNow();
        } catch (Exception ignored) { }
    }

    // ---- Vi tri (chi khi phu huynh bat, con thay thong bao thuong truc) ----
    private void requestLocation() {
        if (checkSelfPermission(android.Manifest.permission.ACCESS_FINE_LOCATION) != PackageManager.PERMISSION_GRANTED
                && checkSelfPermission(android.Manifest.permission.ACCESS_COARSE_LOCATION) != PackageManager.PERMISSION_GRANTED) {
            return;
        }
        final LocationManager lm = (LocationManager) getSystemService(LOCATION_SERVICE);
        String provider = lm.isProviderEnabled(LocationManager.NETWORK_PROVIDER) ? LocationManager.NETWORK_PROVIDER
                : (lm.isProviderEnabled(LocationManager.GPS_PROVIDER) ? LocationManager.GPS_PROVIDER : null);
        if (provider == null) return;
        try {
            lm.requestSingleUpdate(provider, new LocationListener() {
                @Override public void onLocationChanged(Location l) { saveLocation(l); }
                @Override public void onStatusChanged(String p, int s, Bundle b) { }
                @Override public void onProviderEnabled(String p) { }
                @Override public void onProviderDisabled(String p) { }
            }, Looper.getMainLooper());
        } catch (SecurityException ignored) { }
    }

    private void saveLocation(Location l) {
        try {
            JSONObject o = new JSONObject();
            o.put("lat", Math.round(l.getLatitude() * 1e5) / 1e5);
            o.put("lng", Math.round(l.getLongitude() * 1e5) / 1e5);
            o.put("acc", Math.round(l.getAccuracy()));
            o.put("at", new SimpleDateFormat("HH:mm dd/MM", Locale.ROOT).format(new Date(l.getTime())));
            st.prefs().edit().putString("last_location", o.toString()).apply();
        } catch (Exception ignored) { }
    }

    // ---- Thong bao thuong truc ----
    private Notification notification(String text) {
        PendingIntent pi = PendingIntent.getActivity(this, 0, new Intent(this, MainActivity.class), 0);
        return new Notification.Builder(this)
                .setContentTitle("Nam Linh Shield đang bảo vệ máy này")
                .setContentText(text)
                .setSmallIcon(android.R.drawable.ic_lock_idle_lock)
                .setOngoing(true)
                .setContentIntent(pi)
                .build();
    }

    private String lastText = "";

    private void updateNotification(String text) {
        if (text.equals(lastText)) return;
        lastText = text;
        android.app.NotificationManager nm = (android.app.NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        nm.notify(NOTIF_ID, notification(text));
    }
}
