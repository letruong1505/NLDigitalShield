package vn.namlinh.shield.parent;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.Dialog;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.DialogInterface;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.ColorDrawable;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.os.Handler;
import android.text.Editable;
import android.text.InputType;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.view.WindowManager;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.CompoundButton;
import android.widget.ScrollView;
import android.widget.Switch;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;

/** App phu huynh: 4 tab (Tong quan, Bao ve, Thong bao, Cai dat). Logic gui lenh va ghep may giu nguyen. */
public class MainActivity extends Activity {
    private static final String PREFS = "nls_parent";
    private static final String KEY_SECRET = "secret";
    private static final String KEY_RELAY = "relay_url";
    private static final String KEY_TOKEN = "parent_token";
    private static final String KEY_UNINSTALL = "uninstall_key";
    private static final String KEY_PAIRED_DEVICE = "paired_device_id";
    private static final String KEY_LAST_RESET = "last_reset_request_id";
    /** Relay mac dinh, phu huynh khong can nhap. */
    static final String DEFAULT_RELAY = "https://namlinh-shield-relay.namlinh.workers.dev";
    private static final int MAX_GAME_LINES = 30;
    private static final int MAX_HOSTS = 8;
    private static final int MAX_APPS = 5;
    private static final int REQ_QR = 7;
    private static final long REFRESH_GAP_MS = 60000L;
    /** Ma khan cap doi moi 5 phut. */
    private static final int EMERGENCY_WINDOW = 300;

    private static final int TAB_OVERVIEW = 0;
    private static final int TAB_PROTECT = 1;
    private static final int TAB_NOTICE = 2;
    private static final int TAB_SETTINGS = 3;
    private static final String[] TAB_NAMES = {"Tổng quan", "Bảo vệ", "Thông báo", "Cài đặt"};

    private interface Action {
        void run();
    }

    private LinearLayout pageBox;
    private ScrollView scroll;
    private TextView headerSub;
    private final TextView[] tabViews = new TextView[4];
    private final View[] tabBars = new View[4];
    private int tab = TAB_OVERVIEW;
    private String lastJson = null;
    private long lastLoad = 0;
    private final Handler handler = new Handler();

    // Chi co khi dang o tab Cai dat
    private TextView codeView;
    private TextView countdownView;
    private TextView uninstallKeyView;
    private LinearLayout connectionBox;
    private EditText uninstallKeyInput;
    private EditText relayInput;
    private EditText tokenInput;

    // Tờ khóa khẩn cấp
    private Dialog emDialog;
    private TextView emCode;
    private TextView emCountdown;
    private LinearLayout emTrack;

    private final Runnable tick = new Runnable() {
        @Override
        public void run() {
            refreshCode();
            updateEmergency();
            handler.postDelayed(this, 500);
        }
    };

    // ---- Tien ich giao dien ----

    private SharedPreferences prefs() {
        return getSharedPreferences(PREFS, MODE_PRIVATE);
    }

    private int dp(int v) {
        return Theme.dp(this, v);
    }

