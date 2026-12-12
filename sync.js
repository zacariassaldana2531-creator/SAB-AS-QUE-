/* Lumbrario — Cuentas y sincronización (Supabase), sin librerías externas.
 * La cuenta es OPCIONAL y gratuita: sin ella todo sigue funcionando en el dispositivo como siempre.
 * Con ella, el progreso (guardados, leídos, quiz, racha y cursos) se copia en la nube para usarlo en varios dispositivos.
 * Datos que se guardan: el correo (Supabase Auth), un nombre visible opcional y el progreso. Nada más.
 * La clave publicable es pública por diseño: la seguridad la dan las reglas por fila (RLS) de la base de datos,
 * que solo dejan a cada persona leer y cambiar lo suyo (probado en supabase/tests/rls.sql).
 */
(() => {
  const URL_ = 'https://uawvsledxqzbpimcycks.supabase.co';
  const KEY = 'sb_publishable_ZX5Aj1G9VjX9HKkqq2z8sQ_M1cfdkPb';
  const SK = 'sq.auth.v1';
  const read = () => { try { return JSON.parse(localStorage.getItem(SK)) || null; } catch (_) { return null; } };
  const write = s => { try { s ? localStorage.setItem(SK, JSON.stringify(s)) : localStorage.removeItem(SK); } catch (_) {} };
  let sess = read(), listeners = [], lastSync = null, lastError = null, timer = null, pending = null;
  const emit = () => listeners.forEach(f => { try { f(); } catch (_) {} });

  const fromTokens = t => ({ access_token: t.access_token, refresh_token: t.refresh_token, expires_at: Math.floor(Date.now() / 1000) + (+t.expires_in || 3600), user: t.user ? { id: t.user.id, email: t.user.email } : null });

  async function api(path, { method = 'GET', body, auth = true, headers = {} } = {}) {
    const h = { apikey: KEY, 'Content-Type': 'application/json', ...headers };
    if (auth) { const t = await token(); if (!t) throw new Error('Sin sesión'); h.Authorization = 'Bearer ' + t; }
    const r = await fetch(URL_ + path, { method, headers: h, body: body === undefined ? undefined : JSON.stringify(body) });
    const txt = await r.text(); let j = null; try { j = txt ? JSON.parse(txt) : null; } catch (_) {}
    if (!r.ok) { const e = new Error((j && (j.msg || j.message || j.error_description || j.error)) || ('Error ' + r.status)); e.status = r.status; throw e; }
    return j;
  }

  async function token() {
    if (!sess) return null;
    if (sess.expires_at - 60 > Date.now() / 1000) return sess.access_token;
    try {
      const t = await api('/auth/v1/token?grant_type=refresh_token', { method: 'POST', auth: false, body: { refresh_token: sess.refresh_token } });
      sess = fromTokens(t); write(sess); return sess.access_token;
    } catch (e) {
      if (e.status === 400 || e.status === 401) { sess = null; write(null); emit(); }
      return null;
    }
  }

  /* Vuelta desde el enlace del correo: los tokens llegan en el fragmento (#access_token=…). Se procesan antes
     de que arranque el enrutador de la app y se sustituye la dirección por #/perfil. */
  let landing = null;
  (function handleRedirect() {
    const h = location.hash.replace(/^#/, '');
    if (!/(^|&)(access_token|error_description)=/.test(h)) return;
    const p = new URLSearchParams(h);
    if (p.get('access_token')) {
      sess = fromTokens({ access_token: p.get('access_token'), refresh_token: p.get('refresh_token'), expires_in: p.get('expires_in') });
      write(sess); landing = { ok: true };
    } else landing = { ok: false, msg: p.get('error_description') || 'El enlace no es válido o ya caducó' };
    history.replaceState(null, '', location.pathname + location.search + '#/perfil');
  })();

  async function ensureUser() {
    if (sess && !sess.user) {
      const u = await api('/auth/v1/user'); sess.user = { id: u.id, email: u.email }; write(sess);
    }
    return sess && sess.user;
  }

  const S = {
    configured: true,
    landing: () => { const l = landing; landing = null; return l; },
    session: () => sess,
    user: () => sess && sess.user,
    lastSync: () => lastSync,
    lastError: () => lastError,
    onChange: f => listeners.push(f),
    /* Envía un correo con un enlace (y un código de 6 cifras si la plantilla lo incluye) */
    async sendLink(email) {
      const redirect = location.origin + '/';
      await api('/auth/v1/otp?redirect_to=' + encodeURIComponent(redirect), { method: 'POST', auth: false, body: { email, create_user: true } });
    },
    async verifyCode(email, code) {
      const t = await api('/auth/v1/verify', { method: 'POST', auth: false, body: { type: 'email', email, token: String(code).trim() } });
      sess = fromTokens(t); write(sess); emit(); return sess.user;
    },
    async signOut() {
      try { await api('/auth/v1/logout', { method: 'POST' }); } catch (_) {}
      sess = null; write(null); lastSync = null; emit();
    },
    async deleteAccount() {
      await api('/rest/v1/rpc/delete_my_account', { method: 'POST', body: {} });
      sess = null; write(null); lastSync = null; emit();
    },
    async pull() {
      const u = await ensureUser(); if (!u) return null;
      const rows = await api('/rest/v1/user_state?select=data,updated_at&user_id=eq.' + u.id);
      return rows && rows[0] ? rows[0].data : null;
    },
    async push(data) {
      const u = await ensureUser(); if (!u) return;
      await api('/rest/v1/user_state?on_conflict=user_id', { method: 'POST', headers: { Prefer: 'resolution=merge-duplicates,return=minimal' }, body: { user_id: u.id, data } });
      lastSync = Date.now(); lastError = null; emit();
    },
    async pushCourses(rows) {
      const u = await ensureUser(); if (!u || !rows.length) return;
      await api('/rest/v1/course_progress?on_conflict=user_id,course_id', { method: 'POST', headers: { Prefer: 'resolution=merge-duplicates,return=minimal' }, body: rows.map(r => ({ ...r, user_id: u.id })) });
    },
    async setName(name) {
      const u = await ensureUser(); if (!u) return;
      await api('/rest/v1/profiles?id=eq.' + u.id, { method: 'PATCH', headers: { Prefer: 'return=minimal' }, body: { display_name: String(name || '').slice(0, 30) || null } });
    },
    /* Envío diferido: agrupa cambios seguidos en una sola petición */
    schedule(getData, getCourses) {
      if (!sess) return;
      pending = [getData, getCourses];
      clearTimeout(timer);
      timer = setTimeout(() => S.flush(), 3000);
    },
    async flush() {
      if (!pending || !sess) return;
      const [gd, gc] = pending; pending = null;
      try { await S.push(gd()); if (gc) await S.pushCourses(gc()); }
      catch (e) { lastError = e.message; emit(); }
    }
  };
  window.addEventListener('pagehide', () => { if (pending) S.flush(); });
  window.SQ_SYNC = S;
})();
