package vn.namlinh.shield.child;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.admin.DevicePolicyManager;
import android.content.ComponentName;
import android.content.DialogInterface;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.Color;
import android.graphics.Typeface;
import android.net.Uri;
import android.net.VpnService;
import android.os.Bundle;
import android.os.Handler;
import android.os.PowerManager;
import android.provider.Settings;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;
import java.util.Set;
import org.json.JSONObject;

/** Man hinh chinh: lan dau phu huynh dat PIN, sau do con xem thoi gian, phu huynh vao cai dat bang PIN. */
public class MainActivity extends Activity {
    static final int REQ_VPN = 11;
    static final int REQ_LOCATION = 12;
    static final int BLUE = Color.parseColor("#2563EB");
    static final int MUTED = Color.parseColor("#64748B");
    static final int RED = Color.parseColor("#DC2626");
    static final int GREEN = Color.parseColor("#059669");
    private Store st;
    private LinearLayout root;
    private boolean parentMode = false;
    private final Handler handler = new Handler();

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        st = new Store(this);
        GuardService.start(this);
    }

    @Override
    protected void onResume() {
        super.onResume();
        render();
    }

    private void render() {
        ScrollView sv = new ScrollView(this);
        sv.setBackgroundColor(Color.parseColor("#EFF6FF"));
        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        int pad = dp(20);
        root.setPadding(pad, pad, pad, pad);
        sv.addView(root);
        setContentView(sv);
        if (!st.hasPin()) setupScreen();
        else if (parentMode) parentScreen();
        else childScreen();
    }

    // ---- Lan dau ----
    private void setupScreen() {
        title("Nam Linh Shield cho điện thoại của con");
        text("Ứng dụng giúp phụ huynh đặt giờ dùng máy, chặn ứng dụng và trang web không phù hợp, "
                + "và xem con dùng máy bao lâu. Con luôn thấy thông báo \"Nam Linh Shield đang bảo vệ máy này\".", MUTED);
        text("Ứng dụng không đọc tin nhắn, không chụp màn hình điện thoại, không ghi âm. "
                + "Dữ liệu gửi cho phụ huynh gồm: thời gian dùng từng ứng dụng, các trang bị chặn và vị trí (nếu bật).", MUTED);
        text("Phụ huynh hãy giải thích cho con biết trước khi cài.", MUTED);
        final EditText p1 = pinInput("Mã PIN phụ huynh (4–8 số)");
        final EditText p2 = pinInput("Nhập lại mã PIN");
        final CheckBox agree = new CheckBox(this);
        agree.setText("Tôi là cha mẹ hoặc người giám hộ của con và đồng ý dùng ứng dụng này cho con");
        root.addView(agree);
        button("Bắt đầu", new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                String a = p1.getText().toString().trim();
                if (a.length() < 4 || a.length() > 8 || !a.equals(p2.getText().toString().trim())) {
                    toast("Mã PIN chưa khớp hoặc chưa đủ 4 số");
                    return;
                }
                if (!agree.isChecked()) { toast("Cần xác nhận là phụ huynh của con"); return; }
                st.setPin(a);
                st.deviceId();
                parentMode = true;
                render();
            }
        });
    }

    // ---- Man hinh cua con ----
    private void childScreen() {
        String state = st.state();
        title("Nam Linh Shield");
        long left = st.remainingSeconds() / 60;
        if (Rules.OK.equals(state)) big("Còn " + left + " phút hôm nay", BLUE);
        else if (Rules.OUTSIDE.equals(state)) big("Ngoài giờ được dùng máy", RED);
        else big("Đã hết giờ hôm nay", RED);
        text("Đã dùng " + (st.usedSeconds() / 60) + " / " + (st.limitMinutes() + st.bonusMinutes())
                + " phút · Giờ được dùng: " + st.start() + " – " + st.end(), MUTED);
        if (!GuardAccessibility.enabled) text("Bảo vệ chưa bật đủ. Nhờ phụ huynh mở Cài đặt phụ huynh.", RED);
        button("Xin thêm 15 phút", new View.OnClickListener() {
            @Override public void onClick(View v) { ask(15); }
        });
        button("Xin thêm 30 phút", new View.OnClickListener() {
            @Override public void onClick(View v) { ask(30); }
        });
        spacer();
        button("Cài đặt phụ huynh", new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                askPin(new Runnable() {
                    @Override public void run() { parentMode = true; render(); }
                });
            }
        });
    }

    private void ask(final int minutes) {
        new Thread(new Runnable() {
            @Override
            public void run() {
                String t;
                try {
                    Relay.post(st, "/api/device/request", new JSONObject().put("minutes", minutes));
                    t = "Đã gửi yêu cầu xin " + minutes + " phút. Chờ phụ huynh duyệt.";
                } catch (Exception e) {
                    t = st.linked() ? "Chưa gửi được, kiểm tra mạng." : "Máy chưa liên kết với điện thoại phụ huynh.";
                }
                final String m = t;
                handler.post(new Runnable() { @Override public void run() { toast(m); } });
            }
        }).start();
    }

    // ---- Man hinh phu huynh ----
    private void parentScreen() {
        title("Cài đặt phụ huynh");
        button("Về màn hình của con", new View.OnClickListener() {
            @Override public void onClick(View v) { parentMode = false; render(); }
        });

        section("1. Bật bảo vệ");
        boolean acc = GuardAccessibility.enabled;
        status(acc, "Trợ năng (bắt buộc: khóa khi hết giờ, chặn ứng dụng)");
        if (!acc) button("Mở cài đặt Trợ năng", new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                st.pauseFor(10 * 60 * 1000L);
                toast("Chọn Nam Linh Shield > Bật. Bảo vệ tạm dừng 10 phút để anh/chị cài đặt.");
                startActivity(new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS));
            }
        });
        boolean vpn = DnsVpn.running;
        status(vpn, "Lọc web trên mọi trình duyệt và ứng dụng");
        if (!vpn) button("Bật lọc web", new View.OnClickListener() {
            @Override public void onClick(View v) { startVpn(); }
        });
        final DevicePolicyManager dpm = (DevicePolicyManager) getSystemService(DEVICE_POLICY_SERVICE);
        final ComponentName admin = new ComponentName(this, AdminReceiver.class);
        boolean adm = dpm.isAdminActive(admin);
        status(adm, "Chống gỡ cài đặt (quản trị thiết bị)");
        if (!adm) button("Bật chống gỡ cài đặt", new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                st.pauseFor(5 * 60 * 1000L); // man hinh cai dat co ten app, khong de Tro nang chan
                Intent i = new Intent(DevicePolicyManager.ACTION_ADD_DEVICE_ADMIN);
                i.putExtra(DevicePolicyManager.EXTRA_DEVICE_ADMIN, admin);
                i.putExtra(DevicePolicyManager.EXTRA_ADD_EXPLANATION,
                        "Giúp con không tự gỡ Nam Linh Shield. Phụ huynh tắt được bằng mã PIN.");
                startActivity(i);
            }
        });
        PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
        boolean bat = pm.isIgnoringBatteryOptimizations(getPackageName());
        status(bat, "Không bị tắt khi tiết kiệm pin");
        if (!bat) button("Cho phép chạy nền", new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                st.pauseFor(5 * 60 * 1000L);
                Intent i = new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS);
                i.setData(Uri.parse("package:" + getPackageName()));
                try { startActivity(i); } catch (Exception e) { toast("Máy này không có mục này"); }
            }
        });
        final boolean locOn = st.flag("share_location", true);
        boolean locPerm = checkSelfPermission(android.Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED;
        status(locOn && locPerm, "Gửi vị trí cho phụ huynh (10 phút một lần)");
        if (!locPerm) button("Cho phép vị trí", new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                requestPermissions(new String[]{android.Manifest.permission.ACCESS_FINE_LOCATION,
                        android.Manifest.permission.ACCESS_COARSE_LOCATION}, REQ_LOCATION);
            }
        });
        checkbox("Bật gửi vị trí", "share_location", true);

        section("2. Liên kết với điện thoại phụ huynh");
        status(st.linked(), st.linked() ? "Đã liên kết" : "Chưa liên kết");
        text("Không cần máy tính. Bấm Tạo mã QR, rồi trên app Nam Linh Shield - Phụ huynh bấm Quét QR để ghép máy "
                + "và quét mã này. Mã dùng một lần, hết hạn sau 10 phút.", MUTED);
        final ImageView qrView = new ImageView(this);
        qrView.setPadding(0, dp(8), 0, dp(8));
        final TextView qrMsg = new TextView(this);
        qrMsg.setTextColor(MUTED);
        button(st.linked() ? "Tạo mã QR để ghép thêm điện thoại phụ huynh" : "Tạo mã QR liên kết", new View.OnClickListener() {
            @Override public void onClick(View v) { makeLinkQr(qrView, qrMsg); }
        });
        root.addView(qrMsg);
        root.addView(qrView);
        if (!st.linked()) pollLink();

        section("3. Giờ dùng máy");
        text("Nếu phụ huynh đặt giờ trên điện thoại phụ huynh, cài đặt đó sẽ thay thế mục này.", MUTED);
        final EditText lim = input("Giới hạn mỗi ngày (phút)", String.valueOf(st.limitMinutes()), true);
        final EditText s = input("Được dùng từ (HH:MM)", st.start(), false);
        final EditText e = input("Đến (HH:MM)", st.end(), false);
        button("Lưu giờ dùng máy", new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                try {
                    int l = Integer.parseInt(lim.getText().toString().trim());
                    String a = s.getText().toString().trim();
                    String z = e.getText().toString().trim();
                    if (l < 0 || l > 1440 || Rules.parseHm(a) < 0 || Rules.parseHm(z) < 0) throw new Exception();
                    st.saveSettings(l, a, z);
                    toast("Đã lưu");
                } catch (Exception ex) {
                    toast("Giờ phải có dạng 07:30 và giới hạn từ 0 đến 1440 phút");
                }
            }
        });
        button("Cộng thêm 30 phút hôm nay", new View.OnClickListener() {
            @Override public void onClick(View v) { st.addBonus(30); st.clearParentLock(); toast("Đã cộng 30 phút"); }
        });

        section("4. Chặn nội dung");
        checkbox("Trang người lớn (và lọc thêm bằng máy chủ DNS gia đình)", "block_adult", true);
        checkbox("Trang cá độ, cờ bạc", "block_gambling", true);
        checkbox("Bắt buộc tìm kiếm an toàn (Google, Bing, YouTube)", "safe_search", true);
        checkbox("Chặn YouTube", "block_youtube", false);
        checkbox("Mạng xã hội (Facebook, TikTok, Instagram...)", "block_social", false);
        checkbox("Trang video và phim", "block_video", false);
        checkbox("Game trên web", "block_game_web", false);
        button("Chọn ứng dụng bị chặn (" + st.blockedApps().size() + ")", new View.OnClickListener() {
            @Override public void onClick(View v) { chooseApps(); }
        });
        checkbox("Ứng dụng mới cài (từ CH Play) phải chờ phụ huynh duyệt", "approve_new_apps", true);
        checkbox("Chặn cửa hàng CH Play", "block_play_store", false);
        for (final String pkg : st.pendingApps()) {
            text("Chờ duyệt: " + NewApps.label(this, pkg), MUTED);
            button("Cho phép " + NewApps.label(this, pkg), new View.OnClickListener() {
                @Override public void onClick(View v) { st.decideApp(pkg, true); render(); }
            });
        }

        section("5. Khác");
        button("Tạm tắt bảo vệ 15 phút", new View.OnClickListener() {
            @Override
            public void onClick(View v) { st.pauseFor(15 * 60 * 1000L); toast("Đã tạm tắt 15 phút"); render(); }
        });
        button("Đổi mã PIN", new View.OnClickListener() {
            @Override public void onClick(View v) { changePin(); }
        });
        text("Muốn gỡ ứng dụng: bấm Tạm tắt bảo vệ, tắt Quản trị thiết bị của Nam Linh Shield trong Cài đặt, "
                + "rồi gỡ như ứng dụng thường.", MUTED);
        text("Mã máy: " + st.deviceId(), MUTED);
    }

    /**
     * Tao ma QR lien ket. Cach moi (relay 1.5): dien thoai tu dang ky roi xin ma ghep 8 so, app phu huynh
     * quet nhu quet may tinh. Relay cu chua co /api/device/enroll: hien ma de app phu huynh (da ghep may tinh)
     * dang ky dien thoai nay.
     */
    private void makeLinkQr(final ImageView view, final TextView msg) {
        msg.setText("Đang tạo mã...");
        new Thread(new Runnable() {
            @Override
            public void run() {
                String payload = null;
                String note;
                try {
                    try {
                        Relay.post(st, "/api/device/enroll", new JSONObject()
                                .put("device_id", st.deviceId()).put("secret", st.secret()).put("name", st.childName()));
                    } catch (Relay.HttpError e) {
                        if (e.code != 409) throw e; // 409: may da dang ky truoc do, xin ma ghep tiep
                    }
                    JSONObject pc = Relay.post(st, "/api/device/pair-code", new JSONObject());
                    payload = new JSONObject().put("v", 1).put("relay", st.relay())
                            .put("code", pc.getString("code")).put("uk", st.uninstallKey()).toString();
                    note = "Quét mã này bằng app phụ huynh. Mã hết hạn sau 10 phút.";
                } catch (Relay.HttpError e) {
                    if (e.code == 404) {
                        try {
                            payload = new JSONObject().put("v", 2).put("t", "nls-child").put("relay", st.relay())
                                    .put("device_id", st.deviceId()).put("secret", st.secret())
                                    .put("platform", "android").toString();
                        } catch (Exception ignored) { }
                        note = "Máy chủ chưa cập nhật: app phụ huynh cần ghép một máy tính trước rồi mới quét được mã này.";
                    } else if (e.code == 429) {
                        note = "Tạo mã quá nhiều lần. Thử lại sau ít phút.";
                    } else {
                        note = "Chưa tạo được mã (lỗi " + e.code + ").";
                    }
                } catch (Exception e) {
                    note = "Chưa tạo được mã. Kiểm tra mạng rồi thử lại.";
                }
                final String p = payload;
                final String n = note;
                handler.post(new Runnable() {
                    @Override
                    public void run() {
                        msg.setText(n);
                        if (p == null) return;
                        try { view.setImageBitmap(Qr.make(p, dp(240))); } catch (Exception e) { msg.setText("Không vẽ được mã QR"); }
                    }
                });
            }
        }).start();
    }

    private void pollLink() {
        handler.postDelayed(new Runnable() {
            @Override
            public void run() {
                if (!parentMode || st.linked()) return;
                new Thread(new Runnable() {
                    @Override
                    public void run() {
                        try {
                            JSONObject r = Relay.post(st, "/api/device/sync", new JSONObject().put("acks", new org.json.JSONArray()));
                            if (!r.optBoolean("linked", true)) throw new Exception("chua lien ket");
                            st.setLinked(true);
                            handler.post(new Runnable() { @Override public void run() { toast("Đã liên kết với điện thoại phụ huynh"); render(); } });
                        } catch (Exception ignored) {
                            handler.post(new Runnable() { @Override public void run() { pollLink(); } });
                        }
                    }
                }).start();
            }
        }, 8000);
    }

    private void startVpn() {
        Intent i = VpnService.prepare(this);
        if (i != null) startActivityForResult(i, REQ_VPN);
        else onActivityResult(REQ_VPN, RESULT_OK, null);
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        if (req == REQ_VPN && res == RESULT_OK) {
            st.setFlag("web_filter", true);
            startService(new Intent(this, DnsVpn.class));
            handler.postDelayed(new Runnable() { @Override public void run() { render(); } }, 800);
        }
    }

    private void chooseApps() {
        PackageManager pm = getPackageManager();
        Intent main = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
        List<ResolveInfo> ris = pm.queryIntentActivities(main, 0);
        final List<String> pkgs = new ArrayList<String>();
        final List<String> labels = new ArrayList<String>();
        List<ResolveInfo> sorted = new ArrayList<ResolveInfo>(ris);
        final PackageManager fpm = pm;
        Collections.sort(sorted, new Comparator<ResolveInfo>() {
            @Override
            public int compare(ResolveInfo a, ResolveInfo b) {
                return a.loadLabel(fpm).toString().compareToIgnoreCase(b.loadLabel(fpm).toString());
            }
        });
        for (ResolveInfo r : sorted) {
            String p = r.activityInfo.packageName;
            if (p.equals(getPackageName()) || pkgs.contains(p) || GuardAccessibility.ALWAYS_ALLOWED.contains(p)) continue;
            pkgs.add(p);
            labels.add(r.loadLabel(pm).toString());
        }
        final Set<String> chosen = st.blockedApps();
        boolean[] checked = new boolean[pkgs.size()];
        for (int i = 0; i < pkgs.size(); i++) checked[i] = chosen.contains(pkgs.get(i));
        new AlertDialog.Builder(this)
                .setTitle("Ứng dụng bị chặn")
                .setMultiChoiceItems(labels.toArray(new String[0]), checked, new DialogInterface.OnMultiChoiceClickListener() {
                    @Override
                    public void onClick(DialogInterface d, int which, boolean on) {
                        if (on) chosen.add(pkgs.get(which)); else chosen.remove(pkgs.get(which));
                    }
                })
                .setPositiveButton("Lưu", new DialogInterface.OnClickListener() {
                    @Override public void onClick(DialogInterface d, int w) { st.setBlockedApps(chosen); render(); }
                })
                .setNegativeButton("Hủy", null)
                .show();
    }

    private void askPin(final Runnable ok) {
        final EditText in = new EditText(this);
        in.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_VARIATION_PASSWORD);
        new AlertDialog.Builder(this)
                .setTitle("Mã PIN phụ huynh")
                .setView(in)
                .setPositiveButton("Mở", new DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(DialogInterface d, int w) {
                        if (pinAttemptsBlocked()) { toast("Nhập sai nhiều lần. Thử lại sau 5 phút."); return; }
                        if (st.checkPin(in.getText().toString().trim())) {
                            st.prefs().edit().putInt("pin_fails", 0).apply();
                            ok.run();
                        } else {
                            int f = st.prefs().getInt("pin_fails", 0) + 1;
                            st.prefs().edit().putInt("pin_fails", f).putLong("pin_fail_at", System.currentTimeMillis()).apply();
                            toast("Sai mã PIN");
                        }
                    }
                })
                .setNegativeButton("Hủy", null)
                .show();
    }

    private boolean pinAttemptsBlocked() {
        int f = st.prefs().getInt("pin_fails", 0);
        long at = st.prefs().getLong("pin_fail_at", 0L);
        if (f >= 5 && System.currentTimeMillis() - at < 5 * 60 * 1000L) return true;
        if (f >= 5) st.prefs().edit().putInt("pin_fails", 0).apply();
        return false;
    }

    private void changePin() {
        final LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        final EditText a = new EditText(this);
        a.setHint("Mã PIN mới");
        a.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_VARIATION_PASSWORD);
        final EditText b = new EditText(this);
        b.setHint("Nhập lại");
        b.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_VARIATION_PASSWORD);
        box.addView(a);
        box.addView(b);
        new AlertDialog.Builder(this).setTitle("Đổi mã PIN").setView(box)
                .setPositiveButton("Lưu", new DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(DialogInterface d, int w) {
                        String x = a.getText().toString().trim();
                        if (x.length() >= 4 && x.length() <= 8 && x.equals(b.getText().toString().trim())) {
                            st.setPin(x);
                            toast("Đã đổi mã PIN");
                        } else toast("Mã PIN chưa khớp hoặc chưa đủ 4 số");
                    }
                }).setNegativeButton("Hủy", null).show();
    }

    // ---- Tien ich giao dien ----
    private int dp(int v) { return (int) (v * getResources().getDisplayMetrics().density + 0.5f); }

    private void toast(String s) { Toast.makeText(this, s, Toast.LENGTH_LONG).show(); }

    private void title(String s) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextSize(22);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setTextColor(BLUE);
        t.setPadding(0, 0, 0, dp(8));
        root.addView(t);
    }

    private void section(String s) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextSize(17);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setTextColor(Color.parseColor("#1E293B"));
        t.setPadding(0, dp(18), 0, dp(4));
        root.addView(t);
    }

    private void big(String s, int color) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextSize(28);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setTextColor(color);
        root.addView(t);
    }

    private void text(String s, int color) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextSize(14);
        t.setTextColor(color);
        t.setPadding(0, dp(4), 0, dp(4));
        root.addView(t);
    }

    private void status(boolean ok, String s) {
        text((ok ? "✓ " : "✗ ") + s, ok ? GREEN : RED);
    }

    private void spacer() {
        View v = new View(this);
        root.addView(v, new LinearLayout.LayoutParams(1, dp(24)));
    }

    private void button(String s, View.OnClickListener l) {
        Button b = new Button(this);
        b.setText(s);
        b.setAllCaps(false);
        b.setOnClickListener(l);
        root.addView(b);
    }

    private void checkbox(String s, final String key, boolean def) {
        CheckBox c = new CheckBox(this);
        c.setText(s);
        c.setChecked(st.flag(key, def));
        c.setOnCheckedChangeListener(new android.widget.CompoundButton.OnCheckedChangeListener() {
            @Override
            public void onCheckedChanged(android.widget.CompoundButton b, boolean on) { st.setFlag(key, on); }
        });
        root.addView(c);
    }

    private EditText pinInput(String hint) {
        EditText e = new EditText(this);
        e.setHint(hint);
        e.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_VARIATION_PASSWORD);
        root.addView(e);
        return e;
    }

    private EditText input(String label, String value, boolean number) {
        text(label, MUTED);
        EditText e = new EditText(this);
        e.setText(value);
        e.setSingleLine(true);
        if (number) e.setInputType(InputType.TYPE_CLASS_NUMBER);
        root.addView(e);
        return e;
    }
}
