package vn.namlinh.shield.child;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import org.json.JSONObject;

/**
 * Ung dung moi cai (thuong tu CH Play): khoa cho den khi phu huynh duyet, va bao ve app phu huynh.
 * Khong chan duoc luc bam Cai trong CH Play; chan ngay khi ung dung cai xong.
 */
final class NewApps {
    static final String PLAY_STORE = "com.android.vending";

    private NewApps() {}

    /** Dang ky nghe su kien cai ung dung (chay trong GuardService). */
    static BroadcastReceiver register(final Context c, final Store st) {
        BroadcastReceiver r = new BroadcastReceiver() {
            @Override
            public void onReceive(Context ctx, Intent i) {
                if (i.getBooleanExtra(Intent.EXTRA_REPLACING, false) || i.getData() == null) return;
                String pkg = i.getData().getSchemeSpecificPart();
                if (pkg != null && st.flag("apps_seeded", false)) onInstalled(ctx, st, pkg);
            }
        };
        IntentFilter f = new IntentFilter(Intent.ACTION_PACKAGE_ADDED);
        f.addDataScheme("package");
        c.registerReceiver(r, f);
        return r;
    }

    /** Ung dung mo duoc tu man hinh chinh (bo qua dich vu he thong, ban phim...). */
    static boolean launchable(Context c, String pkg) {
        try {
            return c.getPackageManager().getLaunchIntentForPackage(pkg) != null;
        } catch (Exception e) {
            return false;
        }
    }

    static String label(Context c, String pkg) {
        try {
            PackageManager pm = c.getPackageManager();
            return String.valueOf(pm.getApplicationLabel(pm.getApplicationInfo(pkg, 0)));
        } catch (Exception e) {
            return pkg;
        }
    }

    static void onInstalled(Context c, Store st, String pkg) {
        if (pkg.equals(c.getPackageName()) || GuardAccessibility.ALWAYS_ALLOWED.contains(pkg)) return;
        if (!st.flag("approve_new_apps", true) || !launchable(c, pkg)) return;
        if (st.approvedApps().contains(pkg) || st.deniedApps().contains(pkg)) return;
        st.addPendingApp(pkg);
        st.addUnsentApp(pkg);
    }

    /**
     * Quet ung dung da cai de bat nhung ung dung cai luc dich vu khong chay (vd. may tat).
     * Lan dau chi ghi nho danh sach hien co, khong khoa ung dung cu.
     */
    static void scan(Context c, Store st) {
        Set<String> now = new HashSet<String>();
        List<ApplicationInfo> apps = c.getPackageManager().getInstalledApplications(0);
        for (ApplicationInfo a : apps) now.add(a.packageName);
        Set<String> known = st.knownApps();
        if (!st.flag("apps_seeded", false)) {
            st.knownApps(now);
            st.setFlag("apps_seeded", true);
            return;
        }
        for (String pkg : now) if (!known.contains(pkg)) onInstalled(c, st, pkg);
        st.knownApps(now);
    }

    /** Gui cac yeu cau duyet chua gui duoc len relay. */
    static void report(Context c, Store st) {
        for (String pkg : st.unsentApps()) {
            if (!st.pendingApps().contains(pkg)) { st.removeUnsentApp(pkg); continue; }
            try {
                JSONObject b = new JSONObject();
                b.put("type", "app");
                b.put("pkg", pkg);
                b.put("label", label(c, pkg));
                Relay.post(st, "/api/device/request", b);
                st.removeUnsentApp(pkg);
            } catch (Exception e) {
                return; // mat mang: thu lai lan dong bo sau
            }
        }
    }

    /** Ung dung nay co bi khoa vi chua duoc duyet / bi tu choi / chan CH Play khong. Tra ve ly do hoac null. */
    static String blockReason(Store st, String pkg) {
        if (st.pendingApps().contains(pkg)) return "Ứng dụng mới đang chờ phụ huynh duyệt";
        if (st.deniedApps().contains(pkg)) return "Ứng dụng này đã bị phụ huynh chặn";
        if (PLAY_STORE.equals(pkg) && st.flag("block_play_store", false)) return "Phụ huynh đã chặn cửa hàng CH Play";
        return null;
    }
}
