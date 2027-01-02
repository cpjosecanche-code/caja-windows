package mx.modelorama.panel;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

// Lo que la entrada del panel (assets/entrada-huella.js) le pide al candado de la app.
@CapacitorPlugin(name = "Candado")
public class CandadoPlugin extends Plugin {
    private Candado c() { return ((MainActivity) getActivity()).candado(); }
    private void enPantalla(PluginCall call, Runnable r) {
        getActivity().runOnUiThread(() -> { if (c() == null) call.reject("Sin candado"); else r.run(); });
    }
    void activado() { notifyListeners("activado", new JSObject()); }

    @PluginMethod public void estado(PluginCall call) {
        enPantalla(call, () -> call.resolve(new JSObject().put("activo", c().activado()).put("puede", c().sePuede())));
    }
    @PluginMethod public void sesion(PluginCall call) {
        boolean hay = Boolean.TRUE.equals(call.getBoolean("hay", true));
        enPantalla(call, () -> { c().sesion(hay); call.resolve(); });
    }
    @PluginMethod public void huella(PluginCall call) {
        enPantalla(call, () -> c().huella((ok, mensaje) -> call.resolve(new JSObject().put("ok", ok).put("mensaje", mensaje))));
    }
    @PluginMethod public void quitar(PluginCall call) {
        enPantalla(call, () -> { c().quitar(); call.resolve(); });
    }
}
