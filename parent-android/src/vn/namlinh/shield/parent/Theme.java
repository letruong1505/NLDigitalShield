package vn.namlinh.shield.parent;

import android.content.Context;
import android.content.res.Configuration;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.util.TypedValue;

/** Mau va hinh dang theo he thong sang/toi. Cung bang mau voi giao dien moi cua app phu huynh. */
public final class Theme {
    public static final int PRIMARY = 0xFF2563EB;
    public static final int PRIMARY_SOFT = 0xFFEFF6FF;
    /** Giu ten cu de cac lop khac van dung duoc. */
    public static final int PURPLE = PRIMARY;
    public static final int PURPLE_DARK = 0xFF1D4ED8;
    public static final int DANGER = 0xFFE11D48;
    public static final int DANGER_DARK = 0xFFBE123C;
    public static final int DANGER_SOFT = 0xFFFFF1F2;
    public static final int OK = 0xFF059669;
    public static final int OK_SOFT = 0xFFECFDF5;
    public static final int AMBER = 0xFFD97706;
    public static final int AMBER_SOFT = 0xFFFFFBEB;

    private Theme() {}

    public static boolean isNight(Context ctx) {
        int mode = ctx.getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK;
        return mode == Configuration.UI_MODE_NIGHT_YES;
    }

    public static int bg(Context c) { return isNight(c) ? 0xFF0B1220 : 0xFFEEF2F7; }
    public static int card(Context c) { return isNight(c) ? 0xFF111A2E : 0xFFFFFFFF; }
    public static int surface(Context c) { return isNight(c) ? 0xFF18243D : 0xFFF8FAFC; }
    public static int line(Context c) { return isNight(c) ? 0xFF1E2B45 : 0xFFE2E8F0; }
    public static int text(Context c) { return isNight(c) ? 0xFFF1F5F9 : 0xFF0F172A; }
    public static int muted(Context c) { return isNight(c) ? 0xFF94A3B8 : 0xFF64748B; }

    public static int dp(Context c, int v) {
        return (int) TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, c.getResources().getDisplayMetrics());
    }

    public static GradientDrawable rounded(int color, int radiusDp, Context c) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(color);
        g.setCornerRadius(dp(c, radiusDp));
        return g;
    }

    public static GradientDrawable outlined(int stroke, int radiusDp, Context c) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(Color.TRANSPARENT);
        g.setStroke(dp(c, 1), stroke);
        g.setCornerRadius(dp(c, radiusDp));
        return g;
    }
}
