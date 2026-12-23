package vn.namlinh.shield.child;

import android.app.admin.DeviceAdminReceiver;
import android.content.Context;
import android.content.Intent;

/** Quan tri thiet bi: khong go duoc app khi chua tat quyen nay (Cai dat da duoc Tro nang bao ve). */
public class AdminReceiver extends DeviceAdminReceiver {
    @Override
    public CharSequence onDisableRequested(Context c, Intent i) {
        return "Tắt quyền này sẽ cho phép gỡ Nam Linh Digital. Hãy hỏi phụ huynh.";
    }
}
