package mx.modelorama.panel;

import android.app.AlertDialog;
import android.content.Context;
import android.content.SharedPreferences;
import android.content.pm.ApplicationInfo;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.inputmethod.InputMethodManager;
import android.webkit.WebView;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import androidx.activity.OnBackPressedCallback;
import androidx.annotation.NonNull;
import androidx.biometric.BiometricManager;
import androidx.biometric.BiometricManager.Authenticators;
import androidx.biometric.BiometricPrompt;
import androidx.core.content.ContextCompat;
import com.getcapacitor.BridgeActivity;

// Candado de la app (25 dic): huella, rostro o el PIN del celular. Vive en la app y no en la página, así que tapa
// el panel aunque no haya internet. La huella la revisa Android; la app solo recibe "sí" o "no".
// NO sustituye a la contraseña: la sesión del panel sigue siendo la de siempre.
class Candado {
    private static final int CON = Authenticators.BIOMETRIC_WEAK | Authenticators.DEVICE_CREDENTIAL;
    private static final String CLAVE = "activado";   // "si" | "no" | sin valor = todavía no se le pregunta
    // Del proceso, no de la pantalla: si Android rehace la pantalla no se vuelve a pedir; si cierra la app, sí
    private static boolean abierta = false;
    private static long salida = -1;

    private final BridgeActivity act;
    private final SharedPreferences pref;
    private final BiometricPrompt lector;
    private final Handler reloj = new Handler(Looper.getMainLooper());
    private final OnBackPressedCallback atras;
    private View tapa;
    private TextView texto;
    private Button boton;
    private boolean pedidoSolo, alFrente, preguntando;

    Candado(BridgeActivity a) {
        act = a;
        pref = a.getSharedPreferences("candado", Context.MODE_PRIVATE);
        lector = new BiometricPrompt(a, ContextCompat.getMainExecutor(a), new BiometricPrompt.AuthenticationCallback() {
            @Override public void onAuthenticationSucceeded(@NonNull BiometricPrompt.AuthenticationResult r) { abrir(); }
            @Override public void onAuthenticationError(int codigo, @NonNull CharSequence mensaje) {
                if (tapa != null) texto.setText("Usa tu huella, tu rostro o el PIN de tu celular.");
            }
        });
        atras = new OnBackPressedCallback(false) {
            @Override public void handleOnBackPressed() { act.moveTaskToBack(true); }
        };
        a.getOnBackPressedDispatcher().addCallback(a, atras);
    }

