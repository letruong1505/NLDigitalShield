package vn.namlinh.shield.child;

/** Logic thuan (khong dung Android) cho khung gio va gioi han thoi gian. Giong shield/rules.py. */
public final class Rules {
    private Rules() {}

    public static final String OK = "ok";
    public static final String OUTSIDE = "outside_hours";
    public static final String LIMIT = "limit_reached";

    /** "07:30" -> 450. Sai dinh dang thi -1. */
    public static int parseHm(String text) {
        if (text == null) return -1;
        String[] p = text.trim().split(":");
        if (p.length != 2) return -1;
        try {
            int h = Integer.parseInt(p[0]);
            int m = Integer.parseInt(p[1]);
            if (h < 0 || h > 23 || m < 0 || m > 59) return -1;
            return h * 60 + m;
        } catch (NumberFormatException e) {
            return -1;
        }
    }

    /** Phut hien tai co nam trong khung [start, end) khong; ho tro khung qua dem (22:00 -> 06:00). */
    public static boolean inside(int minuteOfDay, String start, String end) {
        int s = parseHm(start);
        int e = parseHm(end);
        if (s < 0 || e < 0) return true; // cau hinh hong: khong khoa nham
        if (s == e) return true;
        if (s < e) return minuteOfDay >= s && minuteOfDay < e;
        return minuteOfDay >= s || minuteOfDay < e;
    }

    /** Tra ve OK, OUTSIDE hoac LIMIT. */
    public static String decide(int minuteOfDay, String start, String end, int limitMinutes,
                                int bonusMinutes, long usedSeconds) {
        if (!inside(minuteOfDay, start, end)) return OUTSIDE;
        long limit = (long) (limitMinutes + bonusMinutes) * 60L;
        if (usedSeconds >= limit) return LIMIT;
        return OK;
    }

    public static long remainingSeconds(int limitMinutes, int bonusMinutes, long usedSeconds) {
        return Math.max(0L, (long) (limitMinutes + bonusMinutes) * 60L - usedSeconds);
    }

    /** Ten mien (hoac ten mien cha) co trong tap chan khong. "m.facebook.com" khop "facebook.com". */
    public static boolean domainBlocked(String host, java.util.Set<String> blocked) {
        if (host == null) return false;
        String h = host.toLowerCase(java.util.Locale.ROOT);
        while (h.endsWith(".")) h = h.substring(0, h.length() - 1);
        while (!h.isEmpty()) {
            if (blocked.contains(h)) return true;
            int dot = h.indexOf('.');
            if (dot < 0) break;
            h = h.substring(dot + 1);
        }
        return false;
    }
}
