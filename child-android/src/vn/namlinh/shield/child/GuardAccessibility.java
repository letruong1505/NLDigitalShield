package vn.namlinh.shield.child;

import android.accessibilityservice.AccessibilityService;
import android.content.Context;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.PixelFormat;
import android.net.Uri;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import org.json.JSONObject;

/**
 * Dich vu Tro nang: biet ung dung nao dang mo de
 * - dong ung dung bi chan, hien man hinh "Het gio" khi het gio/ngoai gio,
 * - khong cho tat bao ve trong Cai dat khi phu huynh chua mo khoa bang PIN.
 * Khong doc noi dung tin nhan hay man hinh cua ung dung khac; chi tim ten app minh trong Cai dat.
 */
public class GuardAccessibility extends AccessibilityService {
    static volatile boolean enabled = false;
    /** Cua so dang o tren cung (ke ca app Nam Linh), dung de quyet dinh hien man hinh het gio. */
    static volatile String topPackage = "";
    private static GuardAccessibility instance;
    private View overlay;
    private TextView overlayText;
    private Store st;
    private final Handler handler = new Handler(Looper.getMainLooper());

    /** Goi dien luon duoc phep, ke ca khi het gio. */
    static final Set<String> ALWAYS_ALLOWED = new HashSet<String>(Arrays.asList(
            "com.android.dialer", "com.google.android.dialer", "com.samsung.android.dialer",
            "com.android.phone", "com.android.server.telecom", "com.android.incallui",
            "com.samsung.android.incallui", "com.android.emergency", "com.google.android.apps.safetyhub"));

    static final Set<String> SETTINGS = new HashSet<String>(Arrays.asList(
            "com.android.settings", "com.samsung.android.settings", "com.miui.securitycenter",
            "com.coloros.safecenter", "com.android.packageinstaller", "com.google.android.packageinstaller",
            "com.samsung.android.packageinstaller", "com.oplus.safecenter", "com.vivo.permissionmanager"));

    @Override
    protected void onServiceConnected() {
        super.onServiceConnected();
        instance = this;
        enabled = true;
        st = new Store(this);
        GuardService.start(this);
    }

    @Override
    public void onDestroy() {
        enabled = false;
        instance = null;
        hideOverlay();
        super.onDestroy();
    }

    @Override
    public void onInterrupt() { }

    @Override
    public void onAccessibilityEvent(AccessibilityEvent e) {
        if (e == null || e.getPackageName() == null) return;
        int t = e.getEventType();
        String pkg = e.getPackageName().toString();
        if (t == AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED) {
            if (!pkg.equals("com.android.systemui")) {
                topPackage = pkg;
                if (!pkg.equals(getPackageName())) GuardService.currentPackage = pkg;
            }
            decide(pkg);
        } else if (t == AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED && SETTINGS.contains(pkg)) {
            guardSettings(pkg);
        }
    }

    private void decide(String pkg) {
        if (st == null || st.paused()) { hideOverlay(); return; }
        if (SETTINGS.contains(pkg)) guardSettings(pkg);
        String why = NewApps.blockReason(st, pkg);
        if (why == null && (st.blockedApps().contains(pkg) || Rules.nameBlocked(labelOf(pkg), pkg, st.blockedNames()))) {
            why = "Ứng dụng này đã bị phụ huynh chặn";
        }
        if (why != null && !ALWAYS_ALLOWED.contains(pkg) && !SETTINGS.contains(pkg) && !pkg.equals(getPackageName())) {
            performGlobalAction(GLOBAL_ACTION_HOME);
            Toast.makeText(this, why, Toast.LENGTH_SHORT).show();
        }
        update();
    }

    private final java.util.Map<String, String> labels = new java.util.HashMap<String, String>();

    private String labelOf(String pkg) {
        String l = labels.get(pkg);
        if (l != null) return l;
        try {
            android.content.pm.PackageManager pm = getPackageManager();
            l = String.valueOf(pm.getApplicationLabel(pm.getApplicationInfo(pkg, 0)));
        } catch (Exception e) {
            l = "";
        }
        labels.put(pkg, l);
        return l;
    }

