package mx.modelorama.panel;

import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.Intent;
import android.media.AudioAttributes;
import android.media.RingtoneManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import androidx.activity.EdgeToEdge;
import com.getcapacitor.Bridge;
import com.getcapacitor.BridgeActivity;
import com.getcapacitor.BridgeWebViewClient;

public class MainActivity extends BridgeActivity {
    private Candado candado;   // huella (25 dic)

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        registerPlugin(Descargas.class);
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
        crearCanalAvisos();
        candado = new Candado(this);
        // Ligas especiales del panel (abrir DMSS, WhatsApp, teléfono): las abre Android, no la app.
        Bridge b = getBridge();
        b.setWebViewClient(new BridgeWebViewClient(b) {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri u = request.getUrl();
                String s = u.getScheme() == null ? "" : u.getScheme();
                if (s.equals("intent")) {
                    try {
                        Intent i = Intent.parseUri(u.toString(), Intent.URI_INTENT_SCHEME);
                        try { startActivity(i); }
                        catch (Exception e) {
                            String alt = i.getStringExtra("browser_fallback_url");
                            String pkg = i.getPackage();
                            if (alt != null) startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(alt)));
                            else if (pkg != null) startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=" + pkg)));
                        }
                    } catch (Exception e) { /* liga mal formada: no hacer nada */ }
                    return true;
                }
                return super.shouldOverrideUrlLoading(view, request);
            }
        });
    }

    @Override public void onStart() { super.onStart(); candado.alEmpezar(); }
    @Override public void onResume() { super.onResume(); candado.alVolver(); }
    @Override public void onPause() { super.onPause(); candado.alPausar(); }
    @Override public void onStop() { super.onStop(); candado.alSalir(); }

    // Canal "Autorizaciones": suena y aparece arriba de la pantalla (prioridad alta).
    private void crearCanalAvisos() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return;
        NotificationChannel c = new NotificationChannel("autorizaciones", "Autorizaciones de las cajas", NotificationManager.IMPORTANCE_HIGH);
        c.setDescription("Solicitudes de autorización y avisos del punto de venta");
        c.enableVibration(true);
        c.setSound(RingtoneManager.getDefaultUri(RingtoneManager.TYPE_NOTIFICATION),
            new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_NOTIFICATION).build());
        NotificationManager nm = getSystemService(NotificationManager.class);
        if (nm != null) nm.createNotificationChannel(c);
    }
}
