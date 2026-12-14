document.addEventListener('DOMContentLoaded', async () => {
  const esc = window.ldgApi.escapeHtml;
  const tabContent = document.getElementById('staff-tab-content');
  const hubSelect = document.getElementById('staff-hub-filter');
  let activeTab = 'pickups';
  let dashboardData = null;

  try {
    const hubs = await window.ldgApi.request('/api/hubs');
    hubs.forEach((h) => {
      hubSelect.appendChild(new Option(`${h.name} (${h.city})`, h.id));
    });
  } catch (_) {}

  async function loadDashboard() {
    const hub = hubSelect.value;
    const url = hub ? `/api/staff/dashboard?hub=${encodeURIComponent(hub)}` : '/api/staff/dashboard';
    try {
      dashboardData = await window.ldgApi.request(url);
      document.getElementById('staff-hub-subtitle').textContent = `Scope: ${dashboardData.assigned_hub}`;
      document.getElementById('sc-pending').textContent = dashboardData.counts.pending_verification;
      document.getElementById('sc-pickups').textContent = dashboardData.counts.upcoming_pickups;
      document.getElementById('sc-active').textContent = dashboardData.counts.active_rentals;
      document.getElementById('sc-handovers').textContent = dashboardData.counts.total_handovers_today;
      renderTab();
    } catch (err) {
      tabContent.innerHTML = `<p class="text-sm text-brand-rust">${esc(err.message)}</p>`;
    }
  }

  function renderBookingCards(list, actionType) {
    if (!list.length) {
      return '<div class="bg-white rounded-xl p-8 text-center border border-slate-200 text-sm text-slate-500">No items in this queue.</div>';
    }
    return list.map((b) => `
      <div class="bg-white rounded-xl border border-slate-200 shadow-sm p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div class="space-y-1">
          <div class="flex items-center gap-2">
            <span class="font-bold text-brand-navy">${esc(b.booking_reference)}</span>
            ${window.ldgApi.statusBadge(b.status)}
          </div>
          <p class="font-semibold text-slate-800">${esc(b.car_label)} (${esc(b.car_registration)})</p>
          <p class="text-xs text-slate-600">
            Customer: <strong>${esc(b.customer_name)}</strong> (${esc(b.customer_email)}${b.customer_phone ? ', ' + esc(b.customer_phone) : ''})<br>
            Pickup: ${esc(b.pickup_hub_name)} @ ${window.ldgApi.formatDateTime(b.pickup_datetime)}<br>
            Return: ${esc(b.dropoff_hub_name)} @ ${window.ldgApi.formatDateTime(b.return_datetime)}
          </p>
        </div>
        <div class="flex flex-wrap gap-2">
          ${actionType === 'pickup' ? `
            <button type="button" onclick="window.openHandoverModal(${b.id}, 'pickup')" class="px-4 py-2 rounded-lg bg-brand-navy hover:bg-brand-navy-dark text-white text-xs font-semibold cursor-pointer">
              Confirm Pickup
            </button>
          ` : ''}
          ${actionType === 'return' ? `
            <button type="button" onclick="window.openHandoverModal(${b.id}, 'return')" class="px-4 py-2 rounded-lg bg-brand-rust hover:bg-brand-rust-dark text-white text-xs font-semibold cursor-pointer">
              Record Return
            </button>
          ` : ''}
          ${actionType === 'verify' ? `
            <button type="button" onclick="window.staffReviewBooking(${b.id}, true)" class="px-3.5 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-semibold cursor-pointer">Approve</button>
            <button type="button" onclick="window.staffReviewBooking(${b.id}, false)" class="px-3.5 py-2 rounded-lg bg-brand-rust hover:bg-brand-rust-dark text-white text-xs font-semibold cursor-pointer">Reject</button>
          ` : ''}
        </div>
      </div>
    `).join('');
  }

  function renderTab() {
    if (!dashboardData) return;
    if (activeTab === 'pickups') {
      tabContent.innerHTML = renderBookingCards(dashboardData.upcoming_pickups, 'pickup');
    } else if (activeTab === 'returns') {
      tabContent.innerHTML = renderBookingCards(dashboardData.active_rentals, 'return');
    } else if (activeTab === 'verify') {
      tabContent.innerHTML = renderBookingCards(dashboardData.pending_verification, 'verify');
    } else {
      const list = dashboardData.recent_handovers;
      tabContent.innerHTML = list.length
        ? list.map((h) => `
            <div class="bg-white rounded-xl border border-slate-200 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <p class="font-bold text-brand-navy capitalize">${esc(h.booking_reference)} &bull; ${esc(h.handover_type)}</p>
                <p class="text-xs text-slate-600">${esc(h.car_label)} (${esc(h.car_registration)}) &bull; Staff: ${esc(h.staff_username)}</p>
                <p class="text-xs text-slate-600 mt-1">Mileage: ${h.mileage} km &bull; Fuel: ${h.fuel_level}% &bull; ${esc(h.vehicle_condition)}</p>
                ${h.damages_reported ? `<p class="text-xs text-brand-rust">Damages: ${esc(h.damages_reported)}</p>` : ''}
              </div>
              <div class="text-right text-xs">
                <p class="text-slate-500">${window.ldgApi.formatDateTime(h.handover_datetime)}</p>
                ${Number(h.additional_charges) > 0 ? `<p class="font-bold text-brand-rust mt-1">Charges: ${window.ldgApi.formatCurrency(h.additional_charges)}</p>` : ''}
              </div>
            </div>
          `).join('')
        : '<div class="bg-white rounded-xl p-8 text-center border border-slate-200 text-sm text-slate-500">No handover records yet.</div>';
    }
  }

  document.querySelectorAll('.staff-tab-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      activeTab = btn.dataset.staffTab;
      document.querySelectorAll('.staff-tab-btn').forEach((b) => {
        b.className = b === btn
          ? 'staff-tab-btn w-full text-left px-3 py-2 rounded-lg bg-brand-navy text-white cursor-pointer'
          : 'staff-tab-btn w-full text-left px-3 py-2 rounded-lg text-slate-700 hover:bg-slate-100 cursor-pointer';
      });
      renderTab();
    });
  });

  window.openHandoverModal = (bookingId, type) => {
    const pool = type === 'pickup' ? dashboardData.upcoming_pickups : dashboardData.active_rentals;
    const b = pool.find((item) => item.id === bookingId);
    if (!b) return;
    document.getElementById('hm-booking-id').value = bookingId;
    document.getElementById('hm-type').value = type;
    document.getElementById('hm-title').textContent = type === 'pickup' ? 'Confirm Vehicle Pickup' : 'Record Vehicle Return';
    document.getElementById('hm-summary').textContent = `${b.booking_reference} | ${b.car_label} (${b.car_registration}) | Customer: ${b.customer_name}`;
    document.getElementById('hm-return-fields').classList.toggle('hidden', type !== 'return');
    document.getElementById('handover-form').reset();
    document.getElementById('hm-booking-id').value = bookingId;
    document.getElementById('hm-type').value = type;
    document.getElementById('hm-mileage').value = b.car_mileage || 0;
    document.getElementById('hm-fuel').value = '100';
    document.getElementById('hm-charges').value = '0.00';
    document.getElementById('handover-modal').classList.remove('hidden');
  };

  window.staffReviewBooking = async (id, approve) => {
    try {
      if (approve) {
        await window.ldgApi.request(`/api/bookings/${id}/approve`, { method: 'POST' });
        window.ldgApi.toast('Booking approved.', 'success');
      } else {
        const reason = window.prompt('Rejection reason:') || 'Rejected by staff.';
        await window.ldgApi.request(`/api/bookings/${id}/reject`, {
          method: 'POST',
          body: JSON.stringify({ reason }),
        });
        window.ldgApi.toast('Booking rejected.', 'info');
      }
      loadDashboard();
    } catch (err) {
      window.ldgApi.toast(err.message, 'error');
    }
  };

  document.getElementById('handover-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const type = document.getElementById('hm-type').value;
    const fd = new FormData();
    fd.append('booking', document.getElementById('hm-booking-id').value);
    fd.append('mileage', document.getElementById('hm-mileage').value);
    fd.append('fuel_level', document.getElementById('hm-fuel').value);
    fd.append('vehicle_condition', document.getElementById('hm-condition').value);
    fd.append('damages_reported', document.getElementById('hm-damages').value);
    const imgFile = document.getElementById('hm-image').files[0];
    if (imgFile) fd.append('inspection_image', imgFile);
    if (type === 'return') {
      fd.append('additional_charges', document.getElementById('hm-charges').value || '0.00');
      fd.append('mark_maintenance', document.getElementById('hm-maintenance').checked ? 'true' : 'false');
    }

    try {
      await window.ldgApi.request(`/api/handovers/${type}`, { method: 'POST', body: fd });
      window.ldgApi.toast(`Vehicle ${type} recorded successfully.`, 'success');
      document.getElementById('handover-modal').classList.add('hidden');
      loadDashboard();
    } catch (err) {
      window.ldgApi.toast(err.message, 'error');
    }
  });

  hubSelect.addEventListener('change', loadDashboard);
  loadDashboard();
});
