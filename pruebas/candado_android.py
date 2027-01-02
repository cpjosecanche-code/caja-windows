"""25 dic: candado con huella de la app de Android, en un emulador (lo corre GitHub Actions; ver panel-android.yml).
Usa la app de pruebas (debuggable). No entra con ninguna cuenta: solo revisa cuándo tapa el panel y cuándo lo abre."""
import json, re, subprocess, sys, time, urllib.request
import websocket
P = 'mx.modelorama.panel'; mal = 0; n = 0
def adb(*a, e=None): return subprocess.run(['adb', *a], input=e, capture_output=True, text=True, timeout=120).stdout
sh = lambda c: adb('shell', c)
def rev(t, c, i=''):
    global mal, n; mal += not c; n += 1; print('OK   ' if c else 'FALLA', t, '' if c else i, flush=True)
    with open(f'candado-{n:02d}.png', 'wb') as f: f.write(subprocess.run(['adb', 'exec-out', 'screencap', '-p'], capture_output=True).stdout)
def ver():
    sh('uiautomator dump /sdcard/v.xml'); return sh('cat /sdcard/v.xml')
def esperar(f, s=40):
    fin = time.time() + s; x = ''
    while time.time() < fin:
        x = ver()
        if f(x): return True, x
        time.sleep(1)
    return False, re.findall(r'text="([^"]+)"', x)[:12]
def tocar(t):
    m = re.search(r'text="' + t + r'"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', ver(), re.I)
    if not m: return False
    a = list(map(int, m.groups())); sh(f'input tap {(a[0]+a[2])//2} {(a[1]+a[3])//2}'); return True
def prefs(espera, activado='si', fija='true'):
    x = f"<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map><string name=\"activado\">{activado}</string><long name=\"espera_prueba\" value=\"{espera}\" /><boolean name=\"sesion_fija\" value=\"{fija}\" /></map>\n"
    adb('shell', f"run-as {P} sh -c 'mkdir -p shared_prefs && cat > shared_prefs/candado.xml'", e=x)
matar = lambda: sh(f'am force-stop {P}')
abrir = lambda: sh(f'am start -W -n {P}/.MainActivity')
casa = lambda: sh('input keyevent KEYCODE_HOME')
bloq = lambda x: 'Panel bloqueado' in x or 'Desbloquea para entrar' in x
libre = lambda x: f'package="{P}"' in x and not bloq(x)
def pin(p='1234'):
    esperar(lambda x: 'Desbloquea para entrar' in x or 'password="true"' in x, 15)
    sh(f'input text {p}'); sh('input keyevent KEYCODE_ENTER')
adb('install', '-r', '-g', sys.argv[1]); sh('locksettings set-pin 1234'); sh('settings put system screen_off_timeout 1800000')
matar(); abrir(); time.sleep(6); ok, x = esperar(libre); rev('sin activar, no pide nada', ok, x)
matar(); prefs(300000); abrir(); ok, x = esperar(bloq); rev('activado: al abrir desde cero se bloquea', ok, x)
pin('9999'); time.sleep(2); ok, x = esperar(bloq, 10); rev('PIN equivocado: sigue bloqueado', ok, x)
for _ in range(6): sh('input keyevent KEYCODE_DEL')
pin(); ok, x = esperar(libre); rev('con el PIN del celular abre', ok, x)
casa(); time.sleep(3); abrir(); time.sleep(2); ok, x = esperar(libre, 10); rev('salir un momento no vuelve a pedirla', ok, x)
matar(); prefs(5000); abrir(); esperar(bloq); pin(); esperar(libre); casa(); time.sleep(8); abrir()
ok, x = esperar(bloq); rev('pasado el tiempo fuera, se bloquea', ok, x)
for _ in range(3):   # el primer "atrás" solo cierra el teclado del PIN
    if 'Panel bloqueado' in ver(): break
    sh('input keyevent KEYCODE_BACK'); time.sleep(2)
