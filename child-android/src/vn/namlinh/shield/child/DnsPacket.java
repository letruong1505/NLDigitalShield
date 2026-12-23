package vn.namlinh.shield.child;

/**
 * Doc va tao goi DNS tren IPv4/UDP (logic thuan, test duoc khong can Android).
 * Dung cho bo loc DNS chay trong VpnService: chi DNS di qua VPN, du lieu khac di mang that.
 */
public final class DnsPacket {
    private DnsPacket() {}

    public static final int TYPE_A = 1;
    public static final int TYPE_AAAA = 28;

    /** Thong tin mot truy van DNS lay tu goi IP. */
    public static final class Query {
        public int ipHeaderLen;
        public byte[] srcIp = new byte[4];
        public byte[] dstIp = new byte[4];
        public int srcPort;
        public int dstPort;
        public int dnsOffset;
        public int dnsLength;
        public String name;
        public int qtype;
        public int questionEnd; // vi tri ket thuc phan cau hoi (tinh tu dau DNS)
    }

    /** Tra ve null neu khong phai truy van DNS IPv4/UDP hop le. */
    public static Query parse(byte[] pkt, int len) {
        if (len < 28) return null;
        if (((pkt[0] >> 4) & 0xF) != 4) return null;
        int ihl = (pkt[0] & 0xF) * 4;
        if (ihl < 20 || len < ihl + 8 + 12) return null;
        if ((pkt[9] & 0xFF) != 17) return null; // UDP
        Query q = new Query();
        q.ipHeaderLen = ihl;
        System.arraycopy(pkt, 12, q.srcIp, 0, 4);
        System.arraycopy(pkt, 16, q.dstIp, 0, 4);
        q.srcPort = u16(pkt, ihl);
        q.dstPort = u16(pkt, ihl + 2);
        int udpLen = u16(pkt, ihl + 4);
        if (q.dstPort != 53) return null;
        q.dnsOffset = ihl + 8;
        q.dnsLength = Math.min(udpLen - 8, len - q.dnsOffset);
        if (q.dnsLength < 12) return null;
        int qd = u16(pkt, q.dnsOffset + 4);
        if (qd < 1) return null;
        StringBuilder sb = new StringBuilder();
        int p = q.dnsOffset + 12;
        int end = q.dnsOffset + q.dnsLength;
        while (p < end) {
            int l = pkt[p] & 0xFF;
            if (l == 0) { p++; break; }
            if ((l & 0xC0) != 0 || p + 1 + l > end) return null;
            if (sb.length() > 0) sb.append('.');
            for (int i = 0; i < l; i++) sb.append((char) (pkt[p + 1 + i] & 0xFF));
            p += 1 + l;
        }
        if (p + 4 > end) return null;
        q.qtype = u16(pkt, p);
        q.questionEnd = p + 4 - q.dnsOffset;
        q.name = sb.toString().toLowerCase(java.util.Locale.ROOT);
        return q;
    }

    /**
     * Tao cau tra loi cho truy van: ip != null va loai A thi tra ve mot ban ghi A,
     * nguoc lai tra ve khong co ban ghi (NOERROR) de ung dung khong ket noi duoc.
     */
    public static byte[] answer(byte[] pkt, Query q, byte[] ip) {
        boolean withA = ip != null && q.qtype == TYPE_A;
        int dnsLen = q.questionEnd + (withA ? 16 : 0);
        byte[] dns = new byte[dnsLen];
        System.arraycopy(pkt, q.dnsOffset, dns, 0, q.questionEnd);
        dns[2] = (byte) 0x81; // QR=1, RD=1
        dns[3] = (byte) 0x80; // RA=1, RCODE=0
        dns[4] = 0; dns[5] = 1; // QDCOUNT
        dns[6] = 0; dns[7] = (byte) (withA ? 1 : 0); // ANCOUNT
        dns[8] = 0; dns[9] = 0; dns[10] = 0; dns[11] = 0;
        if (withA) {
            int p = q.questionEnd;
            dns[p] = (byte) 0xC0; dns[p + 1] = 12;      // ten tro ve cau hoi
            dns[p + 2] = 0; dns[p + 3] = 1;             // TYPE A
            dns[p + 4] = 0; dns[p + 5] = 1;             // CLASS IN
            dns[p + 6] = 0; dns[p + 7] = 0; dns[p + 8] = 0; dns[p + 9] = 60; // TTL 60s
            dns[p + 10] = 0; dns[p + 11] = 4;
            System.arraycopy(ip, 0, dns, p + 12, 4);
        }
        return wrap(q, dns, dns.length);
    }

    /** Boc goi DNS (tu may chu that) thanh goi IPv4/UDP gui nguoc ve ung dung. */
    public static byte[] wrap(Query q, byte[] dns, int dnsLen) {
        int total = 20 + 8 + dnsLen;
        byte[] out = new byte[total];
        out[0] = 0x45;
        out[2] = (byte) (total >> 8); out[3] = (byte) total;
        out[6] = 0x40; // khong phan manh
        out[8] = 64;   // TTL
        out[9] = 17;   // UDP
        System.arraycopy(q.dstIp, 0, out, 12, 4); // tra loi tu dia chi DNS ao
        System.arraycopy(q.srcIp, 0, out, 16, 4);
        int cs = checksum(out, 0, 20);
        out[10] = (byte) (cs >> 8); out[11] = (byte) cs;
        out[20] = (byte) (q.dstPort >> 8); out[21] = (byte) q.dstPort;
        out[22] = (byte) (q.srcPort >> 8); out[23] = (byte) q.srcPort;
        int udpLen = 8 + dnsLen;
        out[24] = (byte) (udpLen >> 8); out[25] = (byte) udpLen;
        // UDP checksum = 0 (cho phep voi IPv4)
        System.arraycopy(dns, 0, out, 28, dnsLen);
        return out;
    }

    public static int checksum(byte[] b, int off, int len) {
        long sum = 0;
        for (int i = off; i < off + len - 1; i += 2) sum += ((b[i] & 0xFF) << 8) | (b[i + 1] & 0xFF);
        if ((len & 1) == 1) sum += (b[off + len - 1] & 0xFF) << 8;
        while ((sum >> 16) != 0) sum = (sum & 0xFFFF) + (sum >> 16);
        return (int) (~sum & 0xFFFF);
    }

    static int u16(byte[] b, int i) {
        return ((b[i] & 0xFF) << 8) | (b[i + 1] & 0xFF);
    }

    /** Lay phan DNS (de chuyen tiep len may chu that). */
    public static byte[] dnsPayload(byte[] pkt, Query q) {
        byte[] out = new byte[q.dnsLength];
        System.arraycopy(pkt, q.dnsOffset, out, 0, q.dnsLength);
        return out;
    }
}
