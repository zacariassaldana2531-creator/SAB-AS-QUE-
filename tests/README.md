# Pruebas automáticas de Lumbrario

Pruebas en navegador (Playwright + Chromium). Cada archivo arranca su propio servidor local con
`tests/serve.py`, que aplica las mismas cabeceras de seguridad que `vercel.json`. Así, si un cambio
rompe la política de seguridad (CSP), las pruebas lo detectan antes de publicar.

Requisitos: `pip install playwright && playwright install chromium`

| Archivo | Qué comprueba | Cómo se ejecuta |
| --- | --- | --- |
| `e2e.py` | Recorrido principal: inicio, explorar, categorías, quiz, guardados, búsqueda (móvil y escritorio) | `python3 tests/e2e.py . /tmp/salida` |
| `allpages.py` | Que cada contenido y categoría se abre sin errores | `python3 tests/allpages.py` |
| `anatomy.py` | Sección de anatomía | `python3 tests/anatomy.py` |
| `chem.py` | Sección de química | `python3 tests/chem.py .` |
| `countries.py` | Sección de países | `python3 tests/countries.py` |
| `rulers.py` | Sección de gobernantes | `python3 tests/rulers.py .` |
| `editorial.py` | Citas, tarjetas para redes, lectura en voz alta, efemérides | `python3 tests/editorial.py` |
| `voice.py` | Lectura en voz alta | `python3 tests/voice.py` |
| `dict_test.py` | Diccionario contextual | `python3 tests/dict_test.py "$PWD" /tmp/salida` |
| `reco.py` | Recomendaciones | `python3 tests/reco.py "$PWD"` |
| `admin_e2e.py`, `admin_rt.py` | Panel editorial y exportación de `content.js` | `python3 tests/admin_e2e.py . /tmp/salida` · `python3 tests/admin_rt.py "$PWD"` |

Notas:
- Las pruebas que usan Wikipedia en vivo («Hoy en la historia», diccionario) pueden fallar si
  Wikipedia limita las peticiones (error 429). No indica un fallo de la app.
- Si se cambia el script en línea de `index.html`, hay que actualizar su huella (`sha256-…`) en la
  CSP de `vercel.json`, o el navegador lo bloqueará.

## Nuevas en la Etapa 1
- `a11y.py` — auditoría automática de accesibilidad con axe-core (WCAG 2.0/2.1/2.2, A y AA) en 14 rutas. Requiere `npm i axe-core@4` en `/tmp/axe`. No sustituye una revisión manual (lector de pantalla, teclado).
- `offline.py` — instala el service worker, corta la red y comprueba inicio, artículo, búsqueda y páginas estáticas sin conexión.
- `split_parity.py` — compara la app con `content.js` completo y con el catálogo dividido (`data/`): mismo texto en 60 contenidos al azar, misma búsqueda y mismas cifras de «Cómo verificamos».
- `academy.py` — Academia: 8 cursos, página de curso, test de módulo aprobado y suspendido, curso completado y persistencia.
- `account.py` — cuentas y sincronización contra el Supabase real en dos «dispositivos». Necesita `LUMB_TEST_EMAIL` y `LUMB_TEST_PASSWORD` de un usuario de prueba con contraseña; al final elimina esa cuenta desde la app.
- `../supabase/tests/rls.sql` — prueba de permisos por fila en la base de datos.
