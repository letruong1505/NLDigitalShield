import java.util.HashSet;
import java.util.Set;
import vn.namlinh.shield.child.DnsPacket;
import vn.namlinh.shield.child.Rules;

/** Kiem thu logic thuan, chay bang javac/java thuong (khong can Android). */
public class RulesTest {
    static int fails = 0;

    static void check(boolean cond, String msg) {
        if (!cond) { fails++; System.out.println("FAIL: " + msg); }
    }

    public static void main(String[] a) {
        java.util.List<String> names = java.util.Arrays.asList("Tài Xỉu", "sunwin", "ga");
        check(Rules.nameBlocked("Tài Xỉu Club", "com.abc.game", names), "ten co dau");
        check(Rules.nameBlocked("Game bai", "vip.sunwin.app", names), "khop ten goi");
        check(!Rules.nameBlocked("Google", "com.google.android.gm", names), "ten qua ngan bi bo qua");
        check(Rules.parseHm("07:30") == 450, "parse");
        check(Rules.parseHm("25:00") == -1, "parse bad");
        check(Rules.inside(8 * 60, "07:00", "21:00"), "inside day");
        check(!Rules.inside(22 * 60, "07:00", "21:00"), "outside day");
        check(Rules.inside(23 * 60, "22:00", "06:00"), "overnight late");
        check(Rules.inside(5 * 60, "22:00", "06:00"), "overnight early");
        check(!Rules.inside(12 * 60, "22:00", "06:00"), "overnight noon");
        check(Rules.decide(600, "07:00", "21:00", 60, 0, 59 * 60).equals(Rules.OK), "ok");
        check(Rules.decide(600, "07:00", "21:00", 60, 0, 60 * 60).equals(Rules.LIMIT), "limit");
        check(Rules.decide(600, "07:00", "21:00", 60, 15, 60 * 60).equals(Rules.OK), "bonus");
        check(Rules.decide(1300, "07:00", "21:00", 60, 0, 0).equals(Rules.OUTSIDE), "outside");
        Set<String> s = new HashSet<String>();
        s.add("facebook.com");
        check(Rules.domainBlocked("m.facebook.com", s), "subdomain");
        check(Rules.domainBlocked("FACEBOOK.COM.", s), "case/dot");
        check(!Rules.domainBlocked("notfacebook.com", s), "suffix only");

        // DNS: truy van A cho www.google.com tu 10.111.222.1:40000 toi 10.111.222.2:53
        byte[] dns = buildQuery("www.google.com", 1);
        byte[] pkt = DnsPacketWrapTest.ip(dns);
        DnsPacket.Query q = DnsPacket.parse(pkt, pkt.length);
        check(q != null, "parse dns");
        check(q != null && q.name.equals("www.google.com") && q.qtype == 1, "dns name/type");
        byte[] resp = DnsPacket.answer(pkt, q, new byte[]{(byte) 216, (byte) 239, 38, 120});
        DnsPacket.Query back = DnsPacket.parse(swapForParse(resp), resp.length);
        check(resp.length == 28 + q.questionEnd + 16, "answer length");
        check((resp[28 + 7] & 0xFF) == 1, "ancount 1");
        check((resp[resp.length - 4] & 0xFF) == 216, "answer ip");
        check(back != null && back.name.equals("www.google.com"), "answer echoes question");
        byte[] empty = DnsPacket.answer(pkt, q, null);
        check((empty[28 + 7] & 0xFF) == 0, "blocked has no answer");
        check(DnsPacket.checksum(resp, 0, 20) == 0, "ip checksum valid");
        System.out.println(fails == 0 ? "OK" : (fails + " failures"));
        if (fails > 0) System.exit(1);
    }

    static byte[] buildQuery(String name, int type) {
        java.io.ByteArrayOutputStream b = new java.io.ByteArrayOutputStream();
        b.write(0x12); b.write(0x34); b.write(0x01); b.write(0x00);
        b.write(0); b.write(1); b.write(0); b.write(0); b.write(0); b.write(0); b.write(0); b.write(0);
        for (String part : name.split("\\.")) {
            b.write(part.length());
            for (char c : part.toCharArray()) b.write(c);
        }
        b.write(0);
        b.write(0); b.write(type); b.write(0); b.write(1);
        return b.toByteArray();
    }

    /** Doi cong de parse() coi goi tra loi la truy van (dstPort 53). */
    static byte[] swapForParse(byte[] resp) {
        byte[] c = resp.clone();
        c[22] = 0; c[23] = 53;
        return c;
    }
}

class DnsPacketWrapTest {
    static byte[] ip(byte[] dns) {
        byte[] out = new byte[28 + dns.length];
        out[0] = 0x45;
        int total = out.length;
        out[2] = (byte) (total >> 8); out[3] = (byte) total;
        out[8] = 64; out[9] = 17;
        out[12] = 10; out[13] = 111; out[14] = (byte) 222; out[15] = 1;
        out[16] = 10; out[17] = 111; out[18] = (byte) 222; out[19] = 2;
        out[20] = (byte) (40000 >> 8); out[21] = (byte) 40000;
        out[22] = 0; out[23] = 53;
        int ul = 8 + dns.length;
        out[24] = (byte) (ul >> 8); out[25] = (byte) ul;
        System.arraycopy(dns, 0, out, 28, dns.length);
        return out;
    }
}
