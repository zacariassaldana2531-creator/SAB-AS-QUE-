# Supabase (Lumbrario)

Proyecto: `lumbrario` (`uawvsledxqzbpimcycks`, us-east-1), organización Maison Saldana, plan gratuito.

- `migrations/` — esquema aplicado: perfiles, copia del progreso (`user_state`), progreso por curso (`course_progress`), reglas por fila y borrado de cuenta.
- `tests/rls.sql` — prueba de permisos: crea dos usuarios dentro de una transacción, comprueba que cada uno solo ve y cambia lo suyo, y lo deshace todo al final (lanza un error con el resultado a propósito).

La clave publicable que usa `sync.js` es pública por diseño; la protección la dan las reglas por fila.
El aviso del asesor de seguridad sobre `delete_my_account()` es intencionado: solo borra la cuenta de quien la llama (`auth.uid()`).

## Configuración del panel (no se puede hacer por SQL)
- Authentication → URL Configuration: Site URL `https://cultura-khaki.vercel.app` y en Redirect URLs `https://cultura-khaki.vercel.app/**`.
- Authentication → Email Templates → Magic Link: añadir `{{ .Token }}` para que el correo traiga también un código (útil en la app instalada del iPhone).
- El correo integrado de Supabase tiene un límite bajo de envíos por hora: para uso real, configurar un SMTP propio.
