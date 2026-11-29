package vn.namlinh.shield.parent;

import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Typeface;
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
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

/** App phu huynh: may con (trang thai, game, ung dung), thong bao, ma go cai dat, ket noi relay. */
public class MainActivity extends Activity {
    private static final String PREFS = "nls_parent";
    private static final String KEY_SECRET = "secret";
    private static final String KEY_RELAY = "relay_url";
    private static final String KEY_TOKEN = "parent_token";
    private static final String KEY_UNINSTALL = "uninstall_key";
    private static final int MAX_GAME_LINES = 30;
    private static final long REFRESH_GAP_MS = 60000L;

    private LinearLayout devicesBox;
    private TextView devicesMsg;
    private TextView codeView;
    private TextView countdownView;
    private TextView uninstallKeyView;
    private TextView watchStatus;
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

    private LinearLayout card() {
        LinearLayout c = new LinearLayout(this);
        c.setOrientation(LinearLayout.VERTICAL);
        c.setBackground(Theme.rounded(Theme.card(this), 16, this));
        c.setPadding(dp(18), dp(16), dp(18), dp(16));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        lp.setMargins(0, 0, 0, dp(14));
        c.setLayoutParams(lp);
        return c;
    }

    private TextView title(String text) {
        TextView t = new TextView(this);
        t.setText(text);
        t.setTextSize(17);
        t.setTextColor(Theme.text(this));
        t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setPadding(0, 0, 0, dp(6));
        return t;
    }

    private TextView heading(String text) {
        TextView t = new TextView(this);
        t.setText(text);
        t.setTextSize(14);
        t.setTextColor(Theme.PURPLE);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setPadding(0, dp(12), 0, dp(4));
        return t;
    }

    private TextView muted(String text) {
        TextView t = new TextView(this);
        t.setText(text);
        t.setTextSize(13);
        t.setTextColor(Theme.muted(this));
        return t;
    }

    private TextView line(String text) {
        TextView t = new TextView(this);
        t.setText(text);
        t.setTextSize(14);
        t.setTextColor(Theme.text(this));
        t.setPadding(0, dp(2), 0, dp(2));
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

    private Button button(String text, boolean primary, View.OnClickListener l) {
        Button b = new Button(this);
        b.setText(text);
        b.setAllCaps(false);
        b.setTextColor(primary ? 0xFFFFFFFF : Theme.PURPLE);
        b.setBackground(primary ? Theme.rounded(Theme.PURPLE, 12, this) : Theme.outlined(Theme.PURPLE, 12, this));
        b.setOnClickListener(l);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, dp(48));
        lp.setMargins(0, dp(10), 0, 0);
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

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Theme.bg(this));
        root.setPadding(dp(16), 0, dp(16), dp(24));

        // Tieu de
        LinearLayout header = new LinearLayout(this);
        header.setOrientation(LinearLayout.VERTICAL);
        header.setBackgroundColor(Theme.PURPLE);
        header.setPadding(dp(20), dp(28), dp(20), dp(22));
        TextView h1 = new TextView(this);
        h1.setText("Nam Linh Digital Shield");
        h1.setTextSize(22);
        h1.setTextColor(0xFFFFFFFF);
        h1.setTypeface(Typeface.DEFAULT_BOLD);
        TextView h2 = new TextView(this);
        h2.setText("Theo dõi máy con của bạn");
        h2.setTextSize(13);
        h2.setTextColor(0xE6FFFFFF);
        header.addView(h1);
        header.addView(h2);
        LinearLayout.LayoutParams hp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        hp.setMargins(-dp(16), 0, -dp(16), dp(16));
        header.setLayoutParams(hp);
        root.addView(header);

