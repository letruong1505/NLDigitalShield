package vn.namlinh.shield.parent;

import android.app.Notification;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import java.lang.reflect.Method;

/**
 * Thong bao. Minimum SDK 23 nen cac lop cua API 26 (kenh thong bao) goi qua reflection:
 * tren Android 8 tro len se tao kenh, tren ban cu thi bo qua.
 */
public final class Notifier {
    public static final String CH_WATCH = "watch";
    public static final String CH_REQUEST = "requests";
    public static final String CH_GAME = "games";
    public static final int ID_WATCH = 1;

    private Notifier() {}

    public static void ensureChannels(Context ctx) {
        if (android.os.Build.VERSION.SDK_INT < 26) return;
        try {
            NotificationManager nm = (NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE);
            Class<?> chClass = Class.forName("android.app.NotificationChannel");
            Method create = NotificationManager.class.getMethod("createNotificationChannel", chClass);
            Object watch = chClass.getConstructor(String.class, CharSequence.class, int.class)
                    .newInstance(CH_WATCH, "Dang theo doi", 2 /* IMPORTANCE_LOW */);
            Object req = chClass.getConstructor(String.class, CharSequence.class, int.class)
                    .newInstance(CH_REQUEST, "Yeu cau xin them gio", 4 /* IMPORTANCE_HIGH */);
            Object game = chClass.getConstructor(String.class, CharSequence.class, int.class)
                    .newInstance(CH_GAME, "Game mới trên máy con", 3 /* IMPORTANCE_DEFAULT */);
            create.invoke(nm, watch);
            create.invoke(nm, req);
            create.invoke(nm, game);
        } catch (Exception e) {
            // Khong tao duoc kenh thi thong bao van hien o cac ban cu.
        }
    }

    private static Notification.Builder builder(Context ctx, String channel) throws Exception {
        if (android.os.Build.VERSION.SDK_INT >= 26) {
            return Notification.Builder.class.getConstructor(Context.class, String.class).newInstance(ctx, channel);
        }
        return new Notification.Builder(ctx);
    }

    private static PendingIntent openApp(Context ctx) {
        Intent i = new Intent(ctx, MainActivity.class);
        i.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        return PendingIntent.getActivity(ctx, 0, i, 0);
    }

    /** Thong bao co dinh khi dich vu dang chay (bat buoc voi dich vu nen). */
    public static Notification watching(Context ctx) throws Exception {
        return builder(ctx, CH_WATCH)
                .setSmallIcon(android.R.drawable.ic_dialog_info)
                .setContentTitle("Nam Linh Shield dang theo doi")
                .setContentText("Se bao khi con xin them gio")
                .setContentIntent(openApp(ctx))
                .setOngoing(true)
                .build();
    }

    /** Thong bao chung (may bat/tat, ...). */
    public static void info(Context ctx, int id, String title, String text) {
        try {
            Notification n = builder(ctx, CH_GAME)
                    .setSmallIcon(android.R.drawable.ic_dialog_info)
                    .setContentTitle(title)
                    .setContentText(text)
                    .setContentIntent(openApp(ctx))
                    .setAutoCancel(true)
                    .build();
            ((NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE)).notify(id, n);
        } catch (Exception e) {
            // Bo qua loi thong bao.
        }
    }

    /** Bao co game moi duoc cai tren may con. */
    public static void gameFound(Context ctx, int id, String device, String game) {
        try {
            Notification n = builder(ctx, CH_GAME)
                    .setSmallIcon(android.R.drawable.ic_dialog_info)
                    .setContentTitle("Máy con vừa cài game mới")
                    .setContentText(device + ": " + game)
                    .setContentIntent(openApp(ctx))
                    .setAutoCancel(true)
                    .build();
            ((NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE)).notify(id, n);
        } catch (Exception e) {
            // Bo qua loi thong bao.
        }
    }

    /** Dien thoai cua con vua cai ung dung moi: dang khoa, cho phu huynh duyet. */
    public static void newApp(Context ctx, int id, String device, String app) {
        try {
            Notification n = builder(ctx, CH_REQUEST)
                    .setSmallIcon(android.R.drawable.ic_dialog_alert)
                    .setContentTitle(device + " vừa cài " + app)
                    .setContentText("Ứng dụng đang bị khóa. Mở app để cho phép hoặc chặn.")
                    .setContentIntent(openApp(ctx))
                    .setPriority(Notification.PRIORITY_HIGH)
                    .setAutoCancel(true)
                    .build();
            ((NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE)).notify(id, n);
        } catch (Exception e) {
            // Bo qua loi thong bao, khong lam dung dich vu.
        }
    }

    /** Thong bao yeu cau xin them gio (uu tien cao, hien ngay). */
    public static void request(Context ctx, int id, String device, int minutes) {
        try {
            Notification n = builder(ctx, CH_REQUEST)
                    .setSmallIcon(android.R.drawable.ic_dialog_info)
                    .setContentTitle(device + " xin them " + minutes + " phut")
                    .setContentText("Mo app de duyet hoac tu choi")
                    .setContentIntent(openApp(ctx))
                    .setPriority(Notification.PRIORITY_HIGH)
                    .setAutoCancel(true)
                    .build();
            ((NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE)).notify(id, n);
        } catch (Exception e) {
            // Bo qua loi thong bao, khong lam dung dich vu.
        }
    }
}
