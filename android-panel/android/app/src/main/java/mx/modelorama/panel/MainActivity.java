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
import com.getcapacitor.PluginHandle;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;

public class MainActivity extends BridgeActivity {
    private Candado candado;   // huella (25 dic)

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        registerPlugin(Descargas.class); registerPlugin(CandadoPlugin.class);
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
        crearCanalAvisos();
        candado = new Candado(this, () -> {
            PluginHandle h = getBridge().getPlugin("Candado");
            if (h != null) ((CandadoPlugin) h.getInstance()).activado();
        });
        final String entrada = leerEntrada();
        // Ligas especiales del panel (abrir DMSS, WhatsApp, teléfono): las abre Android, no la app.
        Bridge b = getBridge();
        b.setWebViewClient(new BridgeWebViewClient(b) {
            @Override
            public void onPageFinished(WebView view, String url) {   // la huella en la pantalla de contraseña (2 ene 2027)
                super.onPageFinished(view, url);
                String casa = b.getServerUrl();
                if (casa == null || url == null || entrada.isEmpty()) return;
                Uri x = Uri.parse(casa), y = Uri.parse(url);
                if ("https".equals(y.getScheme()) && x.getAuthority() != null && x.getAuthority().equals(y.getAuthority())) view.evaluateJavascript(entrada, null);
            }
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

    Candado candado() { return candado; }
    private String leerEntrada() {
        try (InputStream i = getAssets().open("entrada-huella.js")) {
            ByteArrayOutputStream o = new ByteArrayOutputStream(); byte[] t = new byte[8192]; int n;
            while ((n = i.read(t)) > 0) o.write(t, 0, n);
            return o.toString("UTF-8");
        } catch (Exception e) { return ""; }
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