        // The 1: may con
        LinearLayout devicesCard = card();
        devicesCard.addView(title("Máy con"));
        devicesCard.addView(button("Làm mới", true, new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                loadDevices(true);
            }
        }));
        devicesMsg = muted("Đang tải...");
        devicesMsg.setPadding(0, dp(10), 0, 0);
        devicesCard.addView(devicesMsg);
        devicesBox = new LinearLayout(this);
        devicesBox.setOrientation(LinearLayout.VERTICAL);
        devicesCard.addView(devicesBox);
        root.addView(devicesCard);

        // The 2: thong bao
        LinearLayout watchCard = card();
        watchCard.addView(title("Thông báo"));
        watchStatus = muted("");
        watchCard.addView(watchStatus);
        watchCard.addView(button("Bật thông báo", true, new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                startService(new Intent(MainActivity.this, WatchService.class));
                updateWatchStatus(true);
            }
        }));
        watchCard.addView(button("Tắt thông báo", false, new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                stopService(new Intent(MainActivity.this, WatchService.class));
                updateWatchStatus(false);
            }
        }));
        root.addView(watchCard);

        // The 3: ma go cai dat
        LinearLayout codeCard = card();
        codeCard.addView(title("Mã gỡ cài đặt máy con"));
        codeCard.addView(muted("Mã 6 số đổi mỗi 30 giây. Trẻ nhập mã này khi gỡ phần mềm trên máy con."));
        codeView = new TextView(this);
        codeView.setTextSize(40);
        codeView.setTextColor(Theme.PURPLE);
        codeView.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);
        codeView.setGravity(Gravity.CENTER);
        codeView.setPadding(0, dp(12), 0, dp(4));
        codeCard.addView(codeView);
        countdownView = muted("");
        countdownView.setGravity(Gravity.CENTER);
        codeCard.addView(countdownView);
        codeCard.addView(heading("Khóa gỡ cài đặt"));
        codeCard.addView(muted("Khóa 8 ký tự do máy con tạo. Trẻ cần khóa này và mã 6 số ở trên để gỡ."));
        uninstallKeyView = new TextView(this);
        uninstallKeyView.setTextSize(22);
        uninstallKeyView.setTextColor(Theme.text(this));
        uninstallKeyView.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);
        uninstallKeyView.setGravity(Gravity.CENTER);
        uninstallKeyView.setPadding(0, dp(8), 0, dp(4));
        codeCard.addView(uninstallKeyView);
        root.addView(codeCard);

        // The 4: ket noi
        LinearLayout relayCard = card();
        relayCard.addView(title("Kết nối với máy con"));
        relayCard.addView(muted("Nhập khóa TOTP và khóa gỡ lấy từ tab Phụ huynh trên máy con."));
        secretInput = addField(relayCard, "Khóa TOTP", "Dán khóa TOTP", prefs().getString(KEY_SECRET, ""), false);
        uninstallKeyInput = addField(relayCard, "Khóa gỡ cài đặt (8 ký tự)", "XXXX-XXXX",
                prefs().getString(KEY_UNINSTALL, ""), false);
        relayInput = addField(relayCard, "Địa chỉ relay", "https://...", prefs().getString(KEY_RELAY, ""), false);
        tokenInput = addField(relayCard, "Token phụ huynh", "Token", prefs().getString(KEY_TOKEN, ""), true);
        relayCard.addView(button("Lưu kết nối", true, new View.OnClickListener() {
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
        root.addView(relayCard);

        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(Theme.bg(this));
        scroll.addView(root);
        setContentView(scroll);
        updateWatchStatus(false);
    }

    private void updateWatchStatus(boolean on) {
        watchStatus.setText(on
                ? "Đang bật. Ứng dụng báo khi con xin thêm giờ hoặc máy con cài game mới."
                : "Đang tắt. Bật để nhận thông báo khi con xin thêm giờ hoặc cài game mới.");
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
            countdownView.setText("Chưa có khóa TOTP. Nhập khóa rồi bấm Lưu kết nối.");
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

    private static String stateText(String state) {
        if ("locked".equals(state)) return "Đã khóa";
        if ("warn".equals(state)) return "Sắp hết giờ";
        if ("ok".equals(state) || "active".equals(state)) return "Đang hoạt động";
        if (state == null || state.isEmpty()) return "Chưa rõ";
        return state;
    }

    private void loadDevices(boolean force) {
        final String relay = prefs().getString(KEY_RELAY, "");
        final String token = prefs().getString(KEY_TOKEN, "");
        if (relay.isEmpty() || token.isEmpty()) {
            devicesMsg.setText("Nhập địa chỉ relay và token ở mục Kết nối, rồi bấm Lưu kết nối.");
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

    private void renderDevices(String json) {
        devicesBox.removeAllViews();
        try {
            JSONArray devices = new JSONObject(json).optJSONArray("devices");
            if (devices == null || devices.length() == 0) {
                devicesMsg.setText("Chưa có máy con nào liên kết.");
                return;
            }
            devicesMsg.setText("Cập nhật lúc " + new java.text.SimpleDateFormat("HH:mm", java.util.Locale.US)
                    .format(new java.util.Date()));
            for (int i = 0; i < devices.length(); i++) {
                devicesBox.addView(deviceCard(devices.getJSONObject(i)));
            }
        } catch (Exception e) {
            devicesMsg.setText("Dữ liệu không đọc được: " + e.getMessage());
        }
    }

    private LinearLayout deviceCard(JSONObject d) throws Exception {
        LinearLayout c = new LinearLayout(this);
        c.setOrientation(LinearLayout.VERTICAL);
        c.setBackground(Theme.outlined(Theme.muted(this), 12, this));
        c.setPadding(dp(14), dp(12), dp(14), dp(12));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        lp.setMargins(0, dp(12), 0, 0);
        c.setLayoutParams(lp);

        c.addView(title(d.optString("name", "Máy con")));
        JSONObject st = d.optJSONObject("status");
        if (st == null) {
            c.addView(muted("Chưa có dữ liệu. Máy con cần đang bật và kết nối."));
            return c;
        }

        int used = st.optInt("used_minutes");
        int limit = st.optInt("limit_minutes");
        c.addView(line("Trạng thái: " + stateText(st.optString("state"))));
        if (limit > 0) {
            ProgressBar bar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
            bar.setMax(limit);
            bar.setProgress(Math.min(used, limit));
            LinearLayout.LayoutParams blp = new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT, dp(8));
            blp.setMargins(0, dp(6), 0, dp(4));
            bar.setLayoutParams(blp);
            c.addView(bar);
            c.addView(muted("Đã dùng " + used + " / " + limit + " phút hôm nay"));
        } else {
            c.addView(muted("Đã dùng " + used + " phút hôm nay (chưa đặt giới hạn)"));
        }

        JSONObject sn = st.optJSONObject("snapshot");
        if (sn == null) return c;

        JSONObject gq = sn.optJSONObject("game_quota");
        if (gq != null && gq.optInt("limit_minutes") > 0) {
            c.addView(line("Giờ chơi game: " + gq.optInt("used_minutes") + " / "
                    + gq.optInt("limit_minutes") + " phút"));
        }

        JSONArray games = sn.optJSONArray("games");
        c.addView(heading("Game đã cài (" + (games == null ? 0 : games.length()) + ")"));
        if (games == null || games.length() == 0) {
            c.addView(muted("Chưa phát hiện game nào."));
        } else {
            int shown = Math.min(games.length(), MAX_GAME_LINES);
            for (int j = 0; j < shown; j++) {
                JSONObject g = games.getJSONObject(j);
                c.addView(line("• " + g.optString("name") + "  (" + Devices.sourceLabel(g.optString("source")) + ")"));
            }
            if (games.length() > shown) {
                c.addView(muted("… và " + (games.length() - shown) + " game khác"));
            }
        }

        JSONArray apps = sn.optJSONArray("top_apps");
        if (apps != null && apps.length() > 0) {
            c.addView(heading("Ứng dụng dùng nhiều"));
            for (int j = 0; j < Math.min(apps.length(), 5); j++) {
                JSONObject a = apps.getJSONObject(j);
                c.addView(line("• " + a.optString("name") + " - " + Math.round(a.optDouble("minutes")) + " phút"));
            }
        }

        JSONArray hits = sn.optJSONArray("dns_hits");
        if (hits != null && hits.length() > 0) {
            c.addView(heading("Trang web bị chặn hôm nay"));
            for (int j = 0; j < Math.min(hits.length(), 5); j++) {
                JSONObject h = hits.getJSONObject(j);
                c.addView(line("• " + h.optString("host") + " (" + h.optInt("count") + " lần)"));
            }
        }
        return c;
    }
}
