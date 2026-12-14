document.addEventListener('DOMContentLoaded', () => {
  const esc = window.ldgApi.escapeHtml;
  const contentEl = document.getElementById('admin-tab-content');
  let activeTab = 'overview';
  let cachedHubs = [];
  let cachedCars = [];
  let cachedUsers = [];
  const filters = {
    carsQ: '',
    carsStatus: '',
    bookingsQ: '',
    bookingsStatus: '',
    usersQ: '',
    usersRole: '',
  };

  async function syncHubDropdowns() {
    cachedHubs = await window.ldgApi.request('/api/hubs?include_inactive=true');
    const cmHub = document.getElementById('cm-hub');
    const umHub = document.getElementById('um-hub');
    cmHub.innerHTML = '';
    umHub.innerHTML = '<option value="">None</option>';
    cachedHubs.forEach((h) => {
      cmHub.appendChild(new Option(`${h.name} (${h.code})`, h.id));
      umHub.appendChild(new Option(`${h.name} (${h.code})`, h.id));
    });
  }

  async function renderActiveTab() {
    try {
      await syncHubDropdowns();
      if (activeTab === 'overview') {
        const data = await window.ldgApi.request('/api/admin/dashboard');
        const k = data.kpis;
        contentEl.innerHTML = `
          <div class="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <div class="bg-white p-5 rounded-xl border border-slate-200 shadow-sm"><p class="text-xs text-slate-500 uppercase">Total Users / Staff</p><p class="text-2xl font-extrabold text-brand-navy mt-1">${k.total_users} <span class="text-sm font-semibold text-slate-500">(${k.total_staff} staff)</span></p></div>
            <div class="bg-white p-5 rounded-xl border border-slate-200 shadow-sm"><p class="text-xs text-slate-500 uppercase">Vehicles / Hubs</p><p class="text-2xl font-extrabold text-brand-navy mt-1">${k.total_vehicles} <span class="text-sm font-semibold text-slate-500">/ ${k.total_hubs} hubs</span></p></div>
            <div class="bg-white p-5 rounded-xl border border-slate-200 shadow-sm"><p class="text-xs text-slate-500 uppercase">Bookings (Active / Done)</p><p class="text-2xl font-extrabold text-brand-gold mt-1">${k.total_bookings} <span class="text-sm font-semibold text-slate-500">(${k.active_rentals} / ${k.completed_bookings})</span></p></div>
            <div class="bg-white p-5 rounded-xl border border-slate-200 shadow-sm"><p class="text-xs text-slate-500 uppercase">Total Revenue</p><p class="text-2xl font-extrabold text-emerald-700 mt-1">${window.ldgApi.formatCurrency(k.total_revenue)}</p></div>
          </div>

          <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div class="bg-white rounded-xl border border-slate-200 shadow-sm p-6">
              <h2 class="text-base font-bold text-brand-navy mb-3">Hub Fleet &amp; Booking Breakdown</h2>
              <div class="overflow-x-auto">
                <table class="w-full text-sm text-left">
                  <thead class="text-xs uppercase text-slate-500 border-b border-slate-200"><tr><th class="py-2">Hub</th><th class="py-2">City</th><th class="py-2">Cars</th><th class="py-2">Pickups</th></tr></thead>
                  <tbody class="divide-y divide-slate-100">
                    ${data.hub_breakdown.map((h) => `<tr><td class="py-2 font-semibold text-brand-navy">${esc(h.name)}</td><td class="py-2">${esc(h.city)}</td><td class="py-2">${h.cars_count}</td><td class="py-2">${h.pickups_count}</td></tr>`).join('') || '<tr><td colspan="4" class="py-3 text-slate-500">No hubs yet.</td></tr>'}
                  </tbody>
                </table>
              </div>
            </div>

            <div class="bg-white rounded-xl border border-slate-200 shadow-sm p-6">
              <h2 class="text-base font-bold text-brand-navy mb-3">Fleet by Category</h2>
              <div class="overflow-x-auto">
                <table class="w-full text-sm text-left">
                  <thead class="text-xs uppercase text-slate-500 border-b border-slate-200"><tr><th class="py-2">Category</th><th class="py-2">Total</th><th class="py-2">Available</th></tr></thead>
                  <tbody class="divide-y divide-slate-100">
                    ${data.category_breakdown.map((c) => `<tr><td class="py-2 font-semibold capitalize text-brand-navy">${esc(c.category)}</td><td class="py-2">${c.total}</td><td class="py-2">${c.available}</td></tr>`).join('') || '<tr><td colspan="3" class="py-3 text-slate-500">No cars yet.</td></tr>'}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        `;
      } else if (activeTab === 'cars') {
        const carParams = new URLSearchParams({ include_inactive: 'true' });
        if (filters.carsQ) carParams.set('q', filters.carsQ);
        if (filters.carsStatus) carParams.set('status', filters.carsStatus);
        cachedCars = await window.ldgApi.request(`/api/cars?${carParams.toString()}`);
        contentEl.innerHTML = `
          <div class="bg-white rounded-xl border border-slate-200 shadow-sm p-4 flex flex-wrap gap-3">
            <input id="adm-cars-q" value="${esc(filters.carsQ)}" placeholder="Search make, model, reg..." class="flex-1 min-w-48 rounded-lg border border-slate-300 px-3 py-2 text-sm">
            <select id="adm-cars-st" class="rounded-lg border border-slate-300 px-3 py-2 text-sm">
              <option value="">All Statuses</option>
              <option value="available" ${filters.carsStatus === 'available' ? 'selected' : ''}>Available</option>
              <option value="rented" ${filters.carsStatus === 'rented' ? 'selected' : ''}>Rented</option>
              <option value="maintenance" ${filters.carsStatus === 'maintenance' ? 'selected' : ''}>Maintenance</option>
              <option value="inactive" ${filters.carsStatus === 'inactive' ? 'selected' : ''}>Inactive</option>
            </select>
            <button id="adm-cars-filter-btn" type="button" class="px-4 py-2 rounded-lg bg-brand-navy text-white text-xs font-semibold cursor-pointer">Filter</button>
          </div>
          <div class="bg-white rounded-xl border border-slate-200 shadow-sm overflow-x-auto">
            <table class="w-full text-sm text-left">
              <thead class="bg-slate-50 text-xs uppercase text-slate-600 border-b border-slate-200">
                <tr><th class="px-4 py-3">Vehicle</th><th class="px-4 py-3">Reg #</th><th class="px-4 py-3">Hub</th><th class="px-4 py-3">Rate</th><th class="px-4 py-3">Status</th><th class="px-4 py-3 text-right">Actions</th></tr>
              </thead>
              <tbody class="divide-y divide-slate-100">
                ${cachedCars.map((c) => `
                  <tr>
                    <td class="px-4 py-3 font-semibold text-brand-navy">${esc(c.year)} ${esc(c.make)} ${esc(c.model)}</td>
                    <td class="px-4 py-3">${esc(c.registration_number)}</td>
                    <td class="px-4 py-3">${esc(c.hub_name)}</td>
                    <td class="px-4 py-3">${window.ldgApi.formatCurrency(c.daily_rate)}</td>
                    <td class="px-4 py-3">${window.ldgApi.statusBadge(c.status)}</td>
                    <td class="px-4 py-3 text-right space-x-2">
                      <button type="button" onclick="window.openCarModal(${c.id})" class="text-xs font-semibold text-brand-navy hover:underline cursor-pointer">Edit</button>
                      <button type="button" onclick="window.deleteCar(${c.id})" class="text-xs font-semibold text-brand-rust hover:underline cursor-pointer">Remove</button>
                    </td>
                  </tr>
                `).join('') || '<tr><td colspan="6" class="p-6 text-center text-slate-500">No vehicles found.</td></tr>'}
              </tbody>
            </table>
          </div>
        `;
        document.getElementById('adm-cars-filter-btn').addEventListener('click', () => {
          filters.carsQ = document.getElementById('adm-cars-q').value.trim();
          filters.carsStatus = document.getElementById('adm-cars-st').value;
          renderActiveTab();
        });
      } else if (activeTab === 'hubs') {
        contentEl.innerHTML = `
          <div class="bg-white rounded-xl border border-slate-200 shadow-sm overflow-x-auto">
            <table class="w-full text-sm text-left">
              <thead class="bg-slate-50 text-xs uppercase text-slate-600 border-b border-slate-200">
                <tr><th class="px-4 py-3">Code</th><th class="px-4 py-3">Name</th><th class="px-4 py-3">City / State</th><th class="px-4 py-3">Fleet</th><th class="px-4 py-3">Status</th><th class="px-4 py-3 text-right">Actions</th></tr>
              </thead>
              <tbody class="divide-y divide-slate-100">
                ${cachedHubs.map((h) => `
                  <tr>
                    <td class="px-4 py-3 font-semibold text-brand-gold">${esc(h.code)}</td>
                    <td class="px-4 py-3 font-semibold text-brand-navy">${esc(h.name)}</td>
                    <td class="px-4 py-3">${esc(h.city)}, ${esc(h.state)}</td>
                    <td class="px-4 py-3">${h.active_cars_count} / ${h.total_cars_count}</td>
                    <td class="px-4 py-3">${window.ldgApi.statusBadge(h.is_active ? 'available' : 'inactive')}</td>
                    <td class="px-4 py-3 text-right space-x-2">
                      <button type="button" onclick="window.openHubModal(${h.id})" class="text-xs font-semibold text-brand-navy hover:underline cursor-pointer">Edit</button>
                      <button type="button" onclick="window.deleteHub(${h.id})" class="text-xs font-semibold text-brand-rust hover:underline cursor-pointer">Remove</button>
                    </td>
                  </tr>
                `).join('') || '<tr><td colspan="6" class="p-6 text-center text-slate-500">No hubs found.</td></tr>'}
              </tbody>
            </table>
          </div>
        `;
      } else if (activeTab === 'bookings') {
        const bParams = new URLSearchParams();
        if (filters.bookingsQ) bParams.set('q', filters.bookingsQ);
        if (filters.bookingsStatus) bParams.set('status', filters.bookingsStatus);
        const bookings = await window.ldgApi.request(`/api/bookings?${bParams.toString()}`);
        contentEl.innerHTML = `
          <div class="bg-white rounded-xl border border-slate-200 shadow-sm p-4 flex flex-wrap gap-3">
            <input id="adm-bookings-q" value="${esc(filters.bookingsQ)}" placeholder="Search ref, customer, vehicle..." class="flex-1 min-w-48 rounded-lg border border-slate-300 px-3 py-2 text-sm">
            <select id="adm-bookings-st" class="rounded-lg border border-slate-300 px-3 py-2 text-sm">
              <option value="">All Statuses</option>
              <option value="pending" ${filters.bookingsStatus === 'pending' ? 'selected' : ''}>Pending</option>
              <option value="approved" ${filters.bookingsStatus === 'approved' ? 'selected' : ''}>Approved</option>
              <option value="active" ${filters.bookingsStatus === 'active' ? 'selected' : ''}>Active</option>
              <option value="completed" ${filters.bookingsStatus === 'completed' ? 'selected' : ''}>Completed</option>
              <option value="cancelled" ${filters.bookingsStatus === 'cancelled' ? 'selected' : ''}>Cancelled</option>
              <option value="rejected" ${filters.bookingsStatus === 'rejected' ? 'selected' : ''}>Rejected</option>
            </select>
            <button id="adm-bookings-filter-btn" type="button" class="px-4 py-2 rounded-lg bg-brand-navy text-white text-xs font-semibold cursor-pointer">Filter</button>
          </div>
          <div class="bg-white rounded-xl border border-slate-200 shadow-sm overflow-x-auto">
            <table class="w-full text-sm text-left">
              <thead class="bg-slate-50 text-xs uppercase text-slate-600 border-b border-slate-200">
                <tr><th class="px-4 py-3">Ref</th><th class="px-4 py-3">Customer</th><th class="px-4 py-3">Vehicle</th><th class="px-4 py-3">Dates</th><th class="px-4 py-3">Total</th><th class="px-4 py-3">Status</th><th class="px-4 py-3 text-right">Actions</th></tr>
              </thead>
              <tbody class="divide-y divide-slate-100">
                ${bookings.map((b) => `
                  <tr>
                    <td class="px-4 py-3 font-bold text-brand-navy">${esc(b.booking_reference)}</td>
                    <td class="px-4 py-3">${esc(b.customer_name)}</td>
                    <td class="px-4 py-3">${esc(b.car_label)}</td>
                    <td class="px-4 py-3 text-xs">${window.ldgApi.formatDateTime(b.pickup_datetime)}<br>&rarr; ${window.ldgApi.formatDateTime(b.return_datetime)}</td>
                    <td class="px-4 py-3 font-semibold">${window.ldgApi.formatCurrency(b.total_price)}</td>
                    <td class="px-4 py-3">${window.ldgApi.statusBadge(b.status)}</td>
                    <td class="px-4 py-3 text-right space-x-2">
                      ${b.status === 'pending' ? `
                        <button type="button" onclick="window.adminBookingAction(${b.id}, 'approve')" class="text-xs font-semibold text-emerald-700 hover:underline cursor-pointer">Approve</button>
                        <button type="button" onclick="window.adminBookingAction(${b.id}, 'reject')" class="text-xs font-semibold text-brand-rust hover:underline cursor-pointer">Reject</button>
                      ` : ''}
                      ${['pending', 'approved'].includes(b.status) ? `
                        <button type="button" onclick="window.adminBookingAction(${b.id}, 'cancel')" class="text-xs font-semibold text-slate-600 hover:underline cursor-pointer">Cancel</button>
                      ` : ''}
                    </td>
                  </tr>
                `).join('') || '<tr><td colspan="7" class="p-6 text-center text-slate-500">No bookings found.</td></tr>'}
              </tbody>
            </table>
          </div>
        `;
        document.getElementById('adm-bookings-filter-btn').addEventListener('click', () => {
          filters.bookingsQ = document.getElementById('adm-bookings-q').value.trim();
          filters.bookingsStatus = document.getElementById('adm-bookings-st').value;
          renderActiveTab();
        });
      } else if (activeTab === 'handovers') {
        const handovers = await window.ldgApi.request('/api/handovers');
        contentEl.innerHTML = `
          <div class="bg-white rounded-xl border border-slate-200 shadow-sm overflow-x-auto">
            <table class="w-full text-sm text-left">
              <thead class="bg-slate-50 text-xs uppercase text-slate-600 border-b border-slate-200">
                <tr><th class="px-4 py-3">Booking</th><th class="px-4 py-3">Type</th><th class="px-4 py-3">Vehicle</th><th class="px-4 py-3">Staff</th><th class="px-4 py-3">Mileage / Fuel</th><th class="px-4 py-3">Charges</th></tr>
              </thead>
              <tbody class="divide-y divide-slate-100">
                ${handovers.map((h) => `
                  <tr>
                    <td class="px-4 py-3 font-bold text-brand-navy">${esc(h.booking_reference)}</td>
                    <td class="px-4 py-3 capitalize font-semibold">${esc(h.handover_type)}</td>
                    <td class="px-4 py-3">${esc(h.car_label)}</td>
                    <td class="px-4 py-3">${esc(h.staff_username)}</td>
                    <td class="px-4 py-3">${h.mileage} km &bull; ${h.fuel_level}%</td>
                    <td class="px-4 py-3">${window.ldgApi.formatCurrency(h.additional_charges)}</td>
                  </tr>
                `).join('') || '<tr><td colspan="6" class="p-6 text-center text-slate-500">No handovers recorded yet.</td></tr>'}
              </tbody>
            </table>
          </div>
        `;
      } else if (activeTab === 'users') {
        const uParams = new URLSearchParams();
        if (filters.usersQ) uParams.set('q', filters.usersQ);
        if (filters.usersRole) uParams.set('role', filters.usersRole);
        cachedUsers = await window.ldgApi.request(`/api/admin/users?${uParams.toString()}`);
        contentEl.innerHTML = `
          <div class="bg-white rounded-xl border border-slate-200 shadow-sm p-4 flex flex-wrap gap-3">
            <input id="adm-users-q" value="${esc(filters.usersQ)}" placeholder="Search username, email, name..." class="flex-1 min-w-48 rounded-lg border border-slate-300 px-3 py-2 text-sm">
            <select id="adm-users-role" class="rounded-lg border border-slate-300 px-3 py-2 text-sm">
              <option value="">All Roles</option>
              <option value="customer" ${filters.usersRole === 'customer' ? 'selected' : ''}>Customer</option>
              <option value="staff" ${filters.usersRole === 'staff' ? 'selected' : ''}>Staff</option>
              <option value="admin" ${filters.usersRole === 'admin' ? 'selected' : ''}>Admin</option>
            </select>
            <button id="adm-users-filter-btn" type="button" class="px-4 py-2 rounded-lg bg-brand-navy text-white text-xs font-semibold cursor-pointer">Filter</button>
          </div>
          <div class="bg-white rounded-xl border border-slate-200 shadow-sm overflow-x-auto">
            <table class="w-full text-sm text-left">
              <thead class="bg-slate-50 text-xs uppercase text-slate-600 border-b border-slate-200">
                <tr><th class="px-4 py-3">Username</th><th class="px-4 py-3">Email</th><th class="px-4 py-3">Role</th><th class="px-4 py-3">Hub</th><th class="px-4 py-3">Status</th><th class="px-4 py-3 text-right">Actions</th></tr>
              </thead>
              <tbody class="divide-y divide-slate-100">
                ${cachedUsers.map((u) => `
                  <tr>
                    <td class="px-4 py-3 font-bold text-brand-navy">${esc(u.username)}</td>
                    <td class="px-4 py-3">${esc(u.email)}</td>
                    <td class="px-4 py-3 capitalize font-semibold">${esc(u.role)}</td>
                    <td class="px-4 py-3">${esc(u.assigned_hub_name || '—')}</td>
                    <td class="px-4 py-3">${window.ldgApi.statusBadge(u.is_active ? 'active' : 'inactive')}</td>
                    <td class="px-4 py-3 text-right space-x-2">
                      <button type="button" onclick="window.openUserModal(${u.id})" class="text-xs font-semibold text-brand-navy hover:underline cursor-pointer">Edit</button>
                      <button type="button" onclick="window.deactivateUser(${u.id})" class="text-xs font-semibold text-brand-rust hover:underline cursor-pointer">Deactivate</button>
                    </td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        `;
        document.getElementById('adm-users-filter-btn').addEventListener('click', () => {
          filters.usersQ = document.getElementById('adm-users-q').value.trim();
          filters.usersRole = document.getElementById('adm-users-role').value;
          renderActiveTab();
        });
      } else if (activeTab === 'settings') {
        const s = await window.ldgApi.request('/api/admin/settings');
        contentEl.innerHTML = `
          <form id="admin-settings-form" class="bg-white rounded-xl border border-slate-200 shadow-sm p-6 max-w-2xl space-y-4 text-sm">
            <h2 class="text-lg font-bold text-brand-navy">Platform System Settings</h2>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div><label class="block text-xs font-semibold uppercase text-slate-600 mb-1">Company Name</label><input id="set-company" value="${esc(s.company_name)}" required class="w-full rounded-lg border border-slate-300 px-3 py-2"></div>
              <div><label class="block text-xs font-semibold uppercase text-slate-600 mb-1">Currency Symbol</label><input id="set-currency" value="${esc(s.currency_symbol)}" required class="w-full rounded-lg border border-slate-300 px-3 py-2"></div>
            </div>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div><label class="block text-xs font-semibold uppercase text-slate-600 mb-1">Support Email</label><input id="set-email" type="email" value="${esc(s.support_email)}" required class="w-full rounded-lg border border-slate-300 px-3 py-2"></div>
              <div><label class="block text-xs font-semibold uppercase text-slate-600 mb-1">Support Phone</label><input id="set-phone" value="${esc(s.support_phone)}" required class="w-full rounded-lg border border-slate-300 px-3 py-2"></div>
            </div>
            <div><label class="block text-xs font-semibold uppercase text-slate-600 mb-1">Cancellation Cutoff (Hours Before Pickup)</label><input id="set-cutoff" type="number" min="0" value="${s.cancellation_cutoff_hours}" required class="w-full rounded-lg border border-slate-300 px-3 py-2"></div>
            <label class="flex items-center gap-2 text-xs font-semibold text-slate-700"><input id="set-maint" type="checkbox" ${s.maintenance_mode ? 'checked' : ''}> Enable Maintenance Mode</label>
            <button type="submit" class="px-5 py-2.5 rounded-lg bg-brand-navy hover:bg-brand-navy-dark text-white font-semibold cursor-pointer">Save Settings</button>
          </form>
        `;
        document.getElementById('admin-settings-form').addEventListener('submit', async (ev) => {
          ev.preventDefault();
          try {
            await window.ldgApi.request('/api/admin/settings', {
              method: 'PATCH',
              body: JSON.stringify({
                company_name: document.getElementById('set-company').value,
                currency_symbol: document.getElementById('set-currency').value,
                support_email: document.getElementById('set-email').value,
                support_phone: document.getElementById('set-phone').value,
                cancellation_cutoff_hours: Number(document.getElementById('set-cutoff').value),
                maintenance_mode: document.getElementById('set-maint').checked,
              }),
            });
            window.ldgApi.toast('System settings updated.', 'success');
          } catch (err) {
            window.ldgApi.toast(err.message, 'error');
          }
        });
      }
    } catch (err) {
      contentEl.innerHTML = `<p class="text-sm text-brand-rust">${esc(err.message)}</p>`;
    }
  }

  document.querySelectorAll('.admin-tab-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      activeTab = btn.dataset.adminTab;
      document.querySelectorAll('.admin-tab-btn').forEach((b) => {
        b.className = b === btn
          ? 'admin-tab-btn w-full text-left px-3 py-2 rounded-lg bg-brand-navy text-white cursor-pointer'
          : 'admin-tab-btn w-full text-left px-3 py-2 rounded-lg text-slate-700 hover:bg-slate-100 cursor-pointer';
      });
      renderActiveTab();
    });
  });

  window.openCarModal = async (carId = null) => {
    await syncHubDropdowns();
    document.getElementById('car-form').reset();
    document.getElementById('cm-id').value = carId || '';
    document.getElementById('cm-title').textContent = carId ? 'Edit Vehicle' : 'Add Vehicle';
    if (carId) {
      const c = cachedCars.find((x) => x.id === carId);
      if (c) {
        document.getElementById('cm-make').value = c.make;
        document.getElementById('cm-model').value = c.model;
        document.getElementById('cm-year').value = c.year;
        document.getElementById('cm-reg').value = c.registration_number;
        document.getElementById('cm-vin').value = c.vin || '';
        document.getElementById('cm-hub').value = c.hub;
        document.getElementById('cm-category').value = c.category;
        document.getElementById('cm-transmission').value = c.transmission;
        document.getElementById('cm-fuel').value = c.fuel_type;
        document.getElementById('cm-status').value = c.status;
        document.getElementById('cm-seats').value = c.seating_capacity;
        document.getElementById('cm-mileage').value = c.mileage;
        document.getElementById('cm-rate').value = c.daily_rate;
        document.getElementById('cm-deposit').value = c.security_deposit;
        document.getElementById('cm-desc').value = c.description || '';
        document.getElementById('cm-specs').value = JSON.stringify(c.specifications || {});
      }
    }
    document.getElementById('car-modal').classList.remove('hidden');
  };

  document.getElementById('car-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = document.getElementById('cm-id').value;
    const fd = new FormData();
    fd.append('make', document.getElementById('cm-make').value);
    fd.append('model', document.getElementById('cm-model').value);
    fd.append('year', document.getElementById('cm-year').value);
    fd.append('registration_number', document.getElementById('cm-reg').value);
    fd.append('vin', document.getElementById('cm-vin').value);
    fd.append('hub', document.getElementById('cm-hub').value);
    fd.append('category', document.getElementById('cm-category').value);
    fd.append('transmission', document.getElementById('cm-transmission').value);
    fd.append('fuel_type', document.getElementById('cm-fuel').value);
    fd.append('status', document.getElementById('cm-status').value);
    fd.append('seating_capacity', document.getElementById('cm-seats').value);
    fd.append('mileage', document.getElementById('cm-mileage').value);
    fd.append('daily_rate', document.getElementById('cm-rate').value);
    fd.append('security_deposit', document.getElementById('cm-deposit').value || '0.00');
    fd.append('description', document.getElementById('cm-desc').value);
    fd.append('specifications', document.getElementById('cm-specs').value || '{}');
    const img = document.getElementById('cm-image').files[0];
    if (img) fd.append('image', img);

    try {
      await window.ldgApi.request(id ? `/api/cars/${id}` : '/api/cars', {
        method: id ? 'PATCH' : 'POST',
        body: fd,
      });
      window.ldgApi.toast('Vehicle saved.', 'success');
      document.getElementById('car-modal').classList.add('hidden');
      renderActiveTab();
    } catch (err) {
      window.ldgApi.toast(err.message, 'error');
    }
  });

  window.deleteCar = async (id) => {
    if (!window.confirm('Remove or deactivate this vehicle?')) return;
    try {
      const res = await window.ldgApi.request(`/api/cars/${id}`, { method: 'DELETE' });
      window.ldgApi.toast(res.message, 'info');
      renderActiveTab();
    } catch (err) {
      window.ldgApi.toast(err.message, 'error');
    }
  };

  window.openHubModal = (hubId = null) => {
    document.getElementById('hub-form').reset();
    document.getElementById('hubm-id').value = hubId || '';
    document.getElementById('hubm-title').textContent = hubId ? 'Edit Hub' : 'Add Rental Hub';
    document.getElementById('hubm-active').checked = true;
    if (hubId) {
      const h = cachedHubs.find((x) => x.id === hubId);
      if (h) {
        document.getElementById('hubm-name').value = h.name;
        document.getElementById('hubm-code').value = h.code;
        document.getElementById('hubm-addr1').value = h.address_line1;
        document.getElementById('hubm-city').value = h.city;
        document.getElementById('hubm-state').value = h.state;
        document.getElementById('hubm-postal').value = h.postal_code;
        document.getElementById('hubm-phone').value = h.phone_number;
        document.getElementById('hubm-email').value = h.email || '';
        document.getElementById('hubm-active').checked = h.is_active;
      }
    }
    document.getElementById('hub-modal').classList.remove('hidden');
  };

  document.getElementById('hub-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = document.getElementById('hubm-id').value;
    try {
      await window.ldgApi.request(id ? `/api/hubs/${id}` : '/api/hubs', {
        method: id ? 'PATCH' : 'POST',
        body: JSON.stringify({
          name: document.getElementById('hubm-name').value,
          code: document.getElementById('hubm-code').value,
          address_line1: document.getElementById('hubm-addr1').value,
          city: document.getElementById('hubm-city').value,
          state: document.getElementById('hubm-state').value,
          postal_code: document.getElementById('hubm-postal').value,
          phone_number: document.getElementById('hubm-phone').value,
          email: document.getElementById('hubm-email').value,
          is_active: document.getElementById('hubm-active').checked,
        }),
      });
      window.ldgApi.toast('Hub saved.', 'success');
      document.getElementById('hub-modal').classList.add('hidden');
      renderActiveTab();
    } catch (err) {
      window.ldgApi.toast(err.message, 'error');
    }
  });

  window.deleteHub = async (id) => {
    if (!window.confirm('Remove or deactivate this hub?')) return;
    try {
      const res = await window.ldgApi.request(`/api/hubs/${id}`, { method: 'DELETE' });
      window.ldgApi.toast(res.message, 'info');
      renderActiveTab();
    } catch (err) {
      window.ldgApi.toast(err.message, 'error');
    }
  };

  window.openUserModal = async (userId = null) => {
    await syncHubDropdowns();
    document.getElementById('user-form').reset();
    document.getElementById('um-id').value = userId || '';
    document.getElementById('um-title').textContent = userId ? 'Edit User' : 'Add User / Staff';
    document.getElementById('um-active').checked = true;
    if (userId) {
      const u = cachedUsers.find((x) => x.id === userId);
      if (u) {
        document.getElementById('um-first').value = u.first_name || '';
        document.getElementById('um-last').value = u.last_name || '';
        document.getElementById('um-username').value = u.username;
        document.getElementById('um-email').value = u.email;
        document.getElementById('um-role').value = u.role;
        document.getElementById('um-hub').value = u.assigned_hub || '';
        document.getElementById('um-phone').value = u.phone_number || '';
        document.getElementById('um-active').checked = u.is_active;
      }
    }
    document.getElementById('user-modal').classList.remove('hidden');
  };

  document.getElementById('user-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = document.getElementById('um-id').value;
    const payload = {
      first_name: document.getElementById('um-first').value,
      last_name: document.getElementById('um-last').value,
      username: document.getElementById('um-username').value,
      email: document.getElementById('um-email').value,
      role: document.getElementById('um-role').value,
      assigned_hub: document.getElementById('um-hub').value || null,
      phone_number: document.getElementById('um-phone').value,
      is_active: document.getElementById('um-active').checked,
    };
    const pw = document.getElementById('um-password').value;
    if (pw) payload.password = pw;

    try {
      await window.ldgApi.request(id ? `/api/admin/users/${id}` : '/api/admin/users', {
        method: id ? 'PATCH' : 'POST',
        body: JSON.stringify(payload),
      });
      window.ldgApi.toast('Account saved.', 'success');
      document.getElementById('user-modal').classList.add('hidden');
      renderActiveTab();
    } catch (err) {
      window.ldgApi.toast(err.message, 'error');
    }
  });

  window.deactivateUser = async (id) => {
    if (!window.confirm('Deactivate this account?')) return;
    try {
      const res = await window.ldgApi.request(`/api/admin/users/${id}`, { method: 'DELETE' });
      window.ldgApi.toast(res.message, 'info');
      renderActiveTab();
    } catch (err) {
      window.ldgApi.toast(err.message, 'error');
    }
  };

  window.adminBookingAction = async (id, action) => {
    try {
      const body = action === 'approve'
        ? undefined
        : JSON.stringify({ reason: window.prompt(`Reason for ${action}:`) || `Booking ${action}ed by admin.` });
      await window.ldgApi.request(`/api/bookings/${id}/${action}`, {
        method: 'POST',
        ...(body ? { body } : {}),
      });
      window.ldgApi.toast(`Booking ${action}ed.`, 'success');
      renderActiveTab();
    } catch (err) {
      window.ldgApi.toast(err.message, 'error');
    }
  };

  renderActiveTab();
});