ok, x = esperar(lambda v: 'Panel bloqueado' in v, 10); rev('cancelar la huella deja la tapa', ok, x)
sh('input keyevent KEYCODE_BACK'); time.sleep(2); x = ver(); rev('atrás no abre el panel', f'package="{P}"' not in x or bloq(x))
abrir(); ok, x = esperar(bloq, 15); rev('al regresar sigue bloqueado', ok, x)
if 'Panel bloqueado' not in ver(): sh('input keyevent KEYCODE_BACK'); time.sleep(2)
rev('hay salida con contraseña', tocar('Entrar con contraseña'))
ok, x = esperar(lambda v: libre(v) and 'Entrar al panel' in v, 30); rev('con contraseña: enseña la entrada', ok, x)
rev('y el candado sigue puesto', 'name="activado"' in sh(f'run-as {P} cat shared_prefs/candado.xml'))
# 2 ene 2027: sin cuenta abierta no pide la huella antes de la contraseña, y la huella sale en la entrada
def js(c):
    pid = sh(f'pidof {P}').strip(); adb('forward', 'tcp:9333', f'localabstract:webview_devtools_remote_{pid}')
    t = [x for x in json.load(urllib.request.urlopen('http://127.0.0.1:9333/json', timeout=20)) if x['type'] == 'page'][0]
    w = websocket.create_connection(t['webSocketDebuggerUrl'], suppress_origin=True, timeout=20)
    w.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate', 'params': {'expression': c, 'returnByValue': True}}))
    while True:
        r = json.loads(w.recv())
        if r.get('id') == 1: w.close(); return r['result']['result'].get('value')
matar(); prefs(300000, fija='false'); abrir(); esperar(bloq); pin(); esperar(lambda v: libre(v) and 'Entrar al panel' in v); time.sleep(3)
matar(); abrir(); time.sleep(5); ok, x = esperar(lambda v: libre(v) and 'Entrar al panel' in v); rev('sin cuenta abierta va directo a la entrada, sin pedir la huella antes', ok, x)
js("localStorage.setItem('panel-apartada', JSON.stringify({access_token:'a',refresh_token:'b',expires_at:4e9,user:{id:'u',email:'prueba@ejemplo.com'}}))")
time.sleep(12)   # el celular tarda unos segundos en escribirlo en su memoria
matar(); abrir(); ok, x = esperar(lambda v: 'Desbloquea para entrar' in v or 'password="true"' in v and 'Entrar al panel' not in v); rev('con la cuenta apartada, la huella sale sola en la entrada', ok, x)
for _ in range(4):
    v = ver()
    if 'Desbloquea para entrar' not in v: break
    sh('input keyevent KEYCODE_BACK'); time.sleep(4)
ok, x = esperar(lambda v: 'Entrar con huella' in v and 'o con tu contraseña' in v, 15); rev('si la cancela, quedan los dos caminos', ok, [x, sh('uiautomator dump /sdcard/w.xml'), ver()[:600], sh('dumpsys window | grep mCurrentFocus')])
rev('no entró sin huella', js("localStorage.getItem('panel-apartada') !== null && localStorage.getItem('modelorama-panel') === null"))
tocar('.*Entrar con huella'); pin(); time.sleep(6)
rev('con la huella regresa la cuenta', js("localStorage.getItem('panel-apartada') === null")); rev('y queda anotado que ya abrió', 'name="fuera" value="true"' not in sh(f'run-as {P} cat shared_prefs/candado.xml') or 'Entrar al panel' in ver())
js("localStorage.removeItem('panel-apartada'); localStorage.setItem('modelorama-panel', JSON.stringify({access_token:'a',refresh_token:'b',expires_at:4e9,user:{id:'u'}}))"); time.sleep(12)
matar(); prefs(300000, fija='false" /><boolean name="fuera" value="true'); abrir(); ok, x = esperar(lambda v: 'Desbloquea para entrar' in v or 'password="true"' in v and 'Entrar al panel' not in v, 20)
rev('Salir y cerrar de golpe: si la sesión seguía ahí, pide la huella', ok, x)
matar(); prefs(300000); sh('locksettings clear --old 1234'); abrir(); ok, x = esperar(lambda v: 'no tiene huella ni PIN' in v)
rev('si el celular se queda sin PIN, no se abre solo', ok, x)
print('FALLAS:', mal); sys.exit(bool(mal))
