package vn.namlinh.shield.parent;

import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.os.Handler;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.Switch;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

/** App phu huynh: tong quan may con, lenh nhanh (cong gio, khoa), thong bao, ma go cai dat, ket noi. */
public class MainActivity extends Activity {
    private static final String PREFS = "nls_parent";
    private static final String KEY_SECRET = "secret";
    private static final String KEY_RELAY = "relay_url";
    private static final String KEY_TOKEN = "parent_token";
    private static final String KEY_UNINSTALL = "uninstall_key";
    /** Relay mac dinh, phu huynh khong can nhap. */
    static final String DEFAULT_RELAY = "https://namlinh-shield-relay.namlinh.workers.dev";
    private static final int MAX_GAME_LINES = 30;
    private static final int REQ_QR = 7;
    private static final long REFRESH_GAP_MS = 60000L;

    private static final int GREEN = 0xFF059669;
    private static final int RED = 0xFFDC2626;
    private static final int AMBER = 0xFFD97706;

    private LinearLayout content;
    private LinearLayout connectionBox;
    private TextView devicesMsg;
    private TextView codeView;
    private TextView countdownView;
    private TextView uninstallKeyView;
    private EditText secretInput;
    private EditText uninstallKeyInput;
    private EditText relayInput;
    private EditText tokenInput;
    private long lastLoad = 0;
    private final Handler handler = new Handler();
    private final Runnable tick = new Runnable() {
        @Override
        public void run() {
            refreshCode();
            handler.postDelayed(this, 500);
        }
    };

    private SharedPreferences prefs() {
        return getSharedPreferences(PREFS, MODE_PRIVATE);
    }

    private int dp(int v) {
        return Theme.dp(this, v);
    }