    private View.OnClickListener on(final Action a) {
        return new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                a.run();
            }
        };
    }

    private LinearLayout vbox() {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        return l;
    }

    private LinearLayout hbox() {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.HORIZONTAL);
        return l;
    }

    private LinearLayout.LayoutParams matchWrap(int top) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        lp.setMargins(0, dp(top), 0, 0);
        return lp;
    }

    private LinearLayout.LayoutParams weighted(float w) {
        return new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, w);
    }

    /** The trang trang, bo goc, khong vien: khoi co ban cua moi nhom. */
    private LinearLayout card(int top) {
        LinearLayout c = vbox();
        c.setBackground(Theme.rounded(Theme.card(this), 20, this));
        c.setPadding(dp(18), dp(16), dp(18), dp(16));
        c.setElevation(dp(1));
        c.setLayoutParams(matchWrap(top));
        return c;
    }

    private LinearLayout emptyCard(String msg, int top) {
        LinearLayout c = card(top);
        c.addView(muted(msg));
        return c;
    }

    private TextView text(String s, int sp, int color, boolean bold) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextSize(sp);
        t.setTextColor(color);
        if (bold) t.setTypeface(Typeface.DEFAULT_BOLD);
        return t;
    }

    private TextView title(String s) {
        return text(s, 16, Theme.text(this), true);
    }

    private TextView muted(String s) {
        TextView t = text(s, 13, Theme.muted(this), false);
        t.setPadding(0, dp(2), 0, dp(2));
        return t;
    }

    /** Nhan nho viet hoa phia tren moi nhom. */
    private TextView sectionLabel(String s) {
        TextView t = text(s.toUpperCase(Locale.ROOT), 12, Theme.muted(this), true);
        t.setLetterSpacing(0.06f);
        t.setPadding(dp(4), dp(18), 0, dp(8));
        return t;
    }

    /** Nhan nho, khong co khoang cach tren. */
    private TextView miniLabel(String s) {
        TextView t = text(s.toUpperCase(Locale.ROOT), 11, Theme.muted(this), true);
        t.setLetterSpacing(0.06f);
        return t;
    }

    /** Nhan trang thai dang vien tron. */
    private TextView pill(String s, int fg, int bg) {
        TextView t = text(s, 12, fg, true);
        t.setPadding(dp(10), dp(5), dp(10), dp(5));
        t.setBackground(Theme.rounded(bg, 999, this));
        return t;
    }

    private int softOf(int color) {
        return (color & 0x00FFFFFF) | 0x1F000000;
    }

    /** Nut chinh (fill) hoac nut vien (outlined). */
    private TextView actionButton(String s, int color, int textColor, boolean outlined, View.OnClickListener l) {
        TextView b = text(s, 15, textColor, true);
        b.setGravity(Gravity.CENTER);
        b.setMinHeight(dp(50));
        b.setBackground(outlined ? Theme.outlined(color, 16, this) : Theme.rounded(color, 16, this));
        b.setOnClickListener(l);
        return b;
    }

    /** Hai phan tu canh nhau, cach nhau 10dp. */
    private LinearLayout pair(View a, View b, int top) {
        LinearLayout r = hbox();
        r.setLayoutParams(matchWrap(top));
        LinearLayout.LayoutParams la = weighted(1f);
        la.setMargins(0, 0, dp(5), 0);
        LinearLayout.LayoutParams lb = weighted(1f);
        lb.setMargins(dp(5), 0, 0, 0);
        a.setLayoutParams(la);
        b.setLayoutParams(lb);
        r.addView(a);
        r.addView(b);
        return r;
    }

    /** Thanh tien do: phan dau mau color, phan con lai la nen. */
    private LinearLayout ratioBar(float ratio, int color) {
        float r = Math.max(0f, Math.min(1f, ratio));
        LinearLayout track = hbox();
        track.setBackground(Theme.rounded(Theme.line(this), 999, this));
        LinearLayout.LayoutParams tp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, dp(8));
        tp.setMargins(0, dp(12), 0, 0);
        track.setLayoutParams(tp);
        View fill = new View(this);
        fill.setBackground(Theme.rounded(color, 999, this));
        fill.setLayoutParams(new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.MATCH_PARENT, r));
        View rest = new View(this);
        rest.setLayoutParams(new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.MATCH_PARENT, 1f - r));
        track.addView(fill);
        track.addView(rest);
        return track;
    }

    private LinearLayout statTile(String label, String value, String sub) {
        LinearLayout t = card(0);
        t.setPadding(dp(14), dp(14), dp(14), dp(14));
        t.addView(miniLabel(label));
        t.addView(text(value, 26, Theme.text(this), true));
        t.addView(muted(sub));
        return t;
    }

    private static String stateLabel(String state) {
        if ("locked".equals(state)) return "Đã khóa";
        if ("warn".equals(state)) return "Sắp hết giờ";
        if ("ok".equals(state) || "active".equals(state)) return "Đang dùng được";
        if ("limit_reached".equals(state)) return "Hết giờ dùng";
        if ("outside_hours".equals(state)) return "Ngoài giờ cho phép";
        if ("exhausted".equals(state)) return "Hết giờ dùng";
        if (state == null || state.isEmpty()) return "Chưa rõ";
        return state;
    }

    private int stateColor(String state) {
        if ("locked".equals(state) || "exhausted".equals(state) || "limit_reached".equals(state)) return Theme.DANGER;
        if ("warn".equals(state) || "outside_hours".equals(state)) return Theme.AMBER;
        return Theme.OK;
    }

    private static String timeOf(long ms) {
        return new SimpleDateFormat("HH:mm dd/MM", Locale.US).format(new Date(ms));
    }

    private static String timeNow() {
        return new SimpleDateFormat("HH:mm", Locale.US).format(new Date());
    }

    private String versionName() {
        try {
            return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
        } catch (Exception e) {
            return "?";
        }
    }

    // ---- Vong doi ----

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        Notifier.ensureChannels(this);
        if (android.os.Build.VERSION.SDK_INT >= 23) {
            requestPermissions(new String[] {"android.permission.POST_NOTIFICATIONS"}, 1);
        }
        if (prefs().getString(KEY_RELAY, "").isEmpty()) {
            prefs().edit().putString(KEY_RELAY, DEFAULT_RELAY).apply();
        }

        LinearLayout root = vbox();
        root.setBackgroundColor(Theme.bg(this));
        root.addView(buildHeader());

        scroll = new ScrollView(this);
        scroll.setBackgroundColor(Theme.bg(this));
        pageBox = vbox();
        pageBox.setPadding(dp(16), dp(4), dp(16), dp(24));
        scroll.addView(pageBox);
        root.addView(scroll, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));

        root.addView(buildNav());
        setContentView(root);
        selectTab(TAB_OVERVIEW);
        UpdateChecker.check(this, false);
    }

    private LinearLayout buildHeader() {
        LinearLayout header = hbox();
        header.setGravity(Gravity.CENTER_VERTICAL);
        header.setPadding(dp(20), dp(30), dp(16), dp(12));
        LinearLayout titles = vbox();
        titles.setLayoutParams(weighted(1f));
        titles.addView(text("Nam Linh Shield", 22, Theme.text(this), true));
        headerSub = muted("Đang tải...");
        headerSub.setPadding(0, dp(2), 0, 0);
        titles.addView(headerSub);
        header.addView(titles);
        TextView refresh = text("Làm mới", 13, Theme.PRIMARY, true);
        refresh.setPadding(dp(14), dp(9), dp(14), dp(9));
        refresh.setBackground(Theme.outlined(Theme.PRIMARY, 999, this));
        refresh.setOnClickListener(on(new Action() {
            @Override
            public void run() {
                loadDevices(true);
            }
        }));
        header.addView(refresh);
        return header;
    }

    private LinearLayout buildNav() {
        LinearLayout nav = hbox();
        nav.setBackgroundColor(Theme.card(this));
        nav.setPadding(dp(4), dp(6), dp(4), dp(20));
        for (int i = 0; i < TAB_NAMES.length; i++) {
            final int idx = i;
            LinearLayout item = vbox();
            item.setGravity(Gravity.CENTER_HORIZONTAL);
            item.setLayoutParams(weighted(1f));
            View bar = new View(this);
            bar.setLayoutParams(new LinearLayout.LayoutParams(dp(28), dp(3)));
            tabBars[i] = bar;
            TextView label = text(TAB_NAMES[i], 12, Theme.muted(this), false);
            label.setPadding(0, dp(6), 0, 0);
            tabViews[i] = label;
            item.addView(bar);
            item.addView(label);
            item.setOnClickListener(on(new Action() {
                @Override
                public void run() {
                    selectTab(idx);
                }
            }));
            nav.addView(item);
        }
        return nav;
    }

    private void selectTab(int t) {
        tab = t;
        for (int i = 0; i < tabViews.length; i++) {
            boolean on = i == t;
            tabViews[i].setTextColor(on ? Theme.PRIMARY : Theme.muted(this));
            tabViews[i].setTypeface(on ? Typeface.DEFAULT_BOLD : Typeface.DEFAULT);
            tabBars[i].setBackground(on ? Theme.rounded(Theme.PRIMARY, 2, this) : null);
        }
        // Cac o chi co o tab Cai dat, de vong cap nhat khong ghi vao view da bo
        codeView = null;
        countdownView = null;
        uninstallKeyView = null;
        connectionBox = null;
        uninstallKeyInput = null;
        relayInput = null;
        tokenInput = null;
        scroll.scrollTo(0, 0);
        switch (t) {
            case TAB_PROTECT:
                renderProtect();
                break;
            case TAB_NOTICE:
                renderNotice();
                break;
            case TAB_SETTINGS:
                renderSettings();
                break;
            default:
                renderOverview();
                break;
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == REQ_QR && resultCode == RESULT_OK && data != null) {
            pairFromPayload(data.getStringExtra(QrScanActivity.EXTRA_PAYLOAD));
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        handler.post(tick);
        if (System.currentTimeMillis() - lastLoad > REFRESH_GAP_MS) {
            loadDevices(false);
        }
    }

    @Override
    protected void onPause() {
        super.onPause();
        handler.removeCallbacks(tick);
        if (emDialog != null && emDialog.isShowing()) emDialog.dismiss();
    }

    // ---- Ma TOTP va ma khan cap ----

    private void refreshCode() {
        if (uninstallKeyView != null) {
            String uk = prefs().getString(KEY_UNINSTALL, "");
            uninstallKeyView.setText(uk.isEmpty() ? "Chưa có khóa" : uk);
        }
        if (codeView == null || countdownView == null) return;
        String secret = prefs().getString(KEY_SECRET, "");
        if (secret.isEmpty()) {
            codeView.setText("------");
            countdownView.setText("Chưa có khóa TOTP. Quét mã QR để ghép.");
            return;
        }
        long now = System.currentTimeMillis() / 1000L;
        try {
            codeView.setText(Totp.code(secret, now));
            countdownView.setText("Đổi sau " + Totp.secondsLeft(now) + " giây");
        } catch (Exception e) {
            codeView.setText("------");
            countdownView.setText("Khóa TOTP không hợp lệ");
        }
    }

    /** Tờ khóa khẩn cấp: mã 8 số đổi mỗi 5 phút, cập nhật theo nhịp tick. */
    private void showEmergencySheet(final String deviceId, String deviceName) {
        final String secret = prefs().getString(KEY_SECRET, "");
        if (secret.isEmpty()) {
            Toast.makeText(this, "Chưa có khóa bí mật. Hãy ghép lại điện thoại bằng QR.", Toast.LENGTH_LONG).show();
            return;
        }
        final Dialog dlg = new Dialog(this);
        dlg.requestWindowFeature(Window.FEATURE_NO_TITLE);

        LinearLayout sheet = vbox();
        sheet.setPadding(dp(20), dp(12), dp(20), dp(24));
        GradientDrawable sheetBg = new GradientDrawable();
        sheetBg.setColor(Theme.card(this));
        float r = dp(28);
        sheetBg.setCornerRadii(new float[] {r, r, r, r, 0, 0, 0, 0});
        sheet.setBackground(sheetBg);

        View handle = new View(this);
        handle.setBackground(Theme.rounded(Theme.line(this), 999, this));
        LinearLayout.LayoutParams hp = new LinearLayout.LayoutParams(dp(44), dp(5));
        hp.gravity = Gravity.CENTER_HORIZONTAL;
        hp.bottomMargin = dp(16);
        sheet.addView(handle, hp);

        sheet.addView(text("Mã khẩn cấp", 20, Theme.text(this), true));
        TextView desc = muted("Nhập mã này trên màn hình khóa của " + deviceName
                + " để vào máy. Mã đổi mỗi 5 phút.");
        desc.setLineSpacing(dp(2), 1f);
        sheet.addView(desc);

        LinearLayout box = vbox();
        box.setGravity(Gravity.CENTER_HORIZONTAL);
        box.setBackground(Theme.rounded(Theme.surface(this), 20, this));
        box.setPadding(dp(16), dp(18), dp(16), dp(18));
        box.addView(miniLabel("Mã hiện tại"));
        emCode = text("--------", 34, Theme.PRIMARY, true);
        emCode.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);
        emCode.setPadding(0, dp(8), 0, 0);
        box.addView(emCode);
        emCountdown = text("", 14, Theme.AMBER, true);
        emCountdown.setPadding(0, dp(10), 0, 0);
        box.addView(emCountdown);
        emTrack = ratioBar(1f, Theme.AMBER);
        box.addView(emTrack);
        LinearLayout.LayoutParams bp = matchWrap(16);
        sheet.addView(box, bp);

        sheet.addView(step("1", "Con chọn người dùng và nhập mã vào ô mật khẩu."), matchWrap(16));
        sheet.addView(step("2", "Khi mở được máy, bấm Mở khóa để khôi phục mật khẩu cũ."), matchWrap(12));

        final Dialog self = dlg;
        sheet.addView(pair(
                actionButton("Sao chép mã", Theme.muted(this), Theme.text(this), true, on(new Action() {
                    @Override
                    public void run() {
                        ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
                        if (cm != null && emCode != null) {
                            cm.setPrimaryClip(ClipData.newPlainText("Mã khẩn cấp",
                                    emCode.getText().toString().replace(" ", "")));
                            Toast.makeText(MainActivity.this, "Đã sao chép mã", Toast.LENGTH_SHORT).show();
                        }
                    }
                })),
                actionButton("Mở khóa", Theme.OK, 0xFFFFFFFF, false, on(new Action() {
                    @Override
                    public void run() {
                        sendCommand(deviceId, "emergency_unlock", 0);
                        self.dismiss();
                    }
                })), 16));

        TextView close = text("Đóng", 14, Theme.muted(this), true);
        close.setGravity(Gravity.CENTER);
        close.setPadding(0, dp(14), 0, 0);
        close.setOnClickListener(on(new Action() {
            @Override
            public void run() {
                self.dismiss();
            }
        }));
        sheet.addView(close, matchWrap(0));

        dlg.setContentView(sheet);
        Window w = dlg.getWindow();
        if (w != null) {
            w.setBackgroundDrawable(new ColorDrawable(Color.TRANSPARENT));
            w.setLayout(WindowManager.LayoutParams.MATCH_PARENT, WindowManager.LayoutParams.WRAP_CONTENT);
            w.setGravity(Gravity.BOTTOM);
        }
        dlg.setOnDismissListener(new DialogInterface.OnDismissListener() {
            @Override
            public void onDismiss(DialogInterface d) {
                if (emDialog == self) emDialog = null;
            }
        });
        emDialog = dlg;
        dlg.show();
        updateEmergency();
    }

    private LinearLayout step(String n, String s) {
        LinearLayout row = hbox();
        row.setGravity(Gravity.TOP);
        TextView num = text(n, 12, Theme.PRIMARY, true);
        num.setGravity(Gravity.CENTER);
        num.setBackground(Theme.rounded(Theme.PRIMARY_SOFT, 999, this));
        num.setLayoutParams(new LinearLayout.LayoutParams(dp(24), dp(24)));
        TextView body = text(s, 14, Theme.text(this), false);
        body.setLayoutParams(weighted(1f));
        body.setPadding(dp(12), dp(2), 0, 0);
        row.addView(num);
        row.addView(body);
        return row;
    }

    private void updateEmergency() {
        if (emDialog == null || !emDialog.isShowing() || emCode == null) return;
        String secret = prefs().getString(KEY_SECRET, "");
        try {
            long now = System.currentTimeMillis() / 1000L;
            String code = Totp.emergencyCode(secret, now);
            int left = Totp.emergencySecondsLeft(now);
            emCode.setText(code.length() == 8 ? code.substring(0, 4) + " " + code.substring(4) : code);
            emCountdown.setText("Đổi sau " + (left / 60) + " phút " + (left % 60) + " giây");
            float ratio = Math.max(0f, Math.min(1f, left / (float) EMERGENCY_WINDOW));
            emTrack.getChildAt(0).setLayoutParams(
                    new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.MATCH_PARENT, ratio));
            emTrack.getChildAt(1).setLayoutParams(
                    new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.MATCH_PARENT, 1f - ratio));
            emTrack.requestLayout();
        } catch (Exception e) {
            emCode.setText("------");
            emCountdown.setText("Không tính được mã");
        }
    }

    // ---- Ghep may ----

    /**
     * Doc noi dung QR: luu khoa TOTP, khoa go va relay, roi doi ma ghep lay token phu huynh rieng.
     * Khoa khong di qua relay; relay chi thay ma ghep dung mot lan.
     */
    private String pendingProfileName = "";

    /** Hoi ten ho so (vi du: Bao) truoc khi mo camera quet QR may con. */
    private void askProfileName() {
        final EditText input = new EditText(this);
        input.setSingleLine(true);
        input.setHint("Ví dụ: Bảo");
        input.setPadding(dp(16), dp(12), dp(16), dp(12));
        new AlertDialog.Builder(this)
                .setTitle("Tên hồ sơ con")
                .setMessage("Đặt tên để phân biệt các con. Báo cáo và chính sách tách riêng theo tên này.")
                .setView(input)
                .setPositiveButton("Quét QR", new DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(DialogInterface d, int which) {
                        pendingProfileName = input.getText().toString().trim();
                        if (pendingProfileName.isEmpty()) {
                            Toast.makeText(MainActivity.this, "Nhập tên hồ sơ trước khi quét", Toast.LENGTH_SHORT).show();
                            return;
                        }
                        startActivityForResult(new Intent(MainActivity.this, QrScanActivity.class), REQ_QR);
                    }
                })
                .setNegativeButton("Hủy", null)
                .show();
    }

    private void pairFromPayload(final String payload) {
        final JSONObject data;
        try {
            data = new JSONObject(payload == null ? "" : payload);
        } catch (Exception e) {
            Toast.makeText(this, "Mã QR không đúng định dạng", Toast.LENGTH_LONG).show();
            return;
        }
        if ("nls-child".equals(data.optString("t"))) {
            addChildPhone(data);
            return;
        }
        if (data.optInt("v") != 1) {
            Toast.makeText(this, "Mã QR không phải của Nam Linh Shield", Toast.LENGTH_LONG).show();
            return;
        }
        final String relay = data.optString("relay");
        final String code = data.optString("code");
        final String uk = data.optString("uk");
        if (relay.isEmpty() || code.isEmpty() || uk.isEmpty()) {
            Toast.makeText(this, "Mã QR thiếu thông tin", Toast.LENGTH_LONG).show();
            return;
        }
        prefs().edit()
                .putString(KEY_UNINSTALL, uk.toUpperCase(Locale.ROOT))
                .putString(KEY_RELAY, relay)
                .apply();
        refreshCode();
        headerSub.setText("Đang ghép điện thoại...");
        new Thread(new Runnable() {
            @Override
            public void run() {
                String message;
                try {
                    JSONObject body = new JSONObject();
                    body.put("code", code);
                    if (!pendingProfileName.isEmpty()) body.put("name", pendingProfileName);
                    // Gui token dang co (neu co) de may moi vao cung gia dinh; chua co thi relay tao gia dinh moi.
                    String resp = RelayClient.post(relay, prefs().getString(KEY_TOKEN, ""), "/api/parent/pair",
                            body.toString());
                    JSONObject out = new JSONObject(resp);
                    String token = out.optString("token");
                    if (token.isEmpty()) throw new IllegalStateException("relay không cấp token");
                    // Khoa TOTP do relay tao khi ghep; phone giu de tinh ma go cai dat va ma khan cap.
                    String totp = out.optString("totp");
                    prefs().edit()
                            .putString(KEY_TOKEN, token)
                            .putString(KEY_PAIRED_DEVICE, out.optString("device_id"))
                            .putString(KEY_SECRET, totp.isEmpty() ? prefs().getString(KEY_SECRET, "") : totp)
                            .apply();
                    message = "Đã ghép điện thoại. Có thể bắt đầu theo dõi.";
                } catch (Exception e) {
                    message = "Ghép thất bại: " + e.getMessage() + ". Tạo mã QR mới trên máy con.";
                }
                final String text = message;
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        Toast.makeText(MainActivity.this, text, Toast.LENGTH_LONG).show();
                        pendingProfileName = "";
                        lastLoad = 0;
                        loadDevices(true);
                    }
                });
            }
        }).start();
    }

    /**
     * Them dien thoai cua con (app Nam Linh Shield tren Android). QR chua ma may va khoa bi mat do
     * dien thoai cua con tao; app phu huynh dung token da co de dang ky may nay voi relay.
     */
    private void addChildPhone(final JSONObject data) {
        final String token = prefs().getString(KEY_TOKEN, "");
        final String relay = data.optString("relay", prefs().getString(KEY_RELAY, DEFAULT_RELAY));
        final String id = data.optString("device_id");
        final String secret = data.optString("secret");
        if (token.isEmpty()) {
            Toast.makeText(this, "Máy chủ chưa cập nhật nên chưa ghép được điện thoại trước máy tính. "
                    + "Cập nhật máy chủ rồi tạo lại mã QR trên điện thoại của con.", Toast.LENGTH_LONG).show();
            return;
        }
        if (!id.matches("dev-[a-f0-9]{12}") || secret.length() < 32 || !relay.startsWith("https://")) {
            Toast.makeText(this, "Mã QR điện thoại của con không hợp lệ", Toast.LENGTH_LONG).show();
            return;
        }
        final String name = pendingProfileName.isEmpty() ? "Điện thoại của con" : pendingProfileName + " (điện thoại)";
        headerSub.setText("Đang thêm điện thoại của con...");
        new Thread(new Runnable() {
            @Override
            public void run() {
                String message;
                try {
                    JSONObject body = new JSONObject();
                    body.put("device_id", id);
                    body.put("secret", secret);
                    body.put("name", name);
                    RelayClient.post(relay, token, "/api/device/register", body.toString());
                    message = "Đã thêm " + name + ". Điện thoại của con sẽ báo Đã liên kết trong vài giây.";
                } catch (Exception e) {
                    message = "Thêm điện thoại thất bại: " + e.getMessage();
                }
                final String text = message;
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        Toast.makeText(MainActivity.this, text, Toast.LENGTH_LONG).show();
                        pendingProfileName = "";
                        lastLoad = 0;
                        loadDevices(true);
                    }
                });
            }
        }).start();
    }

    // ---- Mua ban quyen cho may cua con ----
    private static final String TERMS_TEXT = "Tôi đồng ý Điều khoản sử dụng và Chính sách hoàn tiền của "
            + "Công ty TNHH Giải pháp & Ứng dụng Công nghệ Nam Linh";

    private static String money(long v) {
        return String.format(Locale.ROOT, "%,d", v).replace(',', '.') + " đ";
    }

    private static String dateOf(long ms) {
        return new SimpleDateFormat("dd/MM/yyyy", Locale.ROOT).format(new Date(ms));
    }

    private static String productLabel(String id) {
        return "pc".equals(id) ? "Máy tính" : "Điện thoại";
    }

    private void renderShop() {
        pageBox.addView(sectionLabel("Mua bản quyền"));
        final LinearLayout sc = card(0);
        sc.addView(muted("Đang tải bảng giá..."));
        pageBox.addView(sc);
        final String relay = prefs().getString(KEY_RELAY, DEFAULT_RELAY);
        final String token = prefs().getString(KEY_TOKEN, "");
        new Thread(new Runnable() {
            @Override
            public void run() {
                JSONObject cat = null;
                JSONObject ord = null;
                try {
                    cat = new JSONObject(RelayClient.get(relay, "", "/api/shop/catalog"));
                    if (!token.isEmpty()) ord = new JSONObject(RelayClient.get(relay, token, "/api/parent/orders"));
                } catch (Exception ignored) {
                }
                final JSONObject c = cat;
                final JSONObject o = ord;
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        if (sc.getParent() != null) drawShop(sc, c, o);
                    }
                });
            }
        }).start();
    }

    private void drawShop(final LinearLayout sc, JSONObject cat, JSONObject ord) {
        sc.removeAllViews();
        if (cat == null) {
            sc.addView(muted("Chưa tải được bảng giá. Có thể máy chủ chưa cập nhật."));
            return;
        }
        final boolean open = cat.optBoolean("open");
        sc.addView(muted("Mỗi máy của con cần một bản quyền riêng: máy tính Windows hoặc điện thoại Android. "
                + "Thanh toán bằng chuyển khoản, bản quyền tự kích hoạt sau khi nhận tiền."));
        JSONArray products = cat.optJSONArray("products");
        for (int i = 0; products != null && i < products.length(); i++) {
            final JSONObject pr = products.optJSONObject(i);
            if (pr == null) continue;
            LinearLayout row = hbox();
            row.setGravity(Gravity.CENTER_VERTICAL);
            row.setPadding(0, dp(12), 0, 0);
            LinearLayout left = vbox();
            left.setLayoutParams(weighted(1f));
            left.addView(title(pr.optString("name")));
            boolean priced = !pr.isNull("price");
            left.addView(text(priced ? money(pr.optLong("price")) + " / " + pr.optInt("months", 12) + " tháng"
                    : "Giá sẽ cập nhật", 14, priced ? Theme.PRIMARY : Theme.muted(this), true));
            row.addView(left);
            if (priced && open) {
                TextView buy = actionButton("Mua", Theme.PRIMARY, 0xFFFFFFFF, false, on(new Action() {
                    @Override
                    public void run() { askOrder(pr); }
                }));
                buy.setPadding(dp(22), 0, dp(22), 0);
                row.addView(buy);
            }
            sc.addView(row);
        }
        if (!open) sc.addView(muted("Chưa mở bán. Giá và cách thanh toán sẽ có trong bản cập nhật tới."));

        JSONObject credits = ord == null ? null : ord.optJSONObject("credits");
        for (final String pid : new String[] {"pc", "phone"}) {
            final int n = credits == null ? 0 : credits.optInt(pid);
            if (n <= 0) continue;
            sc.addView(muted("Còn " + n + " bản quyền " + productLabel(pid).toLowerCase(Locale.ROOT) + " chưa gán cho máy."));
            sc.addView(actionButton("Gán cho máy", Theme.PRIMARY, Theme.PRIMARY, true, on(new Action() {
                @Override
                public void run() { askAssign(pid); }
            })), matchWrapView(8));
        }

        JSONArray devices = lastJson == null ? null : devicesOf(lastJson);
        for (int i = 0; devices != null && i < devices.length(); i++) {
            JSONObject d = devices.optJSONObject(i);
            if (d == null) continue;
            long until = d.optLong("license_until", 0);
            String line = d.optString("name", "Máy con") + ": "
                    + (until > System.currentTimeMillis() ? "có bản quyền đến " + dateOf(until) : "chưa có bản quyền");
            TextView t = text(line, 13, until > System.currentTimeMillis() ? Theme.OK : Theme.muted(this), false);
            t.setPadding(0, dp(i == 0 ? 14 : 4), 0, 0);
            sc.addView(t);
        }

        JSONArray orders = ord == null ? null : ord.optJSONArray("orders");
        for (int i = 0; orders != null && i < orders.length() && i < 5; i++) {
            JSONObject o = orders.optJSONObject(i);
            if (o == null) continue;
            String st = o.optString("status");
            String label = "paid".equals(st) ? "đã thanh toán" : "underpaid".equals(st) ? "chuyển thiếu tiền, liên hệ Nam Linh"
                    : "chờ chuyển khoản";
            TextView t = text(o.optString("code") + " · " + productLabel(o.optString("product")) + " · "
                    + money(o.optLong("amount")) + " · " + label, 13, Theme.muted(this), false);
            t.setPadding(0, dp(i == 0 ? 14 : 4), 0, 0);
            sc.addView(t);
        }
    }

    private List<JSONObject> devicesFor(String platform) {
        List<JSONObject> out = new ArrayList<>();
        JSONArray devices = lastJson == null ? null : devicesOf(lastJson);
        for (int i = 0; devices != null && i < devices.length(); i++) {
            JSONObject d = devices.optJSONObject(i);
            if (d != null && platform.equals(d.optString("platform", "windows"))) out.add(d);
        }
        return out;
    }

    private void askOrder(final JSONObject product) {
        final String pid = product.optString("id");
        final List<JSONObject> devs = devicesFor(product.optString("platform"));
        LinearLayout box = vbox();
        box.setPadding(dp(20), dp(8), dp(20), dp(8));
        box.addView(muted(product.optString("name") + ": " + money(product.optLong("price")) + " / "
                + product.optInt("months", 12) + " tháng."));
        final android.widget.RadioGroup rg = new android.widget.RadioGroup(this);
        for (int i = 0; i < devs.size(); i++) {
            android.widget.RadioButton rb = new android.widget.RadioButton(this);
            rb.setId(1000 + i);
            rb.setText("Cho " + devs.get(i).optString("name", "máy con"));
            rg.addView(rb);
        }
        android.widget.RadioButton later = new android.widget.RadioButton(this);
        later.setId(999);
        later.setText(devs.isEmpty() ? "Gán cho máy sau (chưa ghép máy loại này)" : "Gán cho máy sau");
        rg.addView(later);
        rg.check(devs.isEmpty() ? 999 : 1000);
        box.addView(rg);
        final EditText name = field(box, "Họ tên người mua", "Họ tên", prefs().getString("buyer_name", ""), false);
        final EditText phone = field(box, "Số điện thoại", "Số điện thoại", prefs().getString("buyer_phone", ""), false);
        phone.setInputType(InputType.TYPE_CLASS_PHONE);
        final android.widget.CheckBox agree = new android.widget.CheckBox(this);
        agree.setText(TERMS_TEXT);
        box.addView(agree);
        ScrollView sv = new ScrollView(this);
        sv.addView(box);
        new AlertDialog.Builder(this)
                .setTitle("Mua bản quyền")
                .setView(sv)
                .setPositiveButton("Tạo mã thanh toán", new DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(DialogInterface d, int which) {
                        if (!agree.isChecked()) {
                            Toast.makeText(MainActivity.this, "Cần đồng ý điều khoản trước khi mua", Toast.LENGTH_LONG).show();
                            return;
                        }
                        int sel = rg.getCheckedRadioButtonId();
                        String deviceId = sel >= 1000 ? devs.get(sel - 1000).optString("id") : "";
                        String n = name.getText().toString().trim();
                        String ph = phone.getText().toString().trim();
                        prefs().edit().putString("buyer_name", n).putString("buyer_phone", ph).apply();
                        createOrder(pid, deviceId, n, ph);
                    }
                })
                .setNegativeButton("Hủy", null)
                .show();
    }

    private void createOrder(final String pid, final String deviceId, final String buyerName, final String buyerPhone) {
        final String relay = prefs().getString(KEY_RELAY, DEFAULT_RELAY);
        final String token = prefs().getString(KEY_TOKEN, "");
        new Thread(new Runnable() {
            @Override
            public void run() {
                JSONObject out = null;
                String err = null;
                android.graphics.Bitmap qr = null;
                try {
                    JSONObject body = new JSONObject();
                    body.put("product", pid);
                    if (!deviceId.isEmpty()) body.put("device_id", deviceId);
                    body.put("buyer_name", buyerName);
                    body.put("buyer_phone", buyerPhone);
                    body.put("agree", true);
                    out = new JSONObject(RelayClient.post(relay, token, "/api/parent/order", body.toString()));
                    String url = out.optString("qr_url");
                    if (url.startsWith("https://qr.sepay.vn/")) {
                        java.net.HttpURLConnection c = (java.net.HttpURLConnection) new java.net.URL(url).openConnection();
                        c.setConnectTimeout(10000);
                        c.setReadTimeout(15000);
                        java.io.InputStream in = c.getInputStream();
                        try {
                            qr = android.graphics.BitmapFactory.decodeStream(in);
                        } finally {
                            in.close();
                        }
                    }
                } catch (Exception e) {
                    err = e.getMessage();
                }
                final JSONObject o = out;
                final String er = err;
                final android.graphics.Bitmap q = qr;
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        if (o == null) {
                            Toast.makeText(MainActivity.this, "Chưa tạo được đơn: " + er, Toast.LENGTH_LONG).show();
                            return;
                        }
                        showPayment(o, q);
                    }
                });
            }
        }).start();
    }

    private void showPayment(JSONObject o, android.graphics.Bitmap qr) {
        final JSONObject order = o.optJSONObject("order");
        final String code = order == null ? "" : order.optString("code");
        LinearLayout box = vbox();
        box.setPadding(dp(20), dp(8), dp(20), dp(8));
        if (qr != null) {
            android.widget.ImageView iv = new android.widget.ImageView(this);
            iv.setImageBitmap(qr);
            iv.setAdjustViewBounds(true);
            box.addView(iv, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, dp(260)));
        }
        box.addView(muted("Ngân hàng: " + o.optString("bank_name")));
        box.addView(muted("Số tài khoản: " + o.optString("bank_acc")));
        if (!o.optString("account_name").isEmpty()) box.addView(muted("Chủ tài khoản: " + o.optString("account_name")));
        box.addView(title("Số tiền: " + money(order == null ? 0 : order.optLong("amount"))));
        box.addView(title("Nội dung: " + code));
        final TextView status = text("Đang chờ chuyển khoản...", 14, Theme.AMBER, true);
        status.setPadding(0, dp(10), 0, 0);
        box.addView(status);
        box.addView(muted("Quét mã bằng app ngân hàng, giữ đúng nội dung chuyển khoản. Bản quyền tự kích hoạt sau khi nhận tiền."));
        ScrollView sv = new ScrollView(this);
        sv.addView(box);
        final AlertDialog dlg = new AlertDialog.Builder(this)
                .setTitle("Thanh toán đơn " + code)
                .setView(sv)
                .setPositiveButton("Đóng", null)
                .show();
        final Handler h = new Handler();
        final String relay = prefs().getString(KEY_RELAY, DEFAULT_RELAY);
        final String token = prefs().getString(KEY_TOKEN, "");
        h.postDelayed(new Runnable() {
            @Override
            public void run() {
                if (!dlg.isShowing()) return;
                final Runnable self = this;
                new Thread(new Runnable() {
                    @Override
                    public void run() {
                        String st = "";
                        try {
                            JSONArray arr = new JSONObject(RelayClient.get(relay, token, "/api/parent/orders")).optJSONArray("orders");
                            for (int i = 0; arr != null && i < arr.length(); i++) {
                                JSONObject x = arr.optJSONObject(i);
                                if (x != null && code.equals(x.optString("code"))) st = x.optString("status");
                            }
                        } catch (Exception ignored) {
                        }
                        final String s = st;
                        runOnUiThread(new Runnable() {
                            @Override
                            public void run() {
                                if ("paid".equals(s)) {
                                    status.setText("Đã nhận tiền. Bản quyền đã kích hoạt.");
                                    status.setTextColor(Theme.OK);
                                    lastLoad = 0;
                                    loadDevices(true);
                                } else if ("underpaid".equals(s)) {
                                    status.setText("Số tiền chuyển chưa đủ. Anh/chị liên hệ Nam Linh để được hỗ trợ.");
                                    status.setTextColor(Theme.DANGER);
                                } else if (dlg.isShowing()) {
                                    h.postDelayed(self, 5000);
                                }
                            }
                        });
                    }
                }).start();
            }
        }, 5000);
    }

    private void askAssign(final String pid) {
        final List<JSONObject> devs = devicesFor("pc".equals(pid) ? "windows" : "android");
        if (devs.isEmpty()) {
            Toast.makeText(this, "Chưa ghép " + productLabel(pid).toLowerCase(Locale.ROOT) + " nào của con", Toast.LENGTH_LONG).show();
            return;
        }
        String[] names = new String[devs.size()];
        for (int i = 0; i < names.length; i++) names[i] = devs.get(i).optString("name", "Máy con");
        new AlertDialog.Builder(this)
                .setTitle("Gán bản quyền cho máy")
                .setItems(names, new DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(DialogInterface d, final int which) {
                        final String relay = prefs().getString(KEY_RELAY, DEFAULT_RELAY);
                        final String token = prefs().getString(KEY_TOKEN, "");
                        new Thread(new Runnable() {
                            @Override
                            public void run() {
                                String msg;
                                try {
                                    JSONObject body = new JSONObject();
                                    body.put("product", pid);
                                    body.put("device_id", devs.get(which).optString("id"));
                                    JSONObject out = new JSONObject(RelayClient.post(relay, token, "/api/parent/assign-license", body.toString()));
                                    msg = "Đã gán. Bản quyền đến " + dateOf(out.optLong("license_until"));
                                } catch (Exception e) {
                                    msg = "Chưa gán được: " + e.getMessage();
                                }
                                final String m = msg;
                                runOnUiThread(new Runnable() {
                                    @Override
                                    public void run() {
                                        Toast.makeText(MainActivity.this, m, Toast.LENGTH_LONG).show();
                                        lastLoad = 0;
                                        loadDevices(true);
                                        if (tab == TAB_SETTINGS) renderSettings();
                                    }
                                });
                            }
                        }).start();
                    }
                })
                .setNegativeButton("Hủy", null)
                .show();
    }

    // ---- Gia dinh: moi nguoi than ----
    private void createInvite() {
        final String token = prefs().getString(KEY_TOKEN, "");
        final String relay = prefs().getString(KEY_RELAY, DEFAULT_RELAY);
        if (token.isEmpty()) {
            Toast.makeText(this, "Hãy ghép ít nhất một máy của con trước", Toast.LENGTH_LONG).show();
            return;
        }
        new Thread(new Runnable() {
            @Override
            public void run() {
                String code = null;
                String err = null;
                try {
                    JSONObject out = new JSONObject(RelayClient.post(relay, token, "/api/parent/invite", "{}"));
                    code = out.optString("code");
                } catch (Exception e) {
                    err = e.getMessage();
                }
                final String c = code;
                final String er = err;
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        if (c == null || c.isEmpty()) {
                            Toast.makeText(MainActivity.this, "Chưa tạo được mã mời: " + er
                                    + ". Có thể máy chủ chưa cập nhật.", Toast.LENGTH_LONG).show();
                            return;
                        }
                        new AlertDialog.Builder(MainActivity.this)
                                .setTitle("Mã mời: " + c.substring(0, 4) + " " + c.substring(4))
                                .setMessage("Người thân cài app Nam Linh Shield - Phụ huynh, vào Cài đặt > Gia đình > "
                                        + "Tham gia gia đình bằng mã, rồi nhập mã này. Mã dùng một lần, hết hạn sau 10 phút.")
                                .setPositiveButton("Đóng", null)
                                .show();
                    }
                });
            }
        }).start();
    }

    private void askJoinCode() {
        final EditText input = new EditText(this);
        input.setInputType(InputType.TYPE_CLASS_NUMBER);
        input.setHint("8 số");
        input.setPadding(dp(16), dp(12), dp(16), dp(12));
        new AlertDialog.Builder(this)
                .setTitle("Tham gia gia đình")
                .setMessage("Nhập mã mời 8 số từ app của người thân. Sau khi tham gia, app này chỉ thấy máy của gia đình đó.")
                .setView(input)
                .setPositiveButton("Tham gia", new DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(DialogInterface d, int which) {
                        joinFamily(input.getText().toString().replace(" ", "").trim());
                    }
                })
                .setNegativeButton("Hủy", null)
                .show();
    }

    private void joinFamily(final String code) {
        final String relay = prefs().getString(KEY_RELAY, DEFAULT_RELAY);
        if (!code.matches("[0-9]{8}")) {
            Toast.makeText(this, "Mã mời gồm 8 số", Toast.LENGTH_LONG).show();
            return;
        }
        new Thread(new Runnable() {
            @Override
            public void run() {
                String message;
                try {
                    JSONObject body = new JSONObject();
                    body.put("code", code);
                    JSONObject out = new JSONObject(RelayClient.post(relay, "", "/api/parent/join", body.toString()));
                    String token = out.optString("token");
                    if (token.isEmpty()) throw new IllegalStateException("relay không cấp token");
                    prefs().edit().putString(KEY_TOKEN, token).apply();
                    message = "Đã tham gia gia đình. Danh sách máy của con sẽ hiện ngay.";
                } catch (Exception e) {
                    message = "Tham gia thất bại: " + e.getMessage() + ". Xin mã mới từ người thân.";
                }
                final String text = message;
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        Toast.makeText(MainActivity.this, text, Toast.LENGTH_LONG).show();
                        lastLoad = 0;
                        loadDevices(true);
                    }
                });
            }
        }).start();
    }

    private boolean isWatching() {
        return prefs().getBoolean("watching", false);
    }

    // ---- May con ----

    private void loadDevices(boolean force) {
        final String relay = prefs().getString(KEY_RELAY, DEFAULT_RELAY);
        final String token = prefs().getString(KEY_TOKEN, "");
        if (token.isEmpty()) {
            lastJson = null;
            headerSub.setText("Chưa ghép điện thoại");
            renderCurrent();
            return;
        }
        if (!force && System.currentTimeMillis() - lastLoad < REFRESH_GAP_MS) return;
        lastLoad = System.currentTimeMillis();
        headerSub.setText("Đang tải...");
        new Thread(new Runnable() {
            @Override
            public void run() {
                final String json;
                try {
                    json = RelayClient.get(relay, token, "/api/parent/devices");
                    syncTotpToRelay(relay, token, json);
                    checkResetRequests(relay, token);
                } catch (final Exception e) {
                    runOnUiThread(new Runnable() {
                        @Override
                        public void run() {
                            headerSub.setText("Không tải được: " + e.getMessage());
                        }
                    });
                    return;
                }
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        lastJson = json;
                        headerSub.setText("Cập nhật lúc " + timeNow());
                        renderCurrent();
                    }
                });
            }
        }).start();
    }

    /**
     * May ghep truoc khi relay nhan khoa TOTP thi relay chua co khoa. Phone day khoa cua may dang ghep
     * len relay mot lan (khoa nay da nam tren phone). Loi mang thi bo qua, lan sau thu lai.
     */
    private void syncTotpToRelay(String relay, String token, String json) {
        String secret = prefs().getString(KEY_SECRET, "");
        if (secret.isEmpty()) return;
        try {
            JSONArray arr = new JSONObject(json).optJSONArray("devices");
            if (arr == null) return;
            String target = prefs().getString(KEY_PAIRED_DEVICE, "");
            if (target.isEmpty() && arr.length() == 1) target = arr.getJSONObject(0).optString("id");
            if (target.isEmpty()) return;
            for (int i = 0; i < arr.length(); i++) {
                JSONObject d = arr.optJSONObject(i);
                if (d == null || !target.equals(d.optString("id"))) continue;
                if (d.optBoolean("has_totp", true)) return;
                JSONObject body = new JSONObject();
                body.put("device_id", target);
                body.put("totp", secret);
                RelayClient.post(relay, token, "/api/parent/totp-sync", body.toString());
                return;
            }
        } catch (Exception ignored) {
            // Mang loi: thu lai o lan tai sau.
        }
    }

    /** May con xin dat lai mat khau phu huynh: hoi dien thoai mot yeu cau moi chua duoc xu ly. */
    private void checkResetRequests(final String relay, final String token) {
        try {
            String resp = RelayClient.get(relay, token, "/api/parent/reset-requests");
            JSONArray arr = new JSONObject(resp).optJSONArray("requests");
            if (arr == null || arr.length() == 0) return;
            final JSONObject req = arr.getJSONObject(0);
            final String reqId = req.optString("id");
            if (reqId.isEmpty() || reqId.equals(prefs().getString(KEY_LAST_RESET, ""))) return;
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    showResetDialog(relay, token, req);
                }
            });
        } catch (Exception ignored) {
            // Mang loi: se hoi lai o lan tai sau.
        }
    }

    private void showResetDialog(final String relay, final String token, final JSONObject req) {
        final String reqId = req.optString("id");
        final String deviceId = req.optString("device_id");
        String name = req.optString("device_name", "máy con");
        new AlertDialog.Builder(this)
                .setTitle("Đặt lại mật khẩu phụ huynh")
                .setMessage("\"" + name + "\" đang xin đặt lại mật khẩu phụ huynh trên máy đó.\n\n"
                        + "Chỉ duyệt nếu chính bạn đang yêu cầu. Yêu cầu hết hạn sau 10 phút.")
                .setPositiveButton("Duyệt", new DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(DialogInterface d, int which) {
                        decideReset(relay, token, deviceId, reqId, true);
                    }
                })
                .setNegativeButton("Từ chối", new DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(DialogInterface d, int which) {
                        decideReset(relay, token, deviceId, reqId, false);
                    }
                })
                .setOnCancelListener(new DialogInterface.OnCancelListener() {
                    @Override
                    public void onCancel(DialogInterface d) {
                        prefs().edit().putString(KEY_LAST_RESET, reqId).apply();
                    }
                })
                .show();
    }

    private void decideReset(final String relay, final String token, final String deviceId,
                             final String reqId, final boolean approve) {
        prefs().edit().putString(KEY_LAST_RESET, reqId).apply();
        new Thread(new Runnable() {
            @Override
            public void run() {
                String msg;
                try {
                    JSONObject body = new JSONObject();
                    body.put("device_id", deviceId);
                    body.put("id", reqId);
                    body.put("approve", approve);
                    RelayClient.post(relay, token, "/api/parent/reset-decide", body.toString());
                    msg = approve ? "Đã duyệt. Máy con sẽ cho đặt mật khẩu mới."
                            : "Đã từ chối yêu cầu.";
                } catch (Exception e) {
                    msg = "Không gửi được quyết định: " + e.getMessage();
                }
                final String text = msg;
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        Toast.makeText(MainActivity.this, text, Toast.LENGTH_LONG).show();
                    }
                });
            }
        }).start();
    }

    private void renderCurrent() {
        if (tab == TAB_OVERVIEW) renderOverview();
        else if (tab == TAB_PROTECT) renderProtect();
    }

    /** Gui lenh den may con qua relay (cong gio, khoa may). */
    private void sendCommand(final String deviceId, final String type, final int minutes) {
        final String relay = prefs().getString(KEY_RELAY, DEFAULT_RELAY);
        final String token = prefs().getString(KEY_TOKEN, "");
        new Thread(new Runnable() {
            @Override
            public void run() {
                String msg;
                try {
                    JSONObject body = new JSONObject();
                    body.put("device_id", deviceId);
                    body.put("type", type);
                    if (minutes > 0) body.put("minutes", minutes);
                    RelayClient.post(relay, token, "/api/parent/command", body.toString());
                    if ("lock_now".equals(type)) msg = "Đã gửi lệnh khóa máy";
                    else if ("emergency_lock".equals(type)) msg = "Đã gửi lệnh khóa khẩn cấp";
                    else if ("emergency_unlock".equals(type)) msg = "Đã gửi lệnh mở khóa khẩn cấp";
                    else if ("scan_games".equals(type)) msg = "Đã gửi lệnh quét game";
                    else msg = "Đã cộng " + minutes + " phút";
                } catch (Exception e) {
                    msg = "Gửi lệnh thất bại: " + e.getMessage();
                }
                final String text = msg;
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        Toast.makeText(MainActivity.this, text, Toast.LENGTH_SHORT).show();
                        lastLoad = 0;
                        loadDevices(true);
                    }
                });
            }
        }).start();
    }

    private String emptyMessage() {
        return prefs().getString(KEY_TOKEN, "").isEmpty()
                ? "Chưa ghép điện thoại. Vào tab Cài đặt và quét mã QR trên máy con."
                : "Đang tải dữ liệu...";
    }

    private JSONArray devicesOf(String json) {
        try {
            return new JSONObject(json).optJSONArray("devices");
        } catch (Exception e) {
            return null;
        }
    }

    // ---- Tab Tong quan ----

    private void renderOverview() {
        pageBox.removeAllViews();
        if (lastJson == null) {
            pageBox.addView(emptyCard(emptyMessage(), 0));
            return;
        }
        JSONArray devices = devicesOf(lastJson);
        if (devices == null || devices.length() == 0) {
            pageBox.addView(emptyCard("Chưa có máy con nào. Máy con cần đăng ký với relay này.", 0));
            return;
        }
        boolean hasReq = addRequestsCard();
        for (int i = 0; i < devices.length(); i++) {
            try {
                addOverviewDevice(devices.getJSONObject(i), i == 0 && !hasReq ? 0 : 14);
            } catch (Exception e) {
                pageBox.addView(emptyCard("Không đọc được dữ liệu của một máy con.", 14));
            }
        }
    }

    /** Cac yeu cau dang cho: xin them gio, ung dung moi cai. Tra ve true neu co. */
    private boolean addRequestsCard() {
        List<RelayClient.Pending> reqs;
        try {
            reqs = RelayClient.pendingRequests(lastJson);
        } catch (Exception e) {
            return false;
        }
        if (reqs.isEmpty()) return false;
        LinearLayout c = card(0);
        c.addView(title("Đang chờ anh/chị duyệt"));
        for (final RelayClient.Pending r : reqs) {
            TextView t = text(r.isApp() ? r.device + " vừa cài " + r.label + " (đang khóa)"
                    : r.device + " xin thêm " + r.minutes + " phút", 14, Theme.text(this), false);
            t.setPadding(0, dp(12), 0, dp(6));
            c.addView(t);
            TextView yes = actionButton(r.isApp() ? "Cho phép" : "Cộng " + r.minutes + " phút", Theme.PRIMARY, 0xFFFFFFFF,
                    false, on(new Action() {
                        @Override
                        public void run() { answerRequest(r, true); }
                    }));
            TextView no = actionButton(r.isApp() ? "Chặn" : "Từ chối", Theme.DANGER, Theme.DANGER, true, on(new Action() {
                @Override
                public void run() { answerRequest(r, false); }
            }));
            c.addView(pair(yes, no, 0));
        }
        pageBox.addView(c);
        return true;
    }

    private void answerRequest(final RelayClient.Pending r, final boolean yes) {
        final String relay = prefs().getString(KEY_RELAY, DEFAULT_RELAY);
        final String token = prefs().getString(KEY_TOKEN, "");
        new Thread(new Runnable() {
            @Override
            public void run() {
                String msg;
                try {
                    JSONObject body = new JSONObject();
                    body.put("device_id", r.deviceId);
                    body.put("request_id", r.id);
                    if (r.isApp()) {
                        body.put("type", yes ? "allow_app" : "deny_app");
                        body.put("pkg", r.pkg);
                    } else if (yes) {
                        body.put("type", "grant_minutes");
                        body.put("minutes", r.minutes);
                    } else {
                        body.put("type", "deny_request");
                    }
                    RelayClient.post(relay, token, "/api/parent/command", body.toString());
                    msg = r.isApp() ? (yes ? "Đã cho phép " + r.label : "Đã chặn " + r.label)
                            : (yes ? "Đã cộng " + r.minutes + " phút" : "Đã từ chối");
                } catch (Exception e) {
                    msg = "Gửi thất bại: " + e.getMessage();
                }
                final String m = msg;
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        Toast.makeText(MainActivity.this, m, Toast.LENGTH_SHORT).show();
                        lastLoad = 0;
                        loadDevices(true);
                    }
                });
            }
        }).start();
    }

    private void addOverviewDevice(final JSONObject d, int top) throws Exception {
        final String id = d.optString("id");
        final String name = d.optString("name", "Máy con");
        JSONObject st = d.optJSONObject("status");
        long lastSeen = d.optLong("last_seen", 0);
        boolean online = Devices.online(d, System.currentTimeMillis());

        LinearLayout hero = card(top);
        LinearLayout head = hbox();
        head.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout left = vbox();
        left.setLayoutParams(weighted(1f));
        left.addView(title(name));
        String presenceText = online
                ? "● Đang bật"
                : "● Đang tắt" + (lastSeen > 0 ? " · từ " + timeOf(lastSeen) : "");
        TextView presence = text(presenceText, 13, online ? Theme.OK : Theme.muted(this), true);
        presence.setPadding(0, dp(2), 0, 0);
        left.addView(presence);
        head.addView(left);
        hero.addView(head);

        if (st == null) {
            hero.addView(muted("Chưa có dữ liệu. Máy con cần đang bật và kết nối."));
        } else {
            String state = st.optString("state");
            int color = online ? stateColor(state) : Theme.muted(this);
            String label = stateLabel(state) + (online ? "" : " (lần cuối)");
            head.addView(pill(label, color, softOf(color)));

            int used = st.optInt("used_minutes");
            int limit = st.optInt("limit_minutes");
            LinearLayout nums = hbox();
            nums.setGravity(Gravity.BOTTOM);
            nums.setLayoutParams(matchWrap(16));
            LinearLayout numLeft = vbox();
            numLeft.setLayoutParams(weighted(1f));
            numLeft.addView(miniLabel("Hôm nay"));
            LinearLayout valueRow = hbox();
            valueRow.setGravity(Gravity.BOTTOM);
            valueRow.addView(text(String.valueOf(used), 34, Theme.text(this), true));
            valueRow.addView(text(limit > 0 ? " / " + limit + " phút" : " phút", 15, Theme.muted(this), false));
            numLeft.addView(valueRow);
            nums.addView(numLeft);
            if (limit > 0) {
                nums.addView(text("Còn " + Math.max(0, limit - used) + " phút", 13, Theme.PRIMARY, true));
            }
            hero.addView(nums);
            if (limit > 0) {
                hero.addView(ratioBar((float) used / limit, used >= limit ? Theme.DANGER : Theme.PRIMARY));
            }

            String cur = Devices.currentApp(d);
            if (online && !cur.isEmpty()) {
                LinearLayout chip = hbox();
                chip.setGravity(Gravity.CENTER_VERTICAL);
                chip.setBackground(Theme.rounded(Theme.surface(this), 12, this));
                chip.setPadding(dp(12), dp(10), dp(12), dp(10));
                chip.setLayoutParams(matchWrap(14));
                chip.addView(text("Đang mở", 12, Theme.muted(this), true));
                TextView app = text(cur, 14, Theme.text(this), true);
                app.setPadding(dp(8), 0, 0, 0);
                chip.addView(app);
                hero.addView(chip);
            }
            if (!online) {
                hero.addView(muted("Số liệu là lần cuối máy con kết nối. Lệnh sẽ áp dụng khi máy bật lại."));
            }
        }

        pageBox.addView(pair(
                actionButton("+15 phút", Theme.PRIMARY, 0xFFFFFFFF, false, on(new Action() {
                    @Override
                    public void run() {
                        sendCommand(id, "grant_minutes", 15);
                    }
                })),
                actionButton("Khóa ngay", Theme.DANGER, Theme.DANGER, true, on(new Action() {
                    @Override
                    public void run() {
                        sendCommand(id, "lock_now", 0);
                    }
                })), 12));

        LinearLayout em = card(12);
        em.setOrientation(LinearLayout.HORIZONTAL);
        em.setGravity(Gravity.CENTER_VERTICAL);
        TextView icon = text("!", 18, Theme.DANGER_DARK, true);
        icon.setGravity(Gravity.CENTER);
        icon.setBackground(Theme.rounded(Theme.DANGER_SOFT, 12, this));
        icon.setLayoutParams(new LinearLayout.LayoutParams(dp(40), dp(40)));
        em.addView(icon);
        LinearLayout etx = vbox();
        etx.setLayoutParams(weighted(1f));
        etx.setPadding(dp(12), 0, 0, 0);
        etx.addView(title("Khóa khẩn cấp"));
        etx.addView(muted("Con nhập mã trên màn hình khóa để vào máy"));
        em.addView(etx);
        em.addView(text("›", 22, Theme.muted(this), false));
        em.setOnClickListener(on(new Action() {
            @Override
            public void run() {
                confirmEmergency(id, name);
            }
        }));
        pageBox.addView(em);
    }

    /** Khoa khan cap doi mat khau Windows cua con, nen hoi xac nhan truoc. */
    private void confirmEmergency(final String id, final String name) {
        new AlertDialog.Builder(this)
                .setTitle("Khóa khẩn cấp " + name + "?")
                .setMessage("Máy sẽ khóa và mật khẩu Windows của con được thay bằng mã khẩn cấp. "
                        + "Con cần nhập mã này trên màn hình khóa. Bấm \"Mở khóa\" để khôi phục.")
                .setPositiveButton("Khóa", new DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(DialogInterface d, int which) {
                        sendCommand(id, "emergency_lock", 0);
                        showEmergencySheet(id, name);
                    }
                })
                .setNegativeButton("Hủy", null)
                .show();
    }

    // ---- Tab Bao ve ----

    private void renderProtect() {
        pageBox.removeAllViews();
        if (lastJson == null) {
            pageBox.addView(emptyCard(emptyMessage(), 0));
            return;
        }
        JSONArray devices = devicesOf(lastJson);
        if (devices == null || devices.length() == 0) {
            pageBox.addView(emptyCard("Chưa có máy con nào.", 0));
            return;
        }
        for (int i = 0; i < devices.length(); i++) {
            try {
                addProtectDevice(devices.getJSONObject(i));
            } catch (Exception e) {
                pageBox.addView(emptyCard("Không đọc được dữ liệu bảo vệ.", 14));
            }
        }
    }

    private void addProtectDevice(JSONObject d) throws Exception {
        String name = d.optString("name", "Máy con");
        JSONObject st = d.optJSONObject("status");
        JSONObject sn = st == null ? null : st.optJSONObject("snapshot");
        pageBox.addView(sectionLabel(name));
        if (sn == null) {
            pageBox.addView(emptyCard("Chưa có dữ liệu. Máy con cần đang bật và kết nối.", 0));
            return;
        }

        JSONArray games = sn.optJSONArray("games");
        int gameCount = games == null ? 0 : games.length();
        final JSONObject policy = d.optJSONObject("policy");
        JSONObject gq = sn.optJSONObject("game_quota");
        boolean quota = gq != null && gq.optInt("limit_minutes") > 0;
        String gameSub = quota
                ? Math.round(gq.optDouble("used_minutes", 0)) + "/" + gq.optInt("limit_minutes") + " phút"
                : "Chưa đặt giới hạn";
        JSONArray hits = sn.optJSONArray("dns_hits");
        int hitCount = hits == null ? 0 : hits.length();
        pageBox.addView(pair(
                statTile("Ứng dụng", String.valueOf(gameCount), gameSub),
                statTile("Web bị chặn", String.valueOf(hitCount), hitCount > 0 ? "trang hôm nay" : "Không có"),
                0));

        LinearLayout ac = card(14);
        ac.addView(title("Ứng dụng dùng nhiều"));
        JSONArray apps = sn.optJSONArray("top_apps");
        if (apps == null || apps.length() == 0) {
            ac.addView(muted("Chưa có dữ liệu hôm nay."));
        } else {
            double max = 0;
            for (int i = 0; i < apps.length(); i++) {
                max = Math.max(max, apps.getJSONObject(i).optDouble("minutes", 0));
            }
            int shown = Math.min(apps.length(), MAX_APPS);
            for (int i = 0; i < shown; i++) {
                JSONObject a = apps.getJSONObject(i);
                double m = a.optDouble("minutes", 0);
                LinearLayout line = hbox();
                line.setGravity(Gravity.CENTER_VERTICAL);
                line.setPadding(0, dp(10), 0, 0);
                TextView appName = text(a.optString("name"), 14, Theme.text(this), true);
                appName.setLayoutParams(weighted(1f));
                line.addView(appName);
                line.addView(text(Math.round(m) + " phút", 13, Theme.muted(this), false));
                ac.addView(line);
                ac.addView(ratioBar(max > 0 ? (float) (m / max) : 0f, Theme.PRIMARY));
            }
        }
        pageBox.addView(ac);

        final JSONObject loc = sn.optJSONObject("location");
        if (loc != null && loc.has("lat") && loc.has("lng")) {
            LinearLayout lc = card(14);
            lc.addView(title("Vị trí gần nhất"));
            lc.addView(muted("Lúc " + loc.optString("at") + ", sai số khoảng " + loc.optInt("acc") + " m"));
            lc.addView(actionButton("Mở bản đồ", Theme.PRIMARY, 0xFFFFFFFF, false, on(new Action() {
                @Override
                public void run() {
                    String q = loc.optDouble("lat") + "," + loc.optDouble("lng");
                    try {
                        startActivity(new Intent(Intent.ACTION_VIEW, android.net.Uri.parse("geo:" + q + "?q=" + q)));
                    } catch (Exception e) {
                        Toast.makeText(MainActivity.this, "Máy chưa có ứng dụng bản đồ", Toast.LENGTH_LONG).show();
                    }
                }
            })), matchWrapView(8));
            pageBox.addView(lc);
        }

        LinearLayout gc = card(14);
        gc.addView(title("Ứng dụng trên máy con"));
        if (gameCount == 0) {
            gc.addView(muted("Chưa có danh sách. Bấm Quét ứng dụng."));
        } else {
            int shown = Math.min(gameCount, MAX_GAME_LINES);
            for (int j = 0; j < shown; j++) {
                JSONObject g = games.getJSONObject(j);
                LinearLayout row = hbox();
                row.setGravity(Gravity.CENTER_VERTICAL);
                row.setPadding(0, dp(8), 0, 0);
                TextView gname = text(g.optString("name"), 14, Theme.text(this), false);
                gname.setLayoutParams(weighted(1f));
                row.addView(gname);
                row.addView(text(Devices.sourceLabel(g.optString("source")), 12, Theme.muted(this), true));
                gc.addView(row);
            }
            if (gameCount > shown) gc.addView(muted("… và " + (gameCount - shown) + " ứng dụng khác"));
        }
        pageBox.addView(gc);
        final String deviceId = d.optString("id");
        pageBox.addView(actionButton("Chỉnh chính sách", Theme.PRIMARY, 0xFFFFFFFF, false, on(new Action() {
            @Override
            public void run() {
                showPolicyEditor(d);
            }
        })));
        pageBox.addView(actionButton("Quét ứng dụng", Theme.PRIMARY, 0xFFFFFFFF, true, on(new Action() {
            @Override
            public void run() {
                sendCommand(deviceId, "scan_games", 0);
            }
        })), matchWrapView(10));

        LinearLayout hc = card(14);
        hc.addView(title("Trang web bị chặn hôm nay"));
        if (hitCount == 0) {
            hc.addView(muted("Không có lần chặn nào hôm nay."));
        } else {
            for (int j = 0; j < Math.min(hitCount, MAX_HOSTS); j++) {
                JSONObject h = hits.getJSONObject(j);
                LinearLayout row = hbox();
                row.setGravity(Gravity.CENTER_VERTICAL);
                row.setPadding(0, dp(8), 0, 0);
                TextView host = text(h.optString("host"), 13, Theme.text(this), false);
                host.setTypeface(Typeface.MONOSPACE);
                host.setLayoutParams(weighted(1f));
                row.addView(host);
                row.addView(text(h.optInt("count") + " lần", 12, Theme.muted(this), true));
                hc.addView(row);
            }
        }
        pageBox.addView(hc);
    }

    // ---- Chinh sach theo ho so: dien thoai la noi cai dat ----

    private static final int MAX_POLICY_SITES = 300;
    private static final int MAX_POLICY_NAMES = 100;
    private static final String HHMM = "^([01]\\d|2[0-3]):[0-5]\\d$";
    private static final String DOMAIN = "^([a-z0-9-]+\\.)+[a-z]{2,63}$";

    /** "Facebook" -> facebook.com; "https://www.Example.com/abc" -> example.com. Rong neu khong hop le. */
    static String normalizeSite(String raw) {
        String s = raw == null ? "" : raw.trim().toLowerCase(Locale.ROOT);
        s = s.replaceFirst("^https?://", "").replaceFirst("^www\\.", "");
        int slash = s.indexOf('/');
        if (slash >= 0) s = s.substring(0, slash);
        if (s.isEmpty()) return "";
        if (!s.contains(".")) s = s.replace(" ", "") + ".com";
        return s.matches(DOMAIN) ? s : "";
    }

    private JSONObject snapshotOf(JSONObject d) {
        JSONObject st = d.optJSONObject("status");
        return st == null ? null : st.optJSONObject("snapshot");
    }

    private EditText numberField(LinearLayout parent, String label, int value) {
        EditText e = field(parent, label, "", String.valueOf(value), false);
        e.setInputType(InputType.TYPE_CLASS_NUMBER);
        return e;
    }

    private LinearLayout switchRow(LinearLayout parent, String label, boolean checked, CompoundButton.OnCheckedChangeListener l) {
        LinearLayout row = hbox();
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setPadding(0, dp(10), 0, dp(4));
        TextView t = text(label, 15, Theme.text(this), false);
        t.setLayoutParams(weighted(1f));
        row.addView(t);
        Switch sw = new Switch(this);
        sw.setChecked(checked);
        sw.setOnCheckedChangeListener(l);
        row.addView(sw);
        parent.addView(row);
        return row;
    }

    private void showPolicyEditor(final JSONObject d) {
        final String deviceId = d.optString("id");
        final JSONObject p = d.optJSONObject("policy") != null ? d.optJSONObject("policy") : new JSONObject();
        final JSONObject sn = snapshotOf(d);

        ScrollView scroll = new ScrollView(this);
        final LinearLayout box = vbox();
        box.setPadding(dp(20), dp(8), dp(20), dp(8));
        scroll.addView(box);

        box.addView(sectionLabel("Thời gian"));
        final EditText limit = numberField(box, "Giới hạn mỗi ngày (phút)", p.optInt("daily_limit_minutes", 120));
        final EditText start = field(box, "Giờ bắt đầu (HH:MM)", "07:00", p.optString("start", "07:00"), false);
        final EditText end = field(box, "Giờ kết thúc (HH:MM)", "21:00", p.optString("end", "21:00"), false);
        final EditText quota = numberField(box, "Giới hạn giờ game (phút, 0 = tắt)", p.optInt("game_quota_minutes", 0));

        box.addView(sectionLabel("Chặn"));
        final boolean[] flags = {
            p.optBoolean("block_youtube", true),
            p.optBoolean("block_shorts", true),
            p.optBoolean("block_gambling", true),
            p.optBoolean("track_apps", true),
            p.optBoolean("block_adult", true),
            p.optBoolean("block_social", false),
            p.optBoolean("block_video", false),
            p.optBoolean("block_game_web", false),
            p.optBoolean("safe_search", true),
            p.optBoolean("approve_new_apps", true),
            p.optBoolean("block_play_store", false),
        };
        switchRow(box, "YouTube", flags[0], new CompoundButton.OnCheckedChangeListener() {
            @Override public void onCheckedChanged(CompoundButton b, boolean on) { flags[0] = on; }
        });
        switchRow(box, "YouTube Shorts", flags[1], new CompoundButton.OnCheckedChangeListener() {
            @Override public void onCheckedChanged(CompoundButton b, boolean on) { flags[1] = on; }
        });
        switchRow(box, "Trang cá độ, cờ bạc", flags[2], new CompoundButton.OnCheckedChangeListener() {
            @Override public void onCheckedChanged(CompoundButton b, boolean on) { flags[2] = on; }
        });
        String[] catNames = {"Trang người lớn", "Mạng xã hội", "Trang video và phim", "Game trên web",
                "Bắt buộc tìm kiếm an toàn", "Điện thoại: ứng dụng mới cài phải chờ duyệt", "Điện thoại: chặn CH Play"};
        for (int i = 0; i < catNames.length; i++) {
            final int k = 4 + i;
            switchRow(box, catNames[i], flags[k], new CompoundButton.OnCheckedChangeListener() {
                @Override public void onCheckedChanged(CompoundButton b, boolean on) { flags[k] = on; }
            });
        }
        switchRow(box, "Ghi thời gian dùng ứng dụng", flags[3], new CompoundButton.OnCheckedChangeListener() {
            @Override public void onCheckedChanged(CompoundButton b, boolean on) { flags[3] = on; }
        });

        // Trang web bi chan
        box.addView(sectionLabel("Trang web bị chặn"));
        final List<String> sites = new ArrayList<>();
        JSONArray saved = p.optJSONArray("blocked_sites");
        if (saved != null) for (int i = 0; i < saved.length(); i++) sites.add(saved.optString(i));
        final LinearLayout siteBox = vbox();
        box.addView(siteBox);
        drawSites(siteBox, sites);
        box.addView(actionButton("+ Thêm trang web", Theme.PRIMARY, 0xFFFFFFFF, true, on(new Action() {
            @Override
            public void run() {
                askSite(siteBox, sites);
            }
        })), matchWrapView(8));
        box.addView(muted("Gõ tên như \"Facebook\" hoặc địa chỉ như w88.com. Chặn trên mọi trình duyệt của máy tính "
                + "và điện thoại của con."));

        // Game, ung dung tu nhap theo ten (vd. game danh bai doi thuong)
        box.addView(sectionLabel("Game, ứng dụng chặn theo tên"));
        final List<String> names = new ArrayList<>();
        JSONArray savedNames = p.optJSONArray("blocked_names");
        if (savedNames != null) for (int i = 0; i < savedNames.length(); i++) names.add(savedNames.optString(i));
        final LinearLayout nameBox = vbox();
        box.addView(nameBox);
        drawNames(nameBox, names);
        box.addView(actionButton("+ Thêm game hoặc ứng dụng", Theme.PRIMARY, 0xFFFFFFFF, true, on(new Action() {
            @Override
            public void run() {
                askName(nameBox, names);
            }
        })), matchWrapView(8));
        box.addView(muted("Gõ tên game hoặc ứng dụng, ví dụ game đánh bài, tài xỉu. Máy con đóng mọi ứng dụng có tên "
                + "chứa chữ này (không phân biệt dấu, ít nhất 3 chữ)."));

        // Ung dung tren may con
        box.addView(sectionLabel("Ứng dụng trên máy con"));
        final Set<String> blockedApps = new LinkedHashSet<>();
        JSONArray savedApps = p.optJSONArray("blocked_apps");
        if (savedApps != null) for (int i = 0; i < savedApps.length(); i++) blockedApps.add(savedApps.optString(i));
        final List<JSONObject> known = new ArrayList<>();
        JSONArray games = sn == null ? null : sn.optJSONArray("games");
        if (games != null) {
            Set<String> seen = new LinkedHashSet<>();
            for (int i = 0; i < games.length(); i++) {
                JSONObject g = games.optJSONObject(i);
                String exe = g == null ? "" : g.optString("exe");
                if (!exe.isEmpty() && seen.add(exe.toLowerCase(Locale.ROOT))) known.add(g);
            }
        }
        final EditText search = field(box, "", "Tìm ứng dụng…", "", false);
        final LinearLayout appBox = vbox();
        box.addView(appBox);
        final Runnable[] redraw = new Runnable[1];
        redraw[0] = new Runnable() {
            @Override
            public void run() {
                drawApps(appBox, known, blockedApps, search.getText().toString().trim().toLowerCase(Locale.ROOT), redraw[0]);
            }
        };
        search.addTextChangedListener(new TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s, int a, int b, int c) { }
            @Override public void onTextChanged(CharSequence s, int a, int b, int c) { redraw[0].run(); }
            @Override public void afterTextChanged(Editable e) { }
        });
        redraw[0].run();
        box.addView(muted("Bật công tắc để chặn. Ứng dụng đang chạy sẽ bị đóng. Danh sách cập nhật khi bấm Quét ứng dụng."));

        new AlertDialog.Builder(this)
                .setTitle("Chính sách: " + d.optString("name", "Máy con"))
                .setView(scroll)
                .setPositiveButton("Lưu", new DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(DialogInterface dlg, int which) {
                        try {
                            JSONObject pol = new JSONObject();
                            pol.put("daily_limit_minutes", Integer.parseInt(limit.getText().toString().trim()));
                            String st = start.getText().toString().trim();
                            String en = end.getText().toString().trim();
                            if (!st.matches(HHMM) || !en.matches(HHMM)) {
                                Toast.makeText(MainActivity.this, "Giờ phải theo dạng HH:MM", Toast.LENGTH_LONG).show();
                                return;
                            }
                            pol.put("start", st);
                            pol.put("end", en);
                            pol.put("game_quota_minutes", Integer.parseInt(quota.getText().toString().trim().isEmpty() ? "0" : quota.getText().toString().trim()));
                            pol.put("block_youtube", flags[0]);
                            pol.put("block_shorts", flags[1]);
                            pol.put("block_gambling", flags[2]);
                            pol.put("track_apps", flags[3]);
                            pol.put("block_adult", flags[4]);
                            pol.put("block_social", flags[5]);
                            pol.put("block_video", flags[6]);
                            pol.put("block_game_web", flags[7]);
                            pol.put("safe_search", flags[8]);
                            pol.put("approve_new_apps", flags[9]);
                            pol.put("block_play_store", flags[10]);
                            pol.put("blocked_names", new JSONArray(names));
                            pol.put("blocked_sites", new JSONArray(sites));
                            pol.put("blocked_apps", new JSONArray(new ArrayList<>(blockedApps)));
                            savePolicy(deviceId, pol);
                        } catch (Exception e) {
                            Toast.makeText(MainActivity.this, "Số liệu không hợp lệ", Toast.LENGTH_LONG).show();
                        }
                    }
                })
                .setNegativeButton("Hủy", null)
                .show();
    }

    private void drawSites(final LinearLayout box, final List<String> sites) {
        box.removeAllViews();
        if (sites.isEmpty()) {
            box.addView(muted("Chưa chặn trang web nào."));
            return;
        }
        for (final String site : new ArrayList<>(sites)) {
            LinearLayout row = hbox();
            row.setGravity(Gravity.CENTER_VERTICAL);
            row.setPadding(0, dp(8), 0, dp(4));
            TextView t = text(site, 15, Theme.text(this), false);
            t.setTypeface(Typeface.MONOSPACE);
            t.setLayoutParams(weighted(1f));
            row.addView(t);
            TextView x = text("Bỏ chặn", 13, Theme.DANGER, true);
            x.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View v) {
                    sites.remove(site);
                    drawSites(box, sites);
                }
            });
            row.addView(x);
            box.addView(row);
        }
    }

    private void drawNames(final LinearLayout box, final List<String> names) {
        box.removeAllViews();
        if (names.isEmpty()) {
            box.addView(muted("Chưa thêm tên nào."));
            return;
        }
        for (final String n : new ArrayList<>(names)) {
            LinearLayout row = hbox();
            row.setGravity(Gravity.CENTER_VERTICAL);
            row.setPadding(0, dp(8), 0, dp(4));
            TextView t = text(n, 15, Theme.text(this), false);
            t.setLayoutParams(weighted(1f));
            row.addView(t);
            TextView x = text("Bỏ chặn", 13, Theme.DANGER, true);
            x.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View v) {
                    names.remove(n);
                    drawNames(box, names);
                }
            });
            row.addView(x);
            box.addView(row);
        }
    }

    private void askName(final LinearLayout nameBox, final List<String> names) {
        final EditText input = new EditText(this);
        input.setSingleLine(true);
        input.setHint("Ví dụ: Tài xỉu");
        input.setPadding(dp(16), dp(12), dp(16), dp(12));
        new AlertDialog.Builder(this)
                .setTitle("Chặn game hoặc ứng dụng theo tên")
                .setView(input)
                .setPositiveButton("Thêm", new DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(DialogInterface d, int which) {
                        String n = input.getText().toString().trim().replaceAll("\\s+", " ");
                        String letters = n.replaceAll("[^\\p{L}\\p{N}]", "");
                        if (letters.length() < 3 || n.length() > 60 || n.matches(".*[<>\"\\\\].*")) {
                            Toast.makeText(MainActivity.this, "Tên cần từ 3 chữ trở lên", Toast.LENGTH_SHORT).show();
                            return;
                        }
                        for (String x : names) if (x.equalsIgnoreCase(n)) return;
                        if (names.size() >= MAX_POLICY_NAMES) {
                            Toast.makeText(MainActivity.this, "Tối đa " + MAX_POLICY_NAMES + " tên", Toast.LENGTH_SHORT).show();
                            return;
                        }
                        names.add(n);
                        drawNames(nameBox, names);
                    }
                })
                .setNegativeButton("Hủy", null)
                .show();
    }

    private void askSite(final LinearLayout siteBox, final List<String> sites) {
        final EditText input = new EditText(this);
        input.setSingleLine(true);
        input.setHint("Ví dụ: Facebook");
        input.setPadding(dp(16), dp(12), dp(16), dp(12));
        new AlertDialog.Builder(this)
                .setTitle("Thêm trang web bị chặn")
                .setView(input)
                .setPositiveButton("Thêm", new DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(DialogInterface d, int which) {
                        String site = normalizeSite(input.getText().toString());
                        if (site.isEmpty()) {
                            Toast.makeText(MainActivity.this, "Tên trang không hợp lệ", Toast.LENGTH_SHORT).show();
                            return;
                        }
                        if (sites.contains(site)) return;
                        if (sites.size() >= MAX_POLICY_SITES) {
                            Toast.makeText(MainActivity.this, "Tối đa " + MAX_POLICY_SITES + " trang", Toast.LENGTH_SHORT).show();
                            return;
                        }
                        sites.add(site);
                        drawSites(siteBox, sites);
                    }
                })
                .setNegativeButton("Hủy", null)
                .show();
    }

    private void drawApps(final LinearLayout box, List<JSONObject> known, final Set<String> blocked,
                          String filter, final Runnable redraw) {
        box.removeAllViews();
        int shown = 0;
        for (JSONObject g : known) {
            final String exe = g.optString("exe");
            String name = g.optString("name", exe);
            if (!filter.isEmpty() && !name.toLowerCase(Locale.ROOT).contains(filter)
                    && !exe.toLowerCase(Locale.ROOT).contains(filter)) continue;
            boolean on = false;
            for (String b : blocked) if (b.equalsIgnoreCase(exe)) on = true;
            final boolean wasOn = on;
            switchRow(box, name + "  ·  " + exe, on, new CompoundButton.OnCheckedChangeListener() {
                @Override
                public void onCheckedChanged(CompoundButton b, boolean checked) {
                    if (checked) {
                        blocked.add(exe);
                    } else {
                        for (String x : new ArrayList<>(blocked)) if (x.equalsIgnoreCase(exe)) blocked.remove(x);
                    }
                }
            });
            shown++;
        }
        if (shown == 0) box.addView(muted(known.isEmpty()
                ? "Chưa có danh sách ứng dụng. Bấm Quét ứng dụng trên trang này."
                : "Không tìm thấy ứng dụng khớp."));
    }

    private void savePolicy(final String deviceId, final JSONObject pol) {
        final String relay = prefs().getString(KEY_RELAY, DEFAULT_RELAY);
        final String token = prefs().getString(KEY_TOKEN, "");
        new Thread(new Runnable() {
            @Override
            public void run() {
                String msg;
                try {
                    JSONObject body = new JSONObject();
                    body.put("device_id", deviceId);
                    body.put("policy", pol);
                    RelayClient.post(relay, token, "/api/parent/policy", body.toString());
                    msg = "Đã lưu chính sách. Máy con sẽ nhận trong vài phút.";
                } catch (Exception e) {
                    msg = "Lưu thất bại: " + e.getMessage();
                }
                final String text = msg;
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        Toast.makeText(MainActivity.this, text, Toast.LENGTH_LONG).show();
                        lastLoad = 0;
                        loadDevices(true);
                    }
                });
            }
        }).start();
    }

    // ---- Tab Thong bao ----

    private void renderNotice() {
        pageBox.removeAllViews();
        pageBox.addView(sectionLabel("Thông báo trên điện thoại này"));
        LinearLayout c = card(0);
        LinearLayout row = hbox();
        row.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout tx = vbox();
        tx.setLayoutParams(weighted(1f));
        tx.addView(title("Báo khi con xin thêm giờ"));
        tx.addView(muted("Và khi máy con cài game, ứng dụng mới"));
        row.addView(tx);
        final Switch sw = new Switch(this);
        sw.setChecked(isWatching());
        sw.setOnCheckedChangeListener(new android.widget.CompoundButton.OnCheckedChangeListener() {
            @Override
            public void onCheckedChanged(android.widget.CompoundButton b, boolean on) {
                prefs().edit().putBoolean("watching", on).apply();
                if (on) {
                    startService(new Intent(MainActivity.this, WatchService.class));
                } else {
                    stopService(new Intent(MainActivity.this, WatchService.class));
                }
            }
        });
        row.addView(sw);
        c.addView(row);
        c.addView(muted("Khi bật, ứng dụng chạy nền và báo khi máy con bật, tắt, hết giờ dùng hoặc xin thêm giờ."));
        pageBox.addView(c);
    }

    // ---- Tab Cai dat ----

    private void renderSettings() {
        pageBox.removeAllViews();

        pageBox.addView(sectionLabel("Gỡ cài đặt máy con"));
        LinearLayout uc = card(0);
        uc.addView(muted("Trẻ cần mã 6 số đang hiện và khóa gỡ để gỡ phần mềm. Mã đổi mỗi 30 giây."));
        codeView = text("------", 36, Theme.PRIMARY, true);
        codeView.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);
        codeView.setGravity(Gravity.CENTER);
        codeView.setPadding(0, dp(10), 0, dp(2));
        uc.addView(codeView);
        countdownView = muted("");
        countdownView.setGravity(Gravity.CENTER);
        uc.addView(countdownView);
        TextView kl = muted("Khóa gỡ cài đặt");
        kl.setGravity(Gravity.CENTER);
        kl.setPadding(0, dp(10), 0, 0);
        uc.addView(kl);
        uninstallKeyView = text("", 20, Theme.text(this), true);
        uninstallKeyView.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);
        uninstallKeyView.setGravity(Gravity.CENTER);
        uninstallKeyView.setPadding(0, dp(4), 0, dp(4));
        uc.addView(uninstallKeyView);
        pageBox.addView(uc);

        pageBox.addView(sectionLabel("Ghép điện thoại"));
        LinearLayout pc = card(0);
        pc.addView(muted("Máy tính của con: mở trang Phụ huynh trên máy và quét mã QR. "
                + "Điện thoại của con: cài Nam Linh Shield, vào Cài đặt phụ huynh, bấm Tạo mã QR liên kết rồi quét. "
                + "Không cần máy tính."));
        pc.addView(actionButton("Quét QR để ghép máy", Theme.PRIMARY, 0xFFFFFFFF, false, on(new Action() {
            @Override
            public void run() {
                askProfileName();
            }
        })), matchWrapView(12));
        pageBox.addView(pc);

        renderShop();

        pageBox.addView(sectionLabel("Gia đình"));
        LinearLayout fc = card(0);
        fc.addView(muted("Mỗi gia đình chỉ thấy máy của con mình. Mời người thân (bố, mẹ, ông bà) cùng quản lý "
                + "bằng mã 8 số, không cần đăng ký tài khoản."));
        fc.addView(actionButton("Mời người thân cùng quản lý", Theme.PRIMARY, 0xFFFFFFFF, false, on(new Action() {
            @Override
            public void run() { createInvite(); }
        })), matchWrapView(12));
        fc.addView(actionButton("Tham gia gia đình bằng mã", Theme.PRIMARY, Theme.PRIMARY, true, on(new Action() {
            @Override
            public void run() { askJoinCode(); }
        })), matchWrapView(8));
        pageBox.addView(fc);

        pageBox.addView(sectionLabel("Kết nối nâng cao"));
        LinearLayout ec = card(0);
        final TextView toggle = title("Cài đặt kết nối ▾");
        ec.addView(muted("Chỉ cần khi ghép thủ công. Thông thường quét QR là đủ."));
        ec.addView(toggle);
        connectionBox = vbox();
        connectionBox.setVisibility(View.GONE);
        uninstallKeyInput = field(connectionBox, "Khóa gỡ cài đặt (8 ký tự)", "XXXX-XXXX",
                prefs().getString(KEY_UNINSTALL, ""), false);
        relayInput = field(connectionBox, "Địa chỉ relay", DEFAULT_RELAY,
                prefs().getString(KEY_RELAY, DEFAULT_RELAY), false);
        tokenInput = field(connectionBox, "Token phụ huynh", "Token",
                prefs().getString(KEY_TOKEN, ""), true);
        connectionBox.addView(actionButton("Lưu kết nối", Theme.PRIMARY, 0xFFFFFFFF, false, on(new Action() {
            @Override
            public void run() {
                saveConnection();
            }
        })), matchWrapView(12));
        ec.addView(connectionBox);
        toggle.setOnClickListener(on(new Action() {
            @Override
            public void run() {
                boolean show = connectionBox.getVisibility() != View.VISIBLE;
                connectionBox.setVisibility(show ? View.VISIBLE : View.GONE);
                toggle.setText(show ? "Cài đặt kết nối ▴" : "Cài đặt kết nối ▾");
            }
        }));
        pageBox.addView(ec);

        pageBox.addView(sectionLabel("Phiên bản"));
        LinearLayout vc = card(0);
        vc.addView(title("Phiên bản " + versionName()));
        vc.addView(muted("Ứng dụng tự kiểm tra bản mới khi mở. Có thể kiểm tra thủ công bên dưới."));
        vc.addView(actionButton("Kiểm tra cập nhật", Theme.PRIMARY, Theme.PRIMARY, true, on(new Action() {
            @Override
            public void run() {
                UpdateChecker.check(MainActivity.this, true);
            }
        })), matchWrapView(12));
        pageBox.addView(vc);

        refreshCode();
    }

    private LinearLayout.LayoutParams matchWrapView(int top) {
        return matchWrap(top);
    }

    private EditText field(LinearLayout parent, String label, String hint, String value, boolean password) {
        TextView l = muted(label);
        l.setPadding(0, dp(10), 0, dp(4));
        parent.addView(l);
        EditText e = new EditText(this);
        e.setHint(hint);
        e.setSingleLine(true);
        e.setTextColor(Theme.text(this));
        e.setHintTextColor(Theme.muted(this));
        e.setPadding(dp(12), dp(10), dp(12), dp(10));
        e.setBackground(Theme.outlined(Theme.muted(this), 12, this));
        e.setInputType(password
                ? (InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD)
                : InputType.TYPE_CLASS_TEXT);
        e.setText(value);
        parent.addView(e);
        return e;
    }

    private void saveConnection() {
        prefs().edit()
                .putString(KEY_UNINSTALL, uninstallKeyInput.getText().toString().trim().toUpperCase(Locale.ROOT))
                .putString(KEY_RELAY, relayInput.getText().toString().trim())
                .putString(KEY_TOKEN, tokenInput.getText().toString().trim())
                .apply();
        refreshCode();
        lastLoad = 0;
        loadDevices(true);
        Toast.makeText(this, "Đã lưu", Toast.LENGTH_SHORT).show();
    }
}
