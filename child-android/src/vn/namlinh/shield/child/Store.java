package vn.namlinh.shield.child;

import android.content.Context;
import android.content.SharedPreferences;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.text.SimpleDateFormat;
import java.util.Calendar;
import java.util.Date;
import java.util.HashSet;
import java.util.Locale;
import java.util.Set;
import org.json.JSONArray;
import org.json.JSONObject;

/** Luu cai dat va so lieu trong SharedPreferences (chi app nay doc duoc). */
public final class Store {
    public static final String RELAY = "https://namlinh-shield-relay.namlinh.workers.dev";
    private static final String NAME = "nls_child";
    private final SharedPreferences p;

    public Store(Context c) {
        p = c.getApplicationContext().getSharedPreferences(NAME, Context.MODE_PRIVATE);
    }

    public SharedPreferences prefs() { return p; }

    // ---- PIN phu huynh ----
    public boolean hasPin() { return !p.getString("pin_hash", "").isEmpty(); }

    public void setPin(String pin) {
        String salt = Long.toHexString(new SecureRandom().nextLong());
        p.edit().putString("pin_salt", salt).putString("pin_hash", sha256(salt + ":" + pin)).apply();
    }

    public boolean checkPin(String pin) {
        String salt = p.getString("pin_salt", "");
        return !salt.isEmpty() && sha256(salt + ":" + pin).equals(p.getString("pin_hash", ""));
    }

    /** Phu huynh tam tat bao ve (de doi cai dat he thong) den thoi diem nay. */
    public long pausedUntil() { return p.getLong("paused_until", 0L); }

    public void pauseFor(long ms) { p.edit().putLong("paused_until", System.currentTimeMillis() + ms).apply(); }

    public boolean paused() { return System.currentTimeMillis() < pausedUntil(); }

    // ---- Thiet bi tren relay ----
    public String deviceId() {
        String id = p.getString("device_id", "");
        if (id.isEmpty()) {
            byte[] b = new byte[6];
            new SecureRandom().nextBytes(b);
            StringBuilder sb = new StringBuilder("dev-");
            for (byte x : b) sb.append(String.format(Locale.ROOT, "%02x", x & 0xFF));
            id = sb.toString();
            byte[] s = new byte[32];
            new SecureRandom().nextBytes(s);
            StringBuilder sec = new StringBuilder();
            for (byte x : s) sec.append(String.format(Locale.ROOT, "%02x", x & 0xFF));
            p.edit().putString("device_id", id).putString("secret", sec.toString()).apply();
        }
        return id;
    }

    public String secret() { deviceId(); return p.getString("secret", ""); }

    public String relay() { return p.getString("relay", RELAY); }

    /** Khoa go cai dat (giong may tinh) de app phu huynh luu khi ghep bang QR. */
    public String uninstallKey() {
        String k = p.getString("uninstall_key", "");
        if (k.isEmpty()) {
            String abc = "23456789ABCDEFGHJKMNPQRSTUVWXYZ";
            SecureRandom r = new SecureRandom();
            StringBuilder sb = new StringBuilder();
            for (int i = 0; i < 8; i++) {
                if (i == 4) sb.append('-');
                sb.append(abc.charAt(r.nextInt(abc.length())));
            }
            k = sb.toString();
            p.edit().putString("uninstall_key", k).apply();
        }
        return k;
    }

    public boolean linked() { return p.getBoolean("linked", false); }

    public void setLinked(boolean v) { p.edit().putBoolean("linked", v).apply(); }

    public String childName() { return p.getString("child_name", "Điện thoại của con"); }

    // ---- Cai dat ----
    public int limitMinutes() { return p.getInt("limit", 120); }
    public String start() { return p.getString("start", "07:00"); }
    public String end() { return p.getString("end", "21:00"); }
    public boolean flag(String key, boolean def) { return p.getBoolean(key, def); }

    public void saveSettings(int limit, String start, String end) {
        p.edit().putInt("limit", limit).putString("start", start).putString("end", end).apply();
    }

    public void setFlag(String key, boolean v) { p.edit().putBoolean(key, v).apply(); }

    public Set<String> blockedApps() { return new HashSet<String>(p.getStringSet("blocked_apps", new HashSet<String>())); }

    public void setBlockedApps(Set<String> s) { p.edit().putStringSet("blocked_apps", new HashSet<String>(s)).apply(); }

    // ---- Ung dung moi cai cho duyet ----
    private Set<String> set(String key) { return new HashSet<String>(p.getStringSet(key, new HashSet<String>())); }

    private void put(String key, Set<String> v) { p.edit().putStringSet(key, new HashSet<String>(v)).apply(); }

    public Set<String> knownApps() { return set("known_apps"); }

    public void knownApps(Set<String> v) { put("known_apps", v); }

    public Set<String> pendingApps() { return set("pending_apps"); }

    public Set<String> deniedApps() { return set("denied_apps"); }

    public Set<String> approvedApps() { return set("approved_apps"); }

    public Set<String> unsentApps() { return set("unsent_apps"); }

    public synchronized void addPendingApp(String pkg) { Set<String> s = pendingApps(); s.add(pkg); put("pending_apps", s); }