    private LinearLayout.LayoutParams matchWrap(int top) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        lp.setMargins(0, dp(top), 0, 0);
        return lp;
    }

    private LinearLayout card(int top) {
        LinearLayout c = new LinearLayout(this);
        c.setOrientation(LinearLayout.VERTICAL);
        c.setBackground(Theme.rounded(Theme.card(this), 18, this));
        c.setPadding(dp(18), dp(16), dp(18), dp(16));
        c.setLayoutParams(matchWrap(top));
        return c;
    }

    private TextView sectionLabel(String text) {
        TextView t = new TextView(this);
        t.setText(text.toUpperCase());
        t.setTextSize(12);
        t.setLetterSpacing(0.06f);
        t.setTextColor(Theme.muted(this));
        t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setPadding(dp(4), dp(18), 0, dp(8));
        return t;
    }

    private TextView title(String text) {
        TextView t = new TextView(this);
        t.setText(text);
        t.setTextSize(17);
        t.setTextColor(Theme.text(this));
        t.setTypeface(Typeface.DEFAULT_BOLD);
        return t;
    }

    private TextView muted(String text) {
        TextView t = new TextView(this);
        t.setText(text);
        t.setTextSize(13);
        t.setTextColor(Theme.muted(this));
        t.setPadding(0, dp(2), 0, dp(2));
        return t;
    }

    private TextView big(String text, int color) {
        TextView t = new TextView(this);
        t.setText(text);
        t.setTextSize(22);
        t.setTextColor(color);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        return t;
    }

    /** Chip nho: nen mo, chu mau. */
    private TextView chip(String text, int color) {
        TextView t = new TextView(this);
        t.setText(text);
        t.setTextSize(12);
        t.setTextColor(color);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setPadding(dp(10), dp(4), dp(10), dp(4));
        GradientDrawable g = new GradientDrawable();
        g.setColor((color & 0x00FFFFFF) | 0x22000000);
        g.setCornerRadius(dp(20));
        t.setBackground(g);
        return t;
    }

    private EditText addField(LinearLayout parent, String label, String hint, String value, boolean password) {
        TextView l = muted(label);
        l.setPadding(0, dp(10), 0, dp(4));
        parent.addView(l);
        EditText e = new EditText(this);
        e.setHint(hint);
        e.setSingleLine(true);
        e.setTextColor(Theme.text(this));
        e.setHintTextColor(Theme.muted(this));
        e.setPadding(dp(12), dp(10), dp(12), dp(10));
        e.setBackground(Theme.outlined(Theme.muted(this), 10, this));
        e.setInputType(password
                ? (InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD)
                : InputType.TYPE_CLASS_TEXT);
        e.setText(value);
        parent.addView(e);
        return e;
    }

    private Button button(String text, int fill, int textColor, boolean outlined, View.OnClickListener l) {
        Button b = new Button(this);
        b.setText(text);
        b.setAllCaps(false);
        b.setTextSize(14);
        b.setTypeface(Typeface.DEFAULT_BOLD);
        b.setTextColor(textColor);
        b.setBackground(outlined ? Theme.outlined(fill, 14, this) : Theme.rounded(fill, 14, this));
        b.setOnClickListener(l);
        b.setLayoutParams(matchWrap(0));
        return b;
    }

    private Button tileButton(String text, int color, View.OnClickListener l) {
        Button b = button(text, color, 0xFFFFFFFF, false, l);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, dp(46), 1f);
        lp.setMargins(dp(4), dp(12), dp(4), 0);
        b.setLayoutParams(lp);
        return b;
    }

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

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Theme.bg(this));
        root.setPadding(dp(16), 0, dp(16), dp(28));

        // Dau trang
        LinearLayout header = new LinearLayout(this);
        header.setOrientation(LinearLayout.HORIZONTAL);
        header.setGravity(Gravity.CENTER_VERTICAL);
        header.setBackgroundColor(Theme.PURPLE);
        header.setPadding(dp(20), dp(30), dp(12), dp(22));
        LinearLayout titles = new LinearLayout(this);
        titles.setOrientation(LinearLayout.VERTICAL);
        titles.setLayoutParams(new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f));
        TextView h1 = new TextView(this);
        h1.setText("Nam Linh Shield");
        h1.setTextSize(22);
        h1.setTextColor(0xFFFFFFFF);
        h1.setTypeface(Typeface.DEFAULT_BOLD);
        TextView h2 = new TextView(this);
        h2.setText("Theo dõi máy con của bạn");
        h2.setTextSize(13);
        h2.setTextColor(0xE6FFFFFF);
        titles.addView(h1);
        titles.addView(h2);
        header.addView(titles);
        TextView refresh = new TextView(this);
        refresh.setText("Làm mới");
        refresh.setTextColor(0xFFFFFFFF);
        refresh.setTypeface(Typeface.DEFAULT_BOLD);
        refresh.setPadding(dp(14), dp(10), dp(14), dp(10));
        GradientDrawable pill = new GradientDrawable();
        pill.setColor(0x33FFFFFF);
        pill.setCornerRadius(dp(20));
        refresh.setBackground(pill);
        refresh.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                loadDevices(true);
            }
        });
        header.addView(refresh);
        LinearLayout.LayoutParams hp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        hp.setMargins(-dp(16), 0, -dp(16), dp(8));
        header.setLayoutParams(hp);
        root.addView(header);

        // Noi dung: may con (nap sau khi tai)
        root.addView(sectionLabel("Máy con"));
        devicesMsg = muted("Đang tải...");
        root.addView(devicesMsg);
        content = new LinearLayout(this);
        content.setOrientation(LinearLayout.VERTICAL);
        root.addView(content);

        // Thong bao
        root.addView(sectionLabel("Thông báo"));
        LinearLayout watchCard = card(0);
        LinearLayout watchRow = new LinearLayout(this);
        watchRow.setOrientation(LinearLayout.HORIZONTAL);
        watchRow.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout watchText = new LinearLayout(this);
        watchText.setOrientation(LinearLayout.VERTICAL);
        watchText.setLayoutParams(new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f));
        watchText.addView(title("Báo khi con xin thêm giờ"));
        watchText.addView(muted("Và khi máy con cài game mới"));
        watchRow.addView(watchText);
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
        watchRow.addView(sw);
        watchCard.addView(watchRow);
        root.addView(watchCard);

        // Ma go cai dat
        root.addView(sectionLabel("Gỡ cài đặt máy con"));
        LinearLayout codeCard = card(0);
        codeCard.addView(muted("Mã 6 số đổi mỗi 30 giây. Trẻ cần mã này và khóa gỡ để gỡ phần mềm."));
        codeView = new TextView(this);
        codeView.setTextSize(38);
        codeView.setTextColor(Theme.PURPLE);
        codeView.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);
        codeView.setGravity(Gravity.CENTER);
        codeView.setPadding(0, dp(10), 0, dp(2));
        codeCard.addView(codeView);
        countdownView = muted("");
        countdownView.setGravity(Gravity.CENTER);
        codeCard.addView(countdownView);
        codeCard.addView(muted("Khóa gỡ cài đặt"));
        uninstallKeyView = new TextView(this);
        uninstallKeyView.setTextSize(20);
        uninstallKeyView.setTextColor(Theme.text(this));
        uninstallKeyView.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);
        uninstallKeyView.setGravity(Gravity.CENTER);
        uninstallKeyView.setPadding(0, dp(4), 0, dp(4));
        codeCard.addView(uninstallKeyView);
        root.addView(codeCard);

        // Ket noi (an mac dinh, phu huynh chi can dan khoa mot lan)
        root.addView(sectionLabel("Kết nối"));
        LinearLayout connCard = card(0);
        TextView toggle = title("Cài đặt kết nối ▾");
        toggle.setPadding(0, 0, 0, 0);
        connCard.addView(muted("Mở trang Phụ huynh trên máy con và quét mã QR để ghép. Không cần nhập gì."));
        connCard.addView(button("Quét QR để ghép máy", Theme.PURPLE, 0xFFFFFFFF, false, new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                startActivityForResult(new Intent(MainActivity.this, QrScanActivity.class), REQ_QR);
            }
        }));
        connCard.addView(toggle);
        connectionBox = new LinearLayout(this);
        connectionBox.setOrientation(LinearLayout.VERTICAL);
        connectionBox.setVisibility(View.GONE);
        secretInput = addField(connectionBox, "Khóa TOTP (dán từ máy con)", "Dán khóa TOTP",
                prefs().getString(KEY_SECRET, ""), false);
        uninstallKeyInput = addField(connectionBox, "Khóa gỡ cài đặt (8 ký tự)", "XXXX-XXXX",
                prefs().getString(KEY_UNINSTALL, ""), false);
        relayInput = addField(connectionBox, "Địa chỉ relay", DEFAULT_RELAY,
                prefs().getString(KEY_RELAY, DEFAULT_RELAY), false);
        tokenInput = addField(connectionBox, "Token phụ huynh", "Token",
                prefs().getString(KEY_TOKEN, ""), true);
        connectionBox.addView(button("Lưu kết nối", Theme.PURPLE, 0xFFFFFFFF, false, new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                prefs().edit()
                        .putString(KEY_SECRET, secretInput.getText().toString().trim())
                        .putString(KEY_UNINSTALL, uninstallKeyInput.getText().toString().trim().toUpperCase())
                        .putString(KEY_RELAY, relayInput.getText().toString().trim())
                        .putString(KEY_TOKEN, tokenInput.getText().toString().trim())
                        .apply();
                refreshCode();
                loadDevices(true);
                Toast.makeText(MainActivity.this, "Đã lưu", Toast.LENGTH_SHORT).show();
            }
        }));
        connCard.addView(connectionBox);
        toggle.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                boolean show = connectionBox.getVisibility() != View.VISIBLE;
                connectionBox.setVisibility(show ? View.VISIBLE : View.GONE);
                ((TextView) v).setText(show ? "Cài đặt kết nối ▴" : "Cài đặt kết nối ▾");
            }
        });
        root.addView(connCard);

        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(Theme.bg(this));
        scroll.addView(root);
        setContentView(scroll);
        UpdateChecker.check(this, false);
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == REQ_QR && resultCode == RESULT_OK && data != null) {
            pairFromPayload(data.getStringExtra(QrScanActivity.EXTRA_PAYLOAD));
        }
    }

    /**
     * Doc noi dung QR: luu khoa TOTP, khoa go va relay, roi doi ma ghep lay token phu huynh rieng.
     * Khoa khong di qua relay; relay chi thay ma ghep dung mot lan.
     */
    private void pairFromPayload(final String payload) {
        final JSONObject data;
        try {
            data = new JSONObject(payload == null ? "" : payload);
        } catch (Exception e) {
            Toast.makeText(this, "Mã QR không đúng định dạng", Toast.LENGTH_LONG).show();
            return;
        }
        if (data.optInt("v") != 1) {
            Toast.makeText(this, "Mã QR không phải của Nam Linh Shield", Toast.LENGTH_LONG).show();
            return;
        }
        final String relay = data.optString("relay");
        final String code = data.optString("code");
        final String totp = data.optString("totp");
        final String uk = data.optString("uk");
        if (relay.isEmpty() || code.isEmpty() || totp.isEmpty() || uk.isEmpty()) {
            Toast.makeText(this, "Mã QR thiếu thông tin", Toast.LENGTH_LONG).show();
            return;
        }
        prefs().edit()
                .putString(KEY_SECRET, totp)
                .putString(KEY_UNINSTALL, uk.toUpperCase())
                .putString(KEY_RELAY, relay)
                .apply();
        refreshCode();
        devicesMsg.setText("Đang ghép điện thoại...");
        new Thread(new Runnable() {
            @Override
            public void run() {
                String message;
                try {
                    JSONObject body = new JSONObject();
                    body.put("code", code);
                    String resp = RelayClient.post(relay, "", "/api/parent/pair", body.toString());
                    String token = new JSONObject(resp).optString("token");
                    if (token.isEmpty()) throw new IllegalStateException("relay không cấp token");
                    prefs().edit().putString(KEY_TOKEN, token).apply();
                    message = "Đã ghép điện thoại. Có thể bắt đầu theo dõi.";
                } catch (Exception e) {
                    message = "Ghép thất bại: " + e.getMessage() + ". Tạo mã QR mới trên máy con.";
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
        return getSharedPreferences(PREFS, MODE_PRIVATE).getBoolean("watching", false);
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
    }

    private void refreshCode() {
        String uk = prefs().getString(KEY_UNINSTALL, "");
        uninstallKeyView.setText(uk.isEmpty() ? "Chưa có khóa" : uk);
        String secret = prefs().getString(KEY_SECRET, "");
        if (secret.isEmpty()) {
            codeView.setText("------");
            countdownView.setText("Chưa có khóa TOTP. Mở \"Cài đặt kết nối\" để nhập.");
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

    // ---- May con ----

    private void loadDevices(boolean force) {
        final String relay = prefs().getString(KEY_RELAY, DEFAULT_RELAY);
        final String token = prefs().getString(KEY_TOKEN, "");
        if (token.isEmpty()) {
            devicesMsg.setText("Nhập token phụ huynh ở mục Cài đặt kết nối.");
            return;
        }
        if (!force && System.currentTimeMillis() - lastLoad < REFRESH_GAP_MS) return;
        lastLoad = System.currentTimeMillis();
        devicesMsg.setText("Đang tải...");
        new Thread(new Runnable() {
            @Override
            public void run() {
                final String json;
                try {
                    json = RelayClient.get(relay, token, "/api/parent/devices");
                } catch (final Exception e) {
                    runOnUiThread(new Runnable() {
                        @Override
                        public void run() {
                            devicesMsg.setText("Không tải được: " + e.getMessage());
                        }
                    });
                    return;
                }
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        renderDevices(json);
                    }
                });
            }
        }).start();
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

    private static String stateLabel(String state) {
        if ("locked".equals(state)) return "Đã khóa";
        if ("warn".equals(state)) return "Sắp hết giờ";
        if ("ok".equals(state) || "active".equals(state)) return "Đang dùng được";
        if ("limit_reached".equals(state)) return "Hết giờ dùng";
        if ("outside_hours".equals(state)) return "Ngoài giờ cho phép";
        if (state == null || state.isEmpty()) return "Chưa rõ";
        return state;
    }

    private static int stateColor(String state) {
        if ("locked".equals(state) || "exhausted".equals(state)) return RED;
        if ("warn".equals(state)) return AMBER;
        return GREEN;
    }

    private void renderDevices(String json) {
        content.removeAllViews();
        try {
            JSONArray devices = new JSONObject(json).optJSONArray("devices");
            if (devices == null || devices.length() == 0) {
                devicesMsg.setText("Chưa có máy con nào. Máy con cần đăng ký với relay này.");
                return;
            }
            devicesMsg.setText("Cập nhật lúc " + new java.text.SimpleDateFormat("HH:mm", java.util.Locale.US)
                    .format(new java.util.Date()));
            for (int i = 0; i < devices.length(); i++) {
                addDevice(devices.getJSONObject(i));
            }
        } catch (Exception e) {
            devicesMsg.setText("Dữ liệu không đọc được: " + e.getMessage());
        }
    }

    private void addDevice(final JSONObject d) throws Exception {
        final String id = d.optString("id");
        String name = d.optString("name", "Máy con");
        JSONObject st = d.optJSONObject("status");

        // The trang thai
        LinearLayout status = card(14);
        LinearLayout top = new LinearLayout(this);
        top.setOrientation(LinearLayout.HORIZONTAL);
        top.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout left = new LinearLayout(this);
        left.setOrientation(LinearLayout.VERTICAL);
        left.setLayoutParams(new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f));
        left.addView(title(name));
        long lastSeen = d.optLong("last_seen", 0);
        boolean online = Devices.online(d, System.currentTimeMillis());
        TextView presence = new TextView(this);
        presence.setTextSize(13);
        presence.setTypeface(Typeface.DEFAULT_BOLD);
        if (online) {
            presence.setText("● Đang bật");
            presence.setTextColor(GREEN);
        } else {
            presence.setText("● Đang tắt" + (lastSeen > 0 ? " · từ " + timeOf(lastSeen) : ""));
            presence.setTextColor(Theme.muted(this));
        }
        left.addView(presence);
        if (st == null) {
            left.addView(muted("Chưa có dữ liệu. Máy con cần đang bật và kết nối."));
            top.addView(left);
            status.addView(top);
            content.addView(status);
            return;
        }
        String state = st.optString("state");
        if (online) {
            left.addView(big(stateLabel(state), stateColor(state)));
        } else {
            left.addView(big(stateLabel(state) + " (lần cuối)", Theme.muted(this)));
        }
        String cur = Devices.currentApp(d);
        if (online && !cur.isEmpty()) {
            left.addView(line("Đang dùng: " + cur));
        }
        top.addView(left);
        int used = st.optInt("used_minutes");
        int limit = st.optInt("limit_minutes");
        top.addView(chip((limit > 0 ? used + "/" + limit + " phút" : used + " phút"), 0xFF4B5563));
        status.addView(top);

        if (limit > 0) {
            ProgressBar bar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
            bar.setMax(limit);
            bar.setProgress(Math.min(used, limit));
            LinearLayout.LayoutParams blp = new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT, dp(8));
            blp.setMargins(0, dp(12), 0, 0);
            bar.setLayoutParams(blp);
            status.addView(bar);
        }

        LinearLayout actions = new LinearLayout(this);
        actions.setOrientation(LinearLayout.HORIZONTAL);
        actions.addView(tileButton("+15 phút", Theme.PURPLE, new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                sendCommand(id, "grant_minutes", 15);
            }
        }));
        actions.addView(tileButton("Khóa ngay", RED, new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                sendCommand(id, "lock_now", 0);
            }
        }));
        status.addView(actions);

        LinearLayout emergency = new LinearLayout(this);
        emergency.setOrientation(LinearLayout.HORIZONTAL);
        emergency.setPadding(0, dp(8), 0, 0);
        emergency.addView(tileButton("Khóa khẩn cấp", RED, new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                sendCommand(id, "emergency_lock", 0);
                showEmergencyCode(true);
            }
        }));
        emergency.addView(tileButton("Xem mã", Theme.PURPLE, new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                showEmergencyCode(false);
            }
        }));
        emergency.addView(tileButton("Mở khóa", Theme.OK, new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                sendCommand(id, "emergency_unlock", 0);
            }
        }));
        status.addView(emergency);
        if (!online) {
            status.addView(muted("Số liệu bên dưới là lần cuối máy con kết nối. Lệnh sẽ áp dụng khi máy bật lại."));
        }
        content.addView(status);

        // Bao ve: luoi 2 cot
        JSONObject sn = st.optJSONObject("snapshot");
        if (sn == null) return;
        JSONArray games = sn.optJSONArray("games");
        int gameCount = games == null ? 0 : games.length();
        JSONObject gq = sn.optJSONObject("game_quota");
        String gameSub = gq != null && gq.optInt("limit_minutes") > 0
                ? gq.optInt("used_minutes") + "/" + gq.optInt("limit_minutes") + " phút"
                : "Chưa đặt giới hạn";
        JSONArray hits = sn.optJSONArray("dns_hits");
        int hitCount = hits == null ? 0 : hits.length();
        JSONArray apps = sn.optJSONArray("top_apps");
        String topApp = apps != null && apps.length() > 0 ? apps.getJSONObject(0).optString("name") : "Chưa có";

        content.addView(sectionLabel("Bảo vệ"));
        content.addView(tile(new String[] {"Game đã cài", gameCount + " game", gameSub},
                new String[] {"Web bị chặn", hitCount + " trang", hitCount > 0 ? "hôm nay" : "Không có"}));
        content.addView(tile(new String[] {"Ứng dụng dùng nhiều", topApp, apps == null ? "" : "top đầu"},
                new String[] {"Giờ game", gq != null && gq.optInt("limit_minutes") > 0 ? "Đang đặt" : "Tắt",
                        gameSub}));

        // Danh sach game
        if (gameCount > 0) {
            LinearLayout gcard = card(14);
            gcard.addView(title("Game đã cài"));
            int shown = Math.min(gameCount, MAX_GAME_LINES);
            for (int j = 0; j < shown; j++) {
                JSONObject g = games.getJSONObject(j);
                String src = g.optString("source");
                String label = "installed".equals(src) ? "" : "  ·  " + Devices.sourceLabel(src);
                gcard.addView(muted("• " + g.optString("name") + label));
            }
            if (gameCount > shown) gcard.addView(muted("… và " + (gameCount - shown) + " game khác"));
            content.addView(gcard);
        }

        if (hitCount > 0) {
            LinearLayout hcard = card(14);
            hcard.addView(title("Trang web bị chặn hôm nay"));
            for (int j = 0; j < Math.min(hitCount, 8); j++) {
                JSONObject h = hits.getJSONObject(j);
                hcard.addView(muted("• " + h.optString("host") + "  (" + h.optInt("count") + " lần)"));
            }
            content.addView(hcard);
        }
    }

    /** Hien ma khan cap 8 so (doi moi 5 phut), tinh tu khoa TOTP da luu tren dien thoai. */
    private void showEmergencyCode(final boolean afterLock) {
        final String secret = prefs().getString(KEY_SECRET, "");
        if (secret.isEmpty()) {
            Toast.makeText(this, "Chưa có khóa bí mật. Hãy ghép máy lại.", Toast.LENGTH_LONG).show();
            return;
        }
        try {
            long now = System.currentTimeMillis() / 1000L;
            String code = Totp.emergencyCode(secret, now);
            int left = Totp.emergencySecondsLeft(now);
            String text = "Mã khẩn cấp: " + code + "\n\nĐổi sau " + (left / 60) + " phút " + (left % 60) + " giây."
                    + "\n\nNhập mã này trên màn hình khóa của con để mở máy."
                    + (afterLock ? "\n\nMã mới sẽ tự đổi theo thời gian. Mở khóa bằng nút \"Mở khóa\"." : "");
            new android.app.AlertDialog.Builder(this)
                    .setTitle("Mã khẩn cấp")
                    .setMessage(text)
                    .setPositiveButton("Đóng", null)
                    .show();
        } catch (Exception e) {
            Toast.makeText(this, "Không tính được mã: " + e.getMessage(), Toast.LENGTH_LONG).show();
        }
    }

    private TextView line(String text) {
        TextView t = new TextView(this);
        t.setText(text);
        t.setTextSize(14);
        t.setTextColor(Theme.text(this));
        t.setPadding(0, dp(2), 0, dp(2));
        return t;
    }

    private static String timeOf(long ms) {
        return new java.text.SimpleDateFormat("HH:mm dd/MM", java.util.Locale.US).format(new java.util.Date(ms));
    }

    /** Hai o thong ke canh nhau, moi o hai dong. */
    private LinearLayout tile(String[] left, String[] right) {
        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setLayoutParams(matchWrap(12));
        row.addView(statTile(left));
        View gap = new View(this);
        gap.setLayoutParams(new LinearLayout.LayoutParams(dp(10), 1));
        row.addView(gap);
        row.addView(statTile(right));
        return row;
    }

    private LinearLayout statTile(String[] parts) {
        LinearLayout t = new LinearLayout(this);
        t.setOrientation(LinearLayout.VERTICAL);
        t.setBackground(Theme.rounded(Theme.card(this), 16, this));
        t.setPadding(dp(14), dp(14), dp(14), dp(14));
        t.setLayoutParams(new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f));
        TextView a = muted(parts[0]);
        a.setTypeface(Typeface.DEFAULT_BOLD);
        TextView b = title(parts[1]);
        b.setTextSize(16);
        TextView c = muted(parts[2]);
        t.addView(a);
        t.addView(b);
        t.addView(c);
        return t;
    }
}
