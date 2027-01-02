package mx.modelorama.panel;

import android.app.AlertDialog;
import android.content.Context;
import android.content.SharedPreferences;
import android.content.pm.ApplicationInfo;
import android.graphics.Color;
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
    private static final String FUERA = "fuera";      // true = nadie ha entrado al panel (se ve la entrada, no las ventas)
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
    private Button boton, otra;
    private boolean esperando, pedidoSolo, alFrente, preguntando;

    private final Runnable alActivar;

    Candado(BridgeActivity a, Runnable alActivar) {
        act = a; this.alActivar = alActivar;
        pref = a.getSharedPreferences("candado", Context.MODE_PRIVATE);
        lector = new BiometricPrompt(a, ContextCompat.getMainExecutor(a), new BiometricPrompt.AuthenticationCallback() {
            @Override public void onAuthenticationSucceeded(@NonNull BiometricPrompt.AuthenticationResult r) { if (!responder(true)) abrir(); }
            @Override public void onAuthenticationError(int codigo, @NonNull CharSequence mensaje) {
                if (!responder(false) && tapa != null) texto.setText("Usa tu huella, tu rostro o el PIN de tu celular.");
            }
        });
        atras = new OnBackPressedCallback(false) {
            @Override public void handleOnBackPressed() { act.moveTaskToBack(true); }
        };
        a.getOnBackPressedDispatcher().addCallback(a, atras);
    }

    boolean activado() { return "si".equals(pref.getString(CLAVE, "")); }
    boolean sePuede() { return BiometricManager.from(act).canAuthenticate(CON) == BiometricManager.BIOMETRIC_SUCCESS; }
    private boolean prueba() { return (act.getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0; }
    private long espera() {   // solo la app de pruebas (debuggable) puede acortar los 5 minutos
        return prueba() ? pref.getLong("espera_prueba", ReglaCandado.ESPERA_MS) : ReglaCandado.ESPERA_MS;
    }
    private WebView web() { return act.getBridge() == null ? null : act.getBridge().getWebView(); }

    void alEmpezar() {   // onStart: antes de que se vea nada
        boolean fuera = pref.getBoolean(FUERA, false);
        if (!(fuera && abierta) && ReglaCandado.pedir(activado(), abierta, salida, SystemClock.elapsedRealtime(), espera())) {
            tapar();
            // Parece que nadie está dentro: se queda tapado hasta que la página confirme que no hay sesión (sesion()).
            // No basta con la nota: si cerraron la app de golpe después de "Salir", la sesión pudo no alcanzar a apartarse.
            if (fuera) esperarPagina();
        }
        ocultarEnRecientes(activado());
    }
    void alVolver() {   // onResume
        alFrente = true;
        if (tapa != null && !pedidoSolo) { pedidoSolo = true; pedir(); }
        if (tapa == null && !pref.contains(CLAVE)) reloj.postDelayed(this::ofrecer, 4000);
    }
    private void esperarPagina() {
        esperando = true; pedidoSolo = true;
        texto.setText("Abriendo…"); boton.setVisibility(View.GONE); otra.setVisibility(View.GONE);
        act.getWindow().getDecorView().postDelayed(() -> { if (esperando) yaNoEsperar(); }, 10_000);   // sin internet no carga la página
    }
    private void yaNoEsperar() {
        esperando = false;
        if (tapa == null) return;
        texto.setText("Usa tu huella, tu rostro o el PIN de tu celular."); boton.setVisibility(View.VISIBLE); otra.setVisibility(View.VISIBLE);
        if (alFrente) pedir(); else pedidoSolo = false;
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
        otra = new Button(act); otra.setText("Entrar con contraseña"); otra.setOnClickListener(v -> conContrasena());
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
        autenticar();
    }
    private void autenticar() {
        lector.authenticate(new BiometricPrompt.PromptInfo.Builder().setTitle("Pos Mode")
            .setSubtitle("Desbloquea para entrar").setAllowedAuthenticators(CON).setConfirmationRequired(false).build());
    }

    private void abrir() {
        abierta = true; salida = -1;
        if (tapa != null) { ((ViewGroup) tapa.getParent()).removeView(tapa); tapa = null; }
        atras.setEnabled(false);
        WebView w = web();
        if (w != null) { w.setVisibility(View.VISIBLE); w.requestFocus(); }
    }

    // Aparta la sesión del panel y enseña la entrada, donde se elige contraseña o huella (assets/entrada-huella.js).
    // Si no se pudo apartar (sin internet no carga la página), sigue bloqueada.
    private void conContrasena() {
        WebView w = web();
        if (w == null) { avisar(); return; }
        w.evaluateJavascript("(function(){try{return window.__apartarSesion&&window.__apartarSesion()?'ok':'no'}catch(e){return 'no'}})()", r -> {
            if (!"\"ok\"".equals(r)) { avisar(); return; }
            abrir(); sesion(false);
        });
    }

    // ---- Lo que pide la entrada del panel (CandadoPlugin) ----
    interface Respuesta { void lista(boolean ok, String mensaje); }
    private Respuesta pendiente;

    // hay = alguien está dentro del panel. Sin nadie dentro no se tapa: la entrada ya pide huella o contraseña.
    void sesion(boolean hay) {
        if (prueba() && pref.getBoolean("sesion_fija", false)) return;   // solo la app de pruebas: en el emulador no hay cuenta
        boolean antes = pref.getBoolean(FUERA, false);
        pref.edit().putBoolean(FUERA, !hay).apply();
        if (tapa != null) {
            if (!esperando) return;
            if (hay) yaNoEsperar(); else { esperando = false; abrir(); }   // hay sesión: huella · no hay: directo a la entrada
        } else if (hay && antes) { abierta = true; salida = -1; }
    }
    void huella(Respuesta r) {
        if (tapa != null || pendiente != null) { r.lista(false, ""); return; }
        if (!sePuede()) { r.lista(false, "Tu celular no tiene huella ni PIN activos. Entra con tu contraseña."); return; }
        pendiente = r; autenticar();
    }
    private boolean responder(boolean ok) {
        Respuesta r = pendiente; if (r == null) return false;
        pendiente = null;
        if (ok) { pref.edit().putBoolean(FUERA, false).apply(); abierta = true; salida = -1; }
        r.lista(ok, ok ? "" : "No se usó la huella. Toca el botón para intentar otra vez o usa tu contraseña.");
        return true;
    }
    void quitar() { pref.edit().remove(CLAVE).remove(FUERA).apply(); ocultarEnRecientes(false); }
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
                .setPositiveButton("Sí, activar", (x, y) -> { preguntando = false; pref.edit().putString(CLAVE, "si").apply(); alActivar.run(); ocultarEnRecientes(true); tapar(); pedidoSolo = true; pedir(); })
                .setNegativeButton("No", (x, y) -> { preguntando = false; pref.edit().putString(CLAVE, "no").apply(); abierta = true; })
                .show();
        });
    }

    // Que en "aplicaciones recientes" no se vean las ventas (Android 13 o más). Sí deja tomar capturas de pantalla.
    private void ocultarEnRecientes(boolean si) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) act.setRecentsScreenshotEnabled(!si);
    }
}
