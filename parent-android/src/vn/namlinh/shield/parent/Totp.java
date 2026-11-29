package vn.namlinh.shield.parent;

import java.nio.ByteBuffer;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/** Ma 6 so theo RFC 6238 (HMAC-SHA1, buoc 30 giay). Khop voi shield/totp.py tren may con. */
public final class Totp {
    private static final int STEP_SECONDS = 30;
    private static final int DIGITS = 6;
    private static final int EMERGENCY_WINDOW_SECONDS = 300;
    private static final int EMERGENCY_DIGITS = 8;

    private Totp() {}

    static byte[] base32Decode(String input) {
        String s = input.toUpperCase().replace(" ", "").replace("=", "");
        int buffer = 0, bits = 0;
        byte[] out = new byte[s.length() * 5 / 8];
        int n = 0;
        for (int i = 0; i < s.length(); i++) {
            int v = s.charAt(i) - 'A';
            if (v < 0 || v > 25) {
                v = s.charAt(i) - '2' + 26;
                if (v < 26 || v > 31) throw new IllegalArgumentException("Ky tu khong hop le trong khoa");
            }
            buffer = (buffer << 5) | v;
            bits += 5;
            if (bits >= 8) {
                out[n++] = (byte) ((buffer >> (bits - 8)) & 0xFF);
                bits -= 8;
            }
        }
        byte[] trimmed = new byte[n];
        System.arraycopy(out, 0, trimmed, 0, n);
        return trimmed;
    }

    /** Ma tai thoi diem epochSeconds (giay). */
    public static String code(String secret, long epochSeconds) throws Exception {
        return hotp(base32Decode(secret), epochSeconds / STEP_SECONDS, DIGITS);
    }

    /** Ma khan cap 8 so, doi moi 5 phut. Khop voi shield/emergency.py. */
    public static String emergencyCode(String secret, long epochSeconds) throws Exception {
        return hotp(base32Decode(secret), epochSeconds / EMERGENCY_WINDOW_SECONDS, EMERGENCY_DIGITS);
    }

    private static String hotp(byte[] key, long counter, int digits) throws Exception {
        Mac mac = Mac.getInstance("HmacSHA1");
        mac.init(new SecretKeySpec(key, "HmacSHA1"));
        byte[] digest = mac.doFinal(ByteBuffer.allocate(8).putLong(counter).array());
        int offset = digest[digest.length - 1] & 0x0F;
        int value = ((digest[offset] & 0x7F) << 24) | ((digest[offset + 1] & 0xFF) << 16)
                | ((digest[offset + 2] & 0xFF) << 8) | (digest[offset + 3] & 0xFF);
        int mod = 1;
        for (int i = 0; i < digits; i++) mod *= 10;
        String s = Integer.toString(value % mod);
        while (s.length() < digits) s = "0" + s;
        return s;
    }

    public static int emergencySecondsLeft(long epochSeconds) {
        return (int) (EMERGENCY_WINDOW_SECONDS - (epochSeconds % EMERGENCY_WINDOW_SECONDS));
    }

    public static int secondsLeft(long epochSeconds) {
        return (int) (STEP_SECONDS - (epochSeconds % STEP_SECONDS));
    }
}
