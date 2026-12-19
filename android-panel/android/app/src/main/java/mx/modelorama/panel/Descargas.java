package mx.modelorama.panel;

import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.provider.MediaStore;
import android.util.Base64;
import androidx.core.content.FileProvider;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStream;

// Guarda en "Descargas" del celular los archivos que arma el panel (Excel, PDF, fotos) y los abre.
// En el navegador eso lo hace Chrome; dentro de la app hay que hacerlo aquí.
@CapacitorPlugin(name = "Descargas")
public class Descargas extends Plugin {

    @PluginMethod
    public void guardar(PluginCall call) {
        String nombre = call.getString("nombre", "archivo");
        String tipo = call.getString("tipo", "application/octet-stream");
        String datos = call.getString("base64");
        if (datos == null) { call.reject("Sin datos"); return; }
        try {
            byte[] bytes = Base64.decode(datos, Base64.DEFAULT);
            Uri uri;
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                ContentResolver cr = getContext().getContentResolver();
                ContentValues v = new ContentValues();
                v.put(MediaStore.MediaColumns.DISPLAY_NAME, nombre);
                v.put(MediaStore.MediaColumns.MIME_TYPE, tipo);
                v.put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS);
                uri = cr.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v);
                if (uri == null) throw new Exception("No se pudo crear el archivo");
                try (OutputStream o = cr.openOutputStream(uri)) { o.write(bytes); }
            } else {
                File dir = getContext().getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS);
                File f = new File(dir, nombre);
                try (FileOutputStream o = new FileOutputStream(f)) { o.write(bytes); }
                uri = FileProvider.getUriForFile(getContext(), getContext().getPackageName() + ".fileprovider", f);
            }
            JSObject r = new JSObject();
            r.put("ok", true);
            try {
                Intent i = new Intent(Intent.ACTION_VIEW);
                i.setDataAndType(uri, tipo);
                i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
                getContext().startActivity(i);
                r.put("abierto", true);
            } catch (Exception e) {
                r.put("abierto", false);   // no hay app para abrirlo: quedó en Descargas
            }
            call.resolve(r);
        } catch (Exception e) {
            call.reject("No se pudo guardar: " + e.getMessage());
        }
    }
}
