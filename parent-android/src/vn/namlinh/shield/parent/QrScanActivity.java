package vn.namlinh.shield.parent;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.ImageFormat;
import android.hardware.Camera;
import android.os.Bundle;
import android.view.Gravity;
import android.view.SurfaceHolder;
import android.view.SurfaceView;
import android.view.View;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import com.google.zxing.BinaryBitmap;
import com.google.zxing.PlanarYUVLuminanceSource;
import com.google.zxing.ReaderException;
import com.google.zxing.Result;
import com.google.zxing.common.HybridBinarizer;
import com.google.zxing.qrcode.QRCodeReader;

import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicBoolean;

/** Quet ma QR tu camera bang ZXing. Tra ve noi dung QR qua EXTRA_PAYLOAD. */
public class QrScanActivity extends Activity implements SurfaceHolder.Callback, Camera.PreviewCallback {
    static final String EXTRA_PAYLOAD = "payload";
    private static final int REQ_CAMERA = 11;
    private static final int MAX_PREVIEW_WIDTH = 1280;

    private Camera camera;
    private SurfaceView preview;
    private boolean surfaceReady = false;
    private final QRCodeReader reader = new QRCodeReader();
    private final AtomicBoolean busy = new AtomicBoolean(false);
    private final AtomicBoolean done = new AtomicBoolean(false);
    private final ExecutorService decoder = Executors.newSingleThreadExecutor();

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        FrameLayout root = new FrameLayout(this);
        preview = new SurfaceView(this);
        preview.getHolder().addCallback(this);
        root.addView(preview);
        TextView hint = new TextView(this);
        hint.setText("Đưa camera vào mã QR trên máy tính");
        hint.setTextColor(0xFFFFFFFF);
        hint.setTextSize(15);
        hint.setGravity(Gravity.CENTER);
        hint.setBackgroundColor(0x88000000);
        hint.setPadding(32, 32, 32, 32);
        FrameLayout.LayoutParams hp = new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.WRAP_CONTENT, Gravity.BOTTOM);
        root.addView(hint, hp);
        setContentView(root);

        if (checkSelfPermission("android.permission.CAMERA") != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[] {"android.permission.CAMERA"}, REQ_CAMERA);
        }
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] results) {
        if (requestCode != REQ_CAMERA) return;
        if (results.length > 0 && results[0] == PackageManager.PERMISSION_GRANTED) {
            if (surfaceReady) startCamera();
        } else {
            Toast.makeText(this, "Cần quyền camera để quét QR", Toast.LENGTH_LONG).show();
            finish();
        }
    }

    @Override
    public void surfaceCreated(SurfaceHolder holder) {
        surfaceReady = true;
        if (checkSelfPermission("android.permission.CAMERA") == PackageManager.PERMISSION_GRANTED) {
            startCamera();
        }
    }

    @Override
    public void surfaceChanged(SurfaceHolder holder, int format, int width, int height) {
        // Khong can xu ly: kich thuoc preview chon mot lan khi mo camera.
    }

    @Override
    public void surfaceDestroyed(SurfaceHolder holder) {
        surfaceReady = false;
        releaseCamera();
    }

    private void startCamera() {
        if (camera != null || done.get()) return;
        try {
            camera = Camera.open();
            Camera.Parameters p = camera.getParameters();
            Camera.Size best = null;
            for (Camera.Size s : p.getSupportedPreviewSizes()) {
                if (s.width <= MAX_PREVIEW_WIDTH && (best == null || s.width > best.width)) best = s;
            }
            if (best != null) p.setPreviewSize(best.width, best.height);
            p.setPreviewFormat(ImageFormat.NV21);
            camera.setParameters(p);
            camera.setDisplayOrientation(90);
            camera.setPreviewDisplay(preview.getHolder());
            camera.setPreviewCallback(this);
            camera.startPreview();
        } catch (Exception e) {
            Toast.makeText(this, "Không mở được camera", Toast.LENGTH_LONG).show();
            releaseCamera();
            finish();
        }
    }

    @Override
    public void onPreviewFrame(byte[] data, Camera cam) {
        if (done.get() || !busy.compareAndSet(false, true)) return;
        final Camera.Size size = cam.getParameters().getPreviewSize();
        final byte[] frame = data.clone(); // camera tai su dung bo dem sau khi callback ket thuc
        final int w = size.width;
        final int h = size.height;
        decoder.execute(new Runnable() {
            @Override
            public void run() {
                try {
                    PlanarYUVLuminanceSource src = new PlanarYUVLuminanceSource(frame, w, h, 0, 0, w, h, false);
                    Result r = reader.decode(new BinaryBitmap(new HybridBinarizer(src)));
                    if (done.compareAndSet(false, true)) {
                        final String text = r.getText();
                        runOnUiThread(new Runnable() {
                            @Override
                            public void run() {
                                Intent out = new Intent();
                                out.putExtra(EXTRA_PAYLOAD, text);
                                setResult(RESULT_OK, out);
                                finish();
                            }
                        });
                    }
                } catch (ReaderException e) {
                    // Chua thay ma trong khung hinh nay, thu khung tiep theo.
                } finally {
                    busy.set(false);
                }
            }
        });
    }

    private void releaseCamera() {
        if (camera == null) return;
        try {
            camera.setPreviewCallback(null);
            camera.stopPreview();
        } catch (RuntimeException ignored) {
            // Camera co the da dong.
        }
        camera.release();
        camera = null;
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (surfaceReady && camera == null
                && checkSelfPermission("android.permission.CAMERA") == PackageManager.PERMISSION_GRANTED) {
            startCamera();
        }
    }

    @Override
    protected void onPause() {
        super.onPause();
        releaseCamera();
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        decoder.shutdownNow();
    }
}
