package vn.namlinh.shield.parent;

import android.content.Context;
import android.content.res.Configuration;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.util.TypedValue;

/** Mau va hinh dang theo he thong sang/toi. Cung bang mau voi ban Windows (tim Nam Linh). */
public final class Theme {
    public static final int PURPLE = 0xFF7C3AED;
    public static final int PURPLE_DARK = 0xFF6D28D9;
    public static final int DANGER = 0xFFDC2626;
    public static final int OK = 0xFF059669;

    private Theme() {}

    public static boolean isNight(Context ctx) {
        int mode = ctx.getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK;
        return mode == Configuration.UI_MODE_NIGHT_YES;
    }

    public static int bg(Context c) { return isNight(c) ? 0xFF111827 : 0xFFF5F3FF; }
    public static int card(Context c) { return isNight(c) ? 0xFF1F2937 : 0xFFFFFFFF; }
    public static int text(Context c) { return isNight(c) ? 0xFFF9FAFB : 0xFF111827; }
    public static int muted(Context c) { return isNight(c) ? 0xFF9CA3AF : 0xFF6B7280; }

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