    private boolean activado() { return "si".equals(pref.getString(CLAVE, "")); }
    private boolean sePuede() { return BiometricManager.from(act).canAuthenticate(CON) == BiometricManager.BIOMETRIC_SUCCESS; }
    private long espera() {   // solo la app de pruebas (debuggable) puede acortar los 5 minutos
        boolean prueba = (act.getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0;
        return prueba ? pref.getLong("espera_prueba", ReglaCandado.ESPERA_MS) : ReglaCandado.ESPERA_MS;
    }
    private WebView web() { return act.getBridge() == null ? null : act.getBridge().getWebView(); }

    void alEmpezar() {   // onStart: antes de que se vea nada
        if (ReglaCandado.pedir(activado(), abierta, salida, SystemClock.elapsedRealtime(), espera())) tapar();
        ocultarEnRecientes(activado());
    }
    void alVolver() {   // onResume
        alFrente = true;
        if (tapa != null && !pedidoSolo) { pedidoSolo = true; pedir(); }
        if (tapa == null && !pref.contains(CLAVE)) reloj.postDelayed(this::ofrecer, 4000);
    }
    void alPausar() { alFrente = false; reloj.removeCallbacksAndMessages(null); }
    void alSalir() { if (tapa == null) salida = SystemClock.elapsedRealtime(); }   // onStop

    private void tapar() {
        abierta = false;
        if (tapa != null) return;
        pedidoSolo = false;
        WebView w = web();
        if (w != null) {
            InputMethodManager im = (InputMethodManager) act.getSystemService(Context.INPUT_METHOD_SERVICE);
            if (im != null) im.hideSoftInputFromWindow(w.getWindowToken(), 0);
            w.clearFocus(); w.setVisibility(View.INVISIBLE);
        }
        float d = act.getResources().getDisplayMetrics().density;
        int m = Math.round(28 * d);
        LinearLayout l = new LinearLayout(act);
        l.setOrientation(LinearLayout.VERTICAL); l.setGravity(Gravity.CENTER); l.setPadding(m, m, m, m);
        l.setBackgroundColor(Color.rgb(11, 36, 82)); l.setClickable(true); l.setFocusable(true);
        TextView t = new TextView(act);
        t.setText("Panel bloqueado"); t.setTextColor(Color.rgb(245, 184, 0)); t.setTextSize(26); t.setGravity(Gravity.CENTER);
        texto = new TextView(act);
        texto.setText("Usa tu huella, tu rostro o el PIN de tu celular."); texto.setTextColor(Color.WHITE); texto.setTextSize(17);
        texto.setGravity(Gravity.CENTER); texto.setPadding(0, m / 2, 0, m);
        boton = new Button(act); boton.setText("Desbloquear"); boton.setOnClickListener(v -> pedir());
        Button otra = new Button(act); otra.setText("Entrar con contraseña"); otra.setOnClickListener(v -> conContrasena());
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        l.addView(t); l.addView(texto); l.addView(boton, p); l.addView(otra, p);
        act.addContentView(l, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        tapa = l; atras.setEnabled(true);
    }

    private void pedir() {
        if (tapa == null) return;
        if (!sePuede()) {   // le quitaron la huella y el PIN al celular: solo queda la contraseña
            texto.setText("Tu celular no tiene huella ni PIN activos. Entra con tu contraseña.");
            boton.setVisibility(View.GONE); return;
        }
        boton.setVisibility(View.VISIBLE);
        lector.authenticate(new BiometricPrompt.PromptInfo.Builder().setTitle("Panel Modelorama")
            .setSubtitle("Desbloquea para entrar").setAllowedAuthenticators(CON).setConfirmationRequired(false).build());
    }

    private void abrir() {
        abierta = true; salida = -1;
        if (tapa != null) { ((ViewGroup) tapa.getParent()).removeView(tapa); tapa = null; }
        atras.setEnabled(false);
        WebView w = web();
        if (w != null) { w.setVisibility(View.VISIBLE); w.requestFocus(); }
    }

    // Quita la sesión del panel y el candado; hay que escribir la contraseña. Si no se pudo quitar la sesión, sigue bloqueada.
    // Solo se borra la sesión: lo demás (sobres escaneados sin subir) se conserva.
    private void conContrasena() {
        new AlertDialog.Builder(act).setTitle("Entrar con contraseña")
            .setMessage("Se cerrará tu cuenta en este celular y tendrás que escribir tu correo y contraseña.")
            .setNegativeButton("Cancelar", null)
            .setPositiveButton("Continuar", (x, y) -> {
                WebView w = web(); String url = act.getBridge().getServerUrl();
                if (w == null || url == null) { avisar(); return; }
                Uri u = Uri.parse(url);
                String js = "(function(){try{if(location.origin!=='" + u.getScheme() + "://" + u.getAuthority() + "')return 'no';"
                    + "try{sb.auth.signOut({scope:'local'}).catch(function(){})}catch(e){}"
                    + "localStorage.removeItem('modelorama-panel');"
                    + "return localStorage.getItem('modelorama-panel')===null?'ok':'no'}catch(e){return 'no'}})()";
                w.evaluateJavascript(js, r -> {
                    if (!"\"ok\"".equals(r)) { avisar(); return; }
                    pref.edit().remove(CLAVE).apply(); ocultarEnRecientes(false);
                    w.loadUrl(url); abrir();
                });
            }).show();
    }
    private void avisar() { if (tapa != null) texto.setText("No se pudo abrir la entrada. Revisa el internet y vuelve a intentar."); }

    // Se ofrece una vez, cuando ya hay alguien dentro del panel y el celular tiene huella o PIN
    private void ofrecer() {
        WebView w = web();
        if (!alFrente || preguntando || tapa != null || pref.contains(CLAVE) || w == null || !sePuede()) return;
        w.evaluateJavascript("(function(){try{var a=document.getElementById('vApp');return a&&a.offsetParent!==null?'si':'no'}catch(e){return 'no'}})()", r -> {
            if (!alFrente || preguntando || tapa != null || pref.contains(CLAVE)) return;
            if (!"\"si\"".equals(r)) { reloj.postDelayed(this::ofrecer, 5000); return; }
            preguntando = true;
            new AlertDialog.Builder(act).setTitle("¿Proteger el panel con tu huella?")
                .setMessage("Se pedirá tu huella, tu rostro o el PIN del celular al abrir la app y después de 5 minutos fuera de ella.")
                .setCancelable(false)
                .setPositiveButton("Sí, activar", (x, y) -> { preguntando = false; pref.edit().putString(CLAVE, "si").apply(); ocultarEnRecientes(true); tapar(); pedidoSolo = true; pedir(); })
                .setNegativeButton("No", (x, y) -> { preguntando = false; pref.edit().putString(CLAVE, "no").apply(); abierta = true; })
                .show();
        });
    }

    // Que en "aplicaciones recientes" no se vean las ventas (Android 13 o más). Sí deja tomar capturas de pantalla.
    private void ocultarEnRecientes(boolean si) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) act.setRecentsScreenshotEnabled(!si);
    }
}
