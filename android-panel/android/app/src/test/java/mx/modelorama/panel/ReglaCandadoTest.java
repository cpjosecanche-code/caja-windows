package mx.modelorama.panel;

import static org.junit.Assert.assertEquals;
import org.junit.Test;

public class ReglaCandadoTest {
    private static final long E = ReglaCandado.ESPERA_MS;
    private void rev(boolean espero, boolean act, boolean abierta, long salida, long ahora) {
        assertEquals(espero, ReglaCandado.pedir(act, abierta, salida, ahora, E));
    }
    @Test public void apagadoNuncaPide() { rev(false, false, false, -1, 0); rev(false, false, true, 0, E * 9); }
    @Test public void alAbrirDesdeCeroPide() { rev(true, true, false, -1, 10); }
    @Test public void sinHaberSalidoNoPide() { rev(false, true, true, -1, E * 9); }
    @Test public void menosDeCincoMinutosNoPide() { rev(false, true, true, 1000, 1000 + E - 1); }
    @Test public void cincoMinutosPide() { rev(true, true, true, 1000, 1000 + E); }
    @Test public void relojRaroPide() { rev(true, true, true, 5000, 10); }
    @Test public void siSigueBloqueadaPide() { rev(true, true, false, 1000, 1001); }
}