    /** Khong cho tat Tro nang, go app hay tat quan tri thiet bi cua Nam Linh khi chua mo khoa PIN. */
    private void guardSettings(String pkg) {
        if (st == null || st.paused()) return;
        AccessibilityNodeInfo root = getRootInActiveWindow();
        if (root == null) return;
        List<AccessibilityNodeInfo> hits = root.findAccessibilityNodeInfosByText("Nam Linh Shield");
        if (hits != null && !hits.isEmpty()) {
            performGlobalAction(GLOBAL_ACTION_BACK);
            performGlobalAction(GLOBAL_ACTION_HOME);
            Toast.makeText(this, "Cần mã PIN phụ huynh để thay đổi Nam Linh Shield", Toast.LENGTH_LONG).show();
        }
    }

    static void refresh(Context c) {
        final GuardAccessibility a = instance;
        if (a != null) a.handler.post(new Runnable() {
            @Override
            public void run() { a.update(); }
        });
    }

    private void update() {
        if (st == null) return;
        String state = st.state();
        String top = topPackage;
        boolean block = !st.paused() && !Rules.OK.equals(state)
                && !ALWAYS_ALLOWED.contains(top) && !top.equals(getPackageName());
        if (block) showOverlay(state); else hideOverlay();
    }

    private void showOverlay(String state) {
        String msg;
        if (Rules.OUTSIDE.equals(state)) msg = "Bây giờ ngoài giờ được dùng máy.\nCon nghỉ ngơi nhé.";
        else if ("locked_by_parent".equals(state)) msg = "Phụ huynh đã khóa máy.";
        else msg = "Con đã dùng hết thời gian hôm nay.";
        if (overlay != null) { overlayText.setText(msg); return; }
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setGravity(Gravity.CENTER);
        box.setBackgroundColor(Color.parseColor("#EFF6FF"));
        box.setPadding(48, 48, 48, 48);
        TextView title = new TextView(this);
        title.setText("Nam Linh Shield");
        title.setTextColor(Color.parseColor("#2563EB"));
        title.setTextSize(26);
        title.setGravity(Gravity.CENTER);
        box.addView(title);
        overlayText = new TextView(this);
        overlayText.setText(msg);
        overlayText.setTextColor(Color.parseColor("#1E293B"));
        overlayText.setTextSize(20);
        overlayText.setGravity(Gravity.CENTER);
        overlayText.setPadding(0, 32, 0, 32);
        box.addView(overlayText);
        Button ask = new Button(this);
        ask.setText("Xin thêm 15 phút");
        ask.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) { askMinutes(15); }
        });
        box.addView(ask);
        Button call = new Button(this);
        call.setText("Gọi điện");
        call.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                topPackage = "com.android.dialer";
                hideOverlay();
                Intent i = new Intent(Intent.ACTION_DIAL, Uri.parse("tel:"));
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(i);
            }
        });
        box.addView(call);
        Button app = new Button(this);
        app.setText("Mở Nam Linh Shield (phụ huynh)");
        app.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                topPackage = getPackageName();
                hideOverlay();
                Intent i = new Intent(GuardAccessibility.this, MainActivity.class);
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(i);
            }
        });
        box.addView(app);
        WindowManager.LayoutParams lp = new WindowManager.LayoutParams(
                WindowManager.LayoutParams.MATCH_PARENT, WindowManager.LayoutParams.MATCH_PARENT,
                WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY,
                WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN, PixelFormat.OPAQUE);
        try {
            ((WindowManager) getSystemService(WINDOW_SERVICE)).addView(box, lp);
            overlay = box;
        } catch (Exception ignored) { }
    }

    private void hideOverlay() {
        if (overlay == null) return;
        try { ((WindowManager) getSystemService(WINDOW_SERVICE)).removeView(overlay); } catch (Exception ignored) { }
        overlay = null;
    }

    private void askMinutes(final int minutes) {
        new Thread(new Runnable() {
            @Override
            public void run() {
                String text;
                try {
                    Relay.post(st, "/api/device/request", new JSONObject().put("minutes", minutes));
                    text = "Đã gửi. Chờ phụ huynh duyệt trên điện thoại.";
                } catch (Exception e) {
                    text = st.linked() ? "Chưa gửi được, kiểm tra mạng." : "Máy chưa liên kết với điện thoại phụ huynh.";
                }
                final String t = text;
                handler.post(new Runnable() {
                    @Override
                    public void run() { Toast.makeText(GuardAccessibility.this, t, Toast.LENGTH_LONG).show(); }
                });
            }
        }).start();
    }
}
