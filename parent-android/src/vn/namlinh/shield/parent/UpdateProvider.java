package vn.namlinh.shield.parent;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.database.Cursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import java.io.File;
import java.io.FileNotFoundException;

/** Chia se file APK cap nhat cho trinh cai dat (chi doc, khong xuat ra ngoai). */
public final class UpdateProvider extends ContentProvider {
    public static final String AUTHORITY = "vn.namlinh.shield.parent.updates";

    @Override
    public boolean onCreate() {
        return true;
    }

    @Override
    public ParcelFileDescriptor openFile(Uri uri, String mode) throws FileNotFoundException {
        String last = uri.getLastPathSegment();
        if (!UpdateChecker.FILE_NAME.equals(last)) throw new FileNotFoundException("Khong hop le");
        File f = new File(getContext().getExternalFilesDir(null), UpdateChecker.FILE_NAME);
        return ParcelFileDescriptor.open(f, ParcelFileDescriptor.MODE_READ_ONLY);
    }

    @Override
    public String getType(Uri uri) {
        return "application/vnd.android.package-archive";
    }

    @Override
    public Cursor query(Uri uri, String[] projection, String selection, String[] args, String order) {
        return null;
    }

    @Override
    public Uri insert(Uri uri, ContentValues values) {
        return null;
    }

    @Override
    public int delete(Uri uri, String selection, String[] args) {
        return 0;
    }

    @Override
    public int update(Uri uri, ContentValues values, String selection, String[] args) {
        return 0;
    }
}
