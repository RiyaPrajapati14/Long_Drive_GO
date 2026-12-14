window.ldgApi = (() => {
  function getCookie(name) {
    const match = document.cookie.match(new RegExp(`(^|;\\s*)${name}=([^;]*)`));
    return match ? decodeURIComponent(match[2]) : null;
  }

  async function request(url, options = {}) {
    const method = (options.method || 'GET').toUpperCase();
    const isFormData = options.body instanceof FormData;
    const headers = { ...(options.headers || {}) };

    if (!isFormData && !headers['Content-Type'] && method !== 'GET' && method !== 'HEAD') {
      headers['Content-Type'] = 'application/json';
    }
    if (!['GET', 'HEAD', 'OPTIONS', 'TRACE'].includes(method)) {
      const csrf = getCookie('csrftoken');
      if (csrf) headers['X-CSRFToken'] = csrf;
    }

    const res = await fetch(url, {
      credentials: 'same-origin',
      ...options,
      method,
      headers,
    });

    const contentType = res.headers.get('content-type') || '';
    const data = contentType.includes('application/json') ? await res.json() : await res.text();

    if (!res.ok) {
      let msg = 'Request failed.';
      if (typeof data === 'string' && data) {
        msg = data;
      } else if (data && typeof data === 'object') {
        if (data.detail) {
          msg = data.detail;
        } else {
          const firstKey = Object.keys(data)[0];
          const val = data[firstKey];
          msg = Array.isArray(val) ? `${firstKey}: ${val[0]}` : String(val);
        }
      }
      const err = new Error(msg);
      err.status = res.status;
      err.data = data;
      throw err;
    }
    return data;
  }

  function toast(message, type = 'info') {
    let container = document.getElementById('ldg-toast-container');
    if (!container) {
      container = document.createElement('div');
      container.id = 'ldg-toast-container';
      container.className = 'fixed bottom-5 right-5 z-[100] flex flex-col gap-2 max-w-sm';
      document.body.appendChild(container);
    }
    const palette = {
      success: 'bg-emerald-700 text-white border-emerald-900',
      error: 'bg-brand-rust text-white border-brand-rust-dark',
      info: 'bg-brand-navy text-white border-brand-navy-dark',
    };
    const el = document.createElement('div');
    el.className = `px-4 py-3 rounded-lg shadow-lg border text-sm font-medium transition-opacity duration-300 ${palette[type] || palette.info}`;
    el.textContent = message;
    container.appendChild(el);
    setTimeout(() => {
      el.classList.add('opacity-0');
      setTimeout(() => el.remove(), 300);
    }, 3800);
  }

  const STATUS_CLASSES = {
    pending: 'bg-amber-100 text-amber-800 border-amber-200',
    approved: 'bg-sky-100 text-sky-800 border-sky-200',
    active: 'bg-emerald-100 text-emerald-800 border-emerald-200',
    completed: 'bg-slate-200 text-slate-800 border-slate-300',
    cancelled: 'bg-rose-100 text-rose-800 border-rose-200',
    rejected: 'bg-red-100 text-red-800 border-red-200',
    available: 'bg-emerald-100 text-emerald-800 border-emerald-200',
    rented: 'bg-sky-100 text-sky-800 border-sky-200',
    maintenance: 'bg-amber-100 text-amber-800 border-amber-200',
    inactive: 'bg-slate-200 text-slate-700 border-slate-300',
  };

  function statusBadge(status) {
    const key = String(status || '').toLowerCase();
    const cls = STATUS_CLASSES[key] || 'bg-slate-100 text-slate-700 border-slate-200';
    return `<span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border capitalize ${cls}">${escapeHtml(key)}</span>`;
  }

  function escapeHtml(value) {
    return String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function formatCurrency(val) {
    const num = Number(val || 0);
    return `₹${num.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }

  function formatDateTime(iso) {
    if (!iso) return '—';
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return iso;
    return d.toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' });
  }

  async function logout() {
    try {
      await request('/api/auth/logout', { method: 'POST' });
    } catch (_) {
      // Ignore error and redirect to home
    }
    window.location.href = '/';
  }

  return {
    request,
    toast,
    statusBadge,
    escapeHtml,
    formatCurrency,
    formatDateTime,
    logout,
  };
})();
