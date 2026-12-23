package vn.namlinh.shield.child;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.net.VpnService;

/** Bat lai bao ve sau khi khoi dong may. */
public class BootReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent intent) {
        GuardService.start(c);
        Store st = new Store(c);
        if (st.flag("web_filter", false) && VpnService.prepare(c) == null) {
            c.startService(new Intent(c, DnsVpn.class));
        }
    }
}
