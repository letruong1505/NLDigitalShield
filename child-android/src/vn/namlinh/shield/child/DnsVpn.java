package vn.namlinh.shield.child;

import android.content.Intent;
import android.net.VpnService;
import android.os.ParcelFileDescriptor;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Loc web bang DNS ngay tren dien thoai (khong gui du lieu ra ngoai).
 * Chi dia chi DNS ao 10.111.222.2 di qua VPN; moi luong du lieu khac di thang mang that.
 * Ten mien bi chan nhan cau tra loi rong; ten mien khac duoc hoi lai may chu DNS loc cho gia dinh
 * (Cloudflare 1.1.1.3, chan san trang nguoi lon va ma doc).
 */
public class DnsVpn extends VpnService implements Runnable {
    static final String FAKE_DNS = "10.111.222.2";
    static volatile boolean running = false;
    private ParcelFileDescriptor tun;
    private Thread thread;
    private ExecutorService pool;

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        if (intent != null && "stop".equals(intent.getAction())) {
            stopVpn();
            stopSelf();
            return START_NOT_STICKY;
        }
        if (thread == null) {
            try {
                Builder b = new Builder();
                b.setSession("Nam Linh Digital - loc web");
                b.addAddress("10.111.222.1", 32);
                b.addDnsServer(FAKE_DNS);
                b.addRoute(FAKE_DNS, 32);
                b.setBlocking(true);
                try { b.addDisallowedApplication(getPackageName()); } catch (Exception ignored) { }
                tun = b.establish();
                if (tun == null) { stopSelf(); return START_NOT_STICKY; }
                pool = Executors.newFixedThreadPool(4);
                running = true;
                thread = new Thread(this, "nls-dns");
                thread.start();
            } catch (Exception e) {
                stopSelf();
            }
        }
        return START_STICKY;
    }

    @Override
    public void run() {
        try {
            final FileInputStream in = new FileInputStream(tun.getFileDescriptor());
            final FileOutputStream out = new FileOutputStream(tun.getFileDescriptor());
            byte[] buf = new byte[32767];
            final Store st = new Store(this);
            while (running) {
                int n = in.read(buf);
                if (n <= 0) continue;
                final byte[] pkt = new byte[n];
                System.arraycopy(buf, 0, pkt, 0, n);
                final DnsPacket.Query q = DnsPacket.parse(pkt, n);
                if (q == null) continue;
                pool.execute(new Runnable() {
                    @Override
                    public void run() { handle(st, pkt, q, out); }
                });
            }
        } catch (Exception ignored) {
            // tun dong khi dung VPN
        }
    }

    private void handle(Store st, byte[] pkt, DnsPacket.Query q, FileOutputStream out) {
        try {
            byte[] reply;
            byte[] safe = Lists.safeSearch(q.name, st);
            Set<String> blocked = Lists.blocked(this, st);
            boolean off = st.paused();
            if (!off && safe != null) {
                reply = DnsPacket.answer(pkt, q, q.qtype == DnsPacket.TYPE_A ? safe : null);
            } else if (!off && Rules.domainBlocked(q.name, blocked)) {
                reply = DnsPacket.answer(pkt, q, q.qtype == DnsPacket.TYPE_A ? new byte[4] : null);
                GuardService.noteBlocked(this, q.name);
            } else {
                reply = forward(st, pkt, q);
            }
            if (reply != null) {
                synchronized (out) { out.write(reply); }
            }
        } catch (Exception ignored) {
            // mot truy van loi khong anh huong truy van khac
        }
    }

    private byte[] forward(Store st, byte[] pkt, DnsPacket.Query q) throws Exception {
        byte[] dns = DnsPacket.dnsPayload(pkt, q);
        String upstream = st.flag("block_adult", true) ? "1.1.1.3" : "1.1.1.1";
        String backup = st.flag("block_adult", true) ? "1.0.0.3" : "8.8.8.8";
        for (String host : new String[]{upstream, backup}) {
            DatagramSocket s = new DatagramSocket();
            try {
                protect(s);
                s.setSoTimeout(4000);
                s.send(new DatagramPacket(dns, dns.length, InetAddress.getByName(host), 53));
                byte[] rb = new byte[4096];
                DatagramPacket rp = new DatagramPacket(rb, rb.length);
                s.receive(rp);
                byte[] resp = new byte[rp.getLength()];
                System.arraycopy(rb, 0, resp, 0, rp.getLength());
                return DnsPacket.wrap(q, resp, resp.length);
            } catch (Exception e) {
                // thu may chu du phong
            } finally {
                s.close();
            }
        }
        return null;
    }

    private void stopVpn() {
        running = false;
        try { if (tun != null) tun.close(); } catch (Exception ignored) { }
        tun = null;
        thread = null;
        if (pool != null) pool.shutdownNow();
    }

    @Override
    public void onRevoke() {
        stopVpn();
        GuardService.noteVpnOff(this);
        super.onRevoke();
    }

    @Override
    public void onDestroy() {
        stopVpn();
        super.onDestroy();
    }
}
