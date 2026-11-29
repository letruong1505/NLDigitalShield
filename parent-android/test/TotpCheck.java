import vn.namlinh.shield.parent.Totp;

/** Kiem tra Totp voi vector RFC 6238 (SHA1, T=59 -> 287082 o 6 so). Chay: javac + java tren Linux. */
public class TotpCheck {
    public static void main(String[] args) throws Exception {
        String secret = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ";
        String got = Totp.code(secret, 59L);
        System.out.println("T=59 -> " + got + (got.equals("287082") ? " OK" : " SAI"));
        if (!got.equals("287082")) System.exit(1);
        String got2 = Totp.code(secret, 1111111109L);
        System.out.println("T=1111111109 -> " + got2 + " (RFC 8 so 07081804 -> 081804)");
        if (!got2.equals("081804")) System.exit(1);
        System.out.println("secondsLeft(60)=" + Totp.secondsLeft(60L));
        String em = Totp.emergencyCode("JBSWY3DPEHPK3PXP", 1700000000L);
        System.out.println("emergency -> " + em + (em.equals("67588998") ? " OK" : " SAI"));
        if (!em.equals("67588998")) System.exit(1);
    }
}
