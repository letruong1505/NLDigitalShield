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
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

/** App phu huynh: ma go cai dat, ket noi relay, thong bao khi con xin them gio, thong tin may con. */
public class MainActivity extends Activity {
    private static final String PREFS = "nls_parent";
    private static final String KEY_SECRET = "secret";
    private static final String KEY_RELAY = "relay_url";
    private static final String KEY_TOKEN = "parent_token";
    private static final String KEY_UNINSTALL = "uninstall_key";

    private TextView codeView;
    private TextView countdownView;
    private TextView devicesView;
    private TextView watchStatus;
    private TextView uninstallKeyView;
    private EditText uninstallKeyInput;
    private EditText secretInput;
    private EditText relayInput;
    private EditText tokenInput;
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
        t.setPadding(0, 0, 0, dp(8));
        return t;
    }

    private TextView muted(String text) {
        TextView t = new TextView(this);
        t.setText(text);
        t.setTextSize(13);
        t.setTextColor(Theme.muted(this));
        return t;
    }

    /** Them nhan + o nhap vao the parent. */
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
            // Android 13+ can quyen gui thong bao. Ban cu bo qua (quyen da duoc cap khi cai).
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
        h2.setText("Ứng dụng dành cho phụ huynh");
        h2.setTextSize(13);
        h2.setTextColor(0xE6FFFFFF);
        header.addView(h1);
        header.addView(h2);
        LinearLayout.LayoutParams hp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        hp.setMargins(-dp(16), 0, -dp(16), dp(16));
        header.setLayoutParams(hp);
        root.addView(header);

        // The 1: ma go cai dat
        LinearLayout codeCard = card();
        codeCard.addView(title("Mã gỡ cài đặt máy con"));
        codeCard.addView(muted("Mã đổi mỗi 30 giây. Nhập mã này khi gỡ phần mềm trên máy con."));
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
        codeCard.addView(title("Khóa gỡ cài đặt"));
        codeCard.addView(muted("Khóa 8 ký tự do máy con tạo. Trẻ cần khóa này và mã 6 số ở trên để gỡ."));
        uninstallKeyView = new TextView(this);
        uninstallKeyView.setTextSize(22);
        uninstallKeyView.setTextColor(Theme.text(this));
        uninstallKeyView.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);
        uninstallKeyView.setGravity(Gravity.CENTER);
        uninstallKeyView.setPadding(0, dp(8), 0, dp(4));
        codeCard.addView(uninstallKeyView);
        root.addView(codeCard);

        // The 2: ket noi relay
        LinearLayout relayCard = card();
        relayCard.addView(title("Kết nối với máy con"));
        relayCard.addView(muted("Nhập khóa bí mật (lấy từ máy con), địa chỉ relay và token phụ huynh."));
        secretInput = addField(relayCard, "Khóa bí mật (mã TOTP)", "Dán khóa bí mật", prefs().getString(KEY_SECRET, ""), false);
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
                Toast.makeText(MainActivity.this, "Đã lưu", Toast.LENGTH_SHORT).show();
            }
        }));
        root.addView(relayCard);

        // The 3: thong bao
        LinearLayout watchCard = card();
        watchCard.addView(title("Thông báo khi con xin thêm giờ"));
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

        // The 4: thong tin may con
        LinearLayout infoCard = card();
        infoCard.addView(title("Thông tin máy con"));
        infoCard.addView(button("Làm mới", true, new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                loadDevices();
            }
        }));
        devicesView = muted("Bấm Làm mới để tải thông tin.");
        devicesView.setPadding(0, dp(12), 0, 0);
        infoCard.addView(devicesView);
        root.addView(infoCard);

        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(Theme.bg(this));
        scroll.addView(root);
        setContentView(scroll);
        updateWatchStatus(false);
    }

    private void updateWatchStatus(boolean on) {
        watchStatus.setText(on
                ? "Đang bật. Ứng dụng sẽ báo ngay khi con xin thêm giờ, kể cả khi đóng app."
                : "Đang tắt. Bật để nhận thông báo khi con xin thêm giờ.");
    }

    @Override
    protected void onResume() {
        super.onResume();
        handler.post(tick);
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
            countdownView.setText("Chưa có khóa. Dán khóa bí mật rồi bấm Lưu.");
            return;
        }
        long now = System.currentTimeMillis() / 1000L;
        try {
            codeView.setText(Totp.code(secret, now));
            countdownView.setText("Đổi sau " + Totp.secondsLeft(now) + " giây");
        } catch (Exception e) {
            codeView.setText("------");
            countdownView.setText("Khóa không hợp lệ");
        }
    }

    private void loadDevices() {
        final String relay = prefs().getString(KEY_RELAY, "");
        final String token = prefs().getString(KEY_TOKEN, "");
        if (relay.isEmpty() || token.isEmpty()) {
            devicesView.setText("Nhập địa chỉ relay và token, rồi bấm Lưu kết nối.");
            return;
        }
        devicesView.setText("Đang tải...");
        new Thread(new Runnable() {
            @Override
            public void run() {
                final String text;
                try {
                    String json = RelayClient.get(relay, token, "/api/parent/devices");
                    text = RelayClient.formatDevices(json);
                } catch (final Exception e) {
                    runOnUiThread(new Runnable() {
                        @Override
                        public void run() {
                            devicesView.setText("Lỗi: " + e.getMessage());
                        }
                    });
                    return;
                }
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        devicesView.setText(text);
                    }
                });
            }
        }).start();
    }
}
