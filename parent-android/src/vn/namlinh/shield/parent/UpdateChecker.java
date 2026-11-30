package vn.namlinh.shield.parent;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.pm.PackageInfo;
import android.widget.Toast;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.security.DigestInputStream;
import java.security.MessageDigest;
import org.json.JSONObject;

/** Kiem tra ban moi tren R2 (latest.json), tai APK, kiem tra SHA-256 roi mo trinh cai dat. */
public final class UpdateChecker {
    public static final String MANIFEST_URL =
            "https://pub-ccfe83f2b7834443814836e1985185b3.r2.dev/digitalshield-android/latest.json";
    static final String FILE_NAME = "update.apk";

    private UpdateChecker() {}

    public static void check(final Activity act, final boolean manual) {
        new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    JSONObject m = new JSONObject(fetch(MANIFEST_URL));
                    final int remote = m.getInt("versionCode");
                    final String name = m.optString("versionName", "");
                    final String apk = m.getString("apk");
                    final String sha = m.getString("sha256").toLowerCase();
                    int local = currentVersionCode(act);
                    if (remote > local) {
                        act.runOnUiThread(new Runnable() {
                            @Override
                            public void run() {
                                ask(act, name, apk, sha);
                            }
                        });
                    } else if (manual) {
                        toast(act, "Đang dùng bản mới nhất");
                    }
                } catch (Exception e) {
                    if (manual) toast(act, "Không kiểm tra được cập nhật: " + e.getMessage());
                }
            }
        }).start();
    }

    private static void ask(final Activity act, String name, final String apk, final String sha) {
        new AlertDialog.Builder(act)
                .setTitle("Có bản cập nhật")
                .setMessage("Phiên bản " + name + " đã có. Tải và cài đặt bây giờ?")
                .setPositiveButton("Cập nhật", new android.content.DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(android.content.DialogInterface d, int w) {
                        download(act, apk, sha);
                    }
                })
                .setNegativeButton("Để sau", null)
                .show();
    }

    private static void download(final Activity act, final String apk, final String sha) {
        toast(act, "Đang tải bản cập nhật...");
        new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    File out = new File(act.getExternalFilesDir(null), FILE_NAME);
                    String got = saveAndHash(apk, out);
                    if (!got.equals(sha)) {
                        out.delete();
                        toast(act, "File tải về không khớp chữ ký, đã hủy");
                        return;
                    }
                    act.runOnUiThread(new Runnable() {
                        @Override
                        public void run() {
                            install(act);
                        }
                    });
                } catch (Exception e) {
                    toast(act, "Tải cập nhật thất bại: " + e.getMessage());
                }
            }
        }).start();
    }

    private static void install(Activity act) {
        Intent i = new Intent(Intent.ACTION_VIEW);
        i.setDataAndType(android.net.Uri.parse("content://" + UpdateProvider.AUTHORITY + "/" + FILE_NAME),
                "application/vnd.android.package-archive");
        i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
        act.startActivity(i);
    }

    private static String fetch(String url) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setConnectTimeout(15000);
        c.setReadTimeout(15000);
        c.setUseCaches(false);
        try {
            if (c.getResponseCode() != 200) throw new IllegalStateException("HTTP " + c.getResponseCode());
            InputStream in = c.getInputStream();
            StringBuilder sb = new StringBuilder();
            byte[] buf = new byte[4096];
            int n;
            while ((n = in.read(buf)) > 0) sb.append(new String(buf, 0, n, "UTF-8"));
            in.close();
            return sb.toString();
        } finally {
            c.disconnect();
        }
    }

    private static String saveAndHash(String url, File out) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setConnectTimeout(15000);
        c.setReadTimeout(60000);
        c.setUseCaches(false);
        try {
            if (c.getResponseCode() != 200) throw new IllegalStateException("HTTP " + c.getResponseCode());
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            InputStream in = new DigestInputStream(c.getInputStream(), md);
            OutputStream os = new FileOutputStream(out);
            byte[] buf = new byte[8192];
            int n;
            while ((n = in.read(buf)) > 0) os.write(buf, 0, n);
            os.close();
            in.close();
            StringBuilder hex = new StringBuilder();
            for (byte b : md.digest()) hex.append(String.format("%02x", b & 0xFF));
            return hex.toString();
        } finally {
            c.disconnect();
        }
    }

    private static int currentVersionCode(Activity act) throws Exception {
        PackageInfo pi = act.getPackageManager().getPackageInfo(act.getPackageName(), 0);
        return pi.versionCode;
    }

    private static void toast(final Activity act, final String text) {
        act.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                Toast.makeText(act, text, Toast.LENGTH_LONG).show();
            }
        });
    }
}
