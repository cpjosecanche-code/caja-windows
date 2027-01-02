package mx.modelorama.panel;

// Cuándo se pide la huella. Sin nada de Android para poder probarla sola (ReglaCandadoTest).
final class ReglaCandado {
    static final long ESPERA_MS = 5 * 60_000L;   // decisión del propietario (25 dic): 5 minutos fuera de la app
    private ReglaCandado() {}

    // abierta: ya se desbloqueó desde que Android arrancó la app. salida: reloj al salir (-1 = no ha salido).
    static boolean pedir(boolean activado, boolean abierta, long salida, long ahora, long espera) {
        if (!activado) return false;
        if (!abierta) return true;
        if (salida < 0) return false;
        long fuera = ahora - salida;
        return fuera < 0 || fuera >= espera;
    }
}