    public synchronized void addUnsentApp(String pkg) { Set<String> s = unsentApps(); s.add(pkg); put("unsent_apps", s); }

    public synchronized void removeUnsentApp(String pkg) { Set<String> s = unsentApps(); s.remove(pkg); put("unsent_apps", s); }

    /** Phu huynh cho phep (true) hoac chan (false) mot ung dung moi. */
    public synchronized void decideApp(String pkg, boolean allow) {
        Set<String> pend = pendingApps(); pend.remove(pkg); put("pending_apps", pend);
        Set<String> ok = approvedApps(); Set<String> no = deniedApps();
        if (allow) { ok.add(pkg); no.remove(pkg); } else { no.add(pkg); ok.remove(pkg); }
        put("approved_apps", ok);
        put("denied_apps", no);
    }

    public Set<String> blockedNames() { return new HashSet<String>(p.getStringSet("blocked_names", new HashSet<String>())); }

    public Set<String> blockedSites() { return new HashSet<String>(p.getStringSet("blocked_sites", new HashSet<String>())); }

    /** Ap chinh sach tu app phu huynh (qua relay). Chi ap khi phien ban moi hon. */
    public boolean applyPolicy(JSONObject policy, int version) {
        if (policy == null || version <= p.getInt("policy_version", 0)) return false;
        SharedPreferences.Editor e = p.edit();
        e.putInt("policy_version", version);
        e.putInt("limit", policy.optInt("daily_limit_minutes", limitMinutes()));
        String s = policy.optString("start", start());
        String en = policy.optString("end", end());
        if (Rules.parseHm(s) >= 0) e.putString("start", s);
        if (Rules.parseHm(en) >= 0) e.putString("end", en);
        e.putBoolean("block_youtube", policy.optBoolean("block_youtube", flag("block_youtube", false)));
        e.putBoolean("block_gambling", policy.optBoolean("block_gambling", true));
        Set<String> sites = new HashSet<String>();
        JSONArray arr = policy.optJSONArray("blocked_sites");
        if (arr != null) for (int i = 0; i < arr.length(); i++) sites.add(arr.optString(i).toLowerCase(Locale.ROOT));
        e.putStringSet("blocked_sites", sites);
        String[] cats = {"block_adult", "block_social", "block_video", "block_game_web", "safe_search", "block_shorts",
                "approve_new_apps", "block_play_store"};
        for (String k : cats) if (policy.has(k)) e.putBoolean(k, policy.optBoolean(k));
        Set<String> names = new HashSet<String>();
        JSONArray na = policy.optJSONArray("blocked_names");
        if (na != null) for (int i = 0; i < na.length(); i++) names.add(na.optString(i));
        e.putStringSet("blocked_names", names);
        e.apply();
        return true;
    }

    // ---- Thoi gian da dung hom nay ----
    public static String today() {
        return new SimpleDateFormat("yyyy-MM-dd", Locale.ROOT).format(new Date());
    }

    private void rollDay() {
        String t = today();
        if (!t.equals(p.getString("day", ""))) {
            p.edit().putString("day", t).putLong("used", 0L).putInt("bonus", 0).putString("apps", "{}").apply();
        }
    }

    public long usedSeconds() { rollDay(); return p.getLong("used", 0L); }

    public int bonusMinutes() { rollDay(); return p.getInt("bonus", 0); }

    public void addBonus(int minutes) { rollDay(); p.edit().putInt("bonus", bonusMinutes() + minutes).apply(); }

    public void addUsage(long seconds, String pkg) {
        rollDay();
        SharedPreferences.Editor e = p.edit().putLong("used", p.getLong("used", 0L) + seconds);
        if (pkg != null && !pkg.isEmpty()) {
            try {
                JSONObject apps = new JSONObject(p.getString("apps", "{}"));
                apps.put(pkg, apps.optLong(pkg, 0L) + seconds);
                e.putString("apps", apps.toString());
            } catch (Exception ignored) {
                // so lieu ung dung chi de bao cao, loi thi bo qua
            }
        }
        e.apply();
    }

    public JSONObject appSeconds() {
        rollDay();
        try { return new JSONObject(p.getString("apps", "{}")); } catch (Exception e) { return new JSONObject(); }
    }

    public String state() {
        Calendar c = Calendar.getInstance();
        int m = c.get(Calendar.HOUR_OF_DAY) * 60 + c.get(Calendar.MINUTE);
        if (p.getLong("lock_until", 0L) > System.currentTimeMillis()) return "locked_by_parent";
        return Rules.decide(m, start(), end(), limitMinutes(), bonusMinutes(), usedSeconds());
    }

    public void lockFor(long ms) { p.edit().putLong("lock_until", System.currentTimeMillis() + ms).apply(); }

    public void clearParentLock() { p.edit().putLong("lock_until", 0L).apply(); }

    public long remainingSeconds() {
        return Rules.remainingSeconds(limitMinutes(), bonusMinutes(), usedSeconds());
    }

    static String sha256(String s) {
        try {
            byte[] d = MessageDigest.getInstance("SHA-256").digest(s.getBytes("UTF-8"));
            StringBuilder sb = new StringBuilder();
            for (byte b : d) sb.append(String.format(Locale.ROOT, "%02x", b & 0xFF));
            return sb.toString();
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
    }
}
