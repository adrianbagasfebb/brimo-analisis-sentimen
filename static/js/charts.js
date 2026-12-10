/**
 * Charts & Interactive UI Helpers (Zero external CDN dependency)
 */

function toggleSidebar() {
  const sb = document.getElementById("sidebar");
  if (sb) sb.classList.toggle("open");
}

function openModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.add("open");
}

function closeModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.remove("open");
}

// Tutup modal jika klik backdrop
document.addEventListener("click", (e) => {
  if (e.target.classList && e.target.classList.contains("modal-backdrop")) {
    e.target.classList.remove("open");
  }
});

/**
 * Render Donut Chart SVG untuk Distribusi Sentimen Positif vs Negatif
 */
function renderSentimentDonut(containerId, posCount, negCount) {
  const el = document.getElementById(containerId);
  if (!el) return;

  const total = posCount + negCount;
  if (total === 0) {
    el.innerHTML = '<p style="color:#64748b;text-align:center;padding:30px 0;">Belum ada data hasil analisis.</p>';
    return;
  }

  const posPct = ((posCount / total) * 100).toFixed(1);
  const negPct = ((negCount / total) * 100).toFixed(1);

  const radius = 64;
  const circumference = 2 * Math.PI * radius;
  const posLen = (posCount / total) * circumference;
  const negLen = circumference - posLen;

  el.innerHTML = `
    <div style="display:flex;align-items:center;justify-content:center;gap:28px;flex-wrap:wrap;">
      <svg width="176" height="176" viewBox="0 0 176 176" aria-label="Grafik Distribusi Sentimen">
        <circle cx="88" cy="88" r="${radius}" fill="none" stroke="#fef2f2" stroke-width="24"></circle>
        <circle cx="88" cy="88" r="${radius}" fill="none" stroke="#ef4444" stroke-width="24"
          stroke-dasharray="${negLen} ${circumference}"
          stroke-dashoffset="-${posLen}"
          transform="rotate(-90 88 88)"></circle>
        <circle cx="88" cy="88" r="${radius}" fill="none" stroke="#10b981" stroke-width="24"
          stroke-dasharray="${posLen} ${circumference}"
          stroke-dashoffset="0"
          transform="rotate(-90 88 88)"></circle>
        <text x="88" y="83" text-anchor="middle" font-size="22" font-weight="800" fill="#0f172a">${total}</text>
        <text x="88" y="103" text-anchor="middle" font-size="11.5" font-weight="600" fill="#64748b">Total Ulasan</text>
      </svg>
      <div style="display:flex;flex-direction:column;gap:14px;min-width:165px;">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:14px;padding:10px 14px;border-radius:10px;background:#ecfdf5;border:1px solid #a7f3d0;">
          <div style="display:flex;align-items:center;gap:8px;">
            <span style="width:11px;height:11px;border-radius:50%;background:#10b981;display:inline-block;"></span>
            <span style="font-size:13px;font-weight:700;color:#065f46;">Positif</span>
          </div>
          <div style="text-align:right;">
            <div style="font-size:16px;font-weight:800;color:#065f46;">${posCount}</div>
            <div style="font-size:11.5px;color:#047857;">${posPct}%</div>
          </div>
        </div>
        <div style="display:flex;align-items:center;justify-content:space-between;gap:14px;padding:10px 14px;border-radius:10px;background:#fef2f2;border:1px solid #fecaca;">
          <div style="display:flex;align-items:center;gap:8px;">
            <span style="width:11px;height:11px;border-radius:50%;background:#ef4444;display:inline-block;"></span>
            <span style="font-size:13px;font-weight:700;color:#991b1b;">Negatif</span>
          </div>
          <div style="text-align:right;">
            <div style="font-size:16px;font-weight:800;color:#991b1b;">${negCount}</div>
            <div style="font-size:11.5px;color:#b91c1c;">${negPct}%</div>
          </div>
        </div>
      </div>
    </div>
  `;
}

/**
 * Render Grouped Bar Chart SVG untuk Distribusi Rating Bintang 1-5 vs Sentimen
 */
function renderRatingBarChart(containerId, ratingData) {
  const el = document.getElementById(containerId);
  if (!el) return;

  if (!ratingData || ratingData.length === 0) {
    el.innerHTML = '<p style="color:#64748b;text-align:center;">Tidak ada data rating.</p>';
    return;
  }

  const maxVal = Math.max(
    ...ratingData.map((r) => Math.max(r.positif || 0, r.negatif || 0)),
    1
  );

  const width = 460;
  const height = 210;
  const padL = 36;
  const padB = 34;
  const padT = 18;
  const plotH = height - padT - padB;
  const plotW = width - padL - 16;
  const groupW = plotW / ratingData.length;

  let barsSvg = "";
  ratingData.forEach((item, i) => {
    const xBase = padL + i * groupW + groupW * 0.18;
    const barW = Math.min(22, groupW * 0.28);

    const posVal = item.positif || 0;
    const negVal = item.negatif || 0;
    const posH = (posVal / maxVal) * plotH;
    const negH = (negVal / maxVal) * plotH;

    const posY = padT + (plotH - posH);
    const negY = padT + (plotH - negH);

    barsSvg += `
      <rect x="${xBase}" y="${posY}" width="${barW}" height="${posH}" rx="4" fill="#10b981">
        <title>Rating ${item.rating}★ Positif: ${posVal}</title>
      </rect>
      <text x="${xBase + barW / 2}" y="${posY - 4}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#065f46">${posVal > 0 ? posVal : ""}</text>

      <rect x="${xBase + barW + 4}" y="${negY}" width="${barW}" height="${negH}" rx="4" fill="#ef4444">
        <title>Rating ${item.rating}★ Negatif: ${negVal}</title>
      </rect>
      <text x="${xBase + barW + 4 + barW / 2}" y="${negY - 4}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#991b1b">${negVal > 0 ? negVal : ""}</text>

      <text x="${xBase + barW + 2}" y="${height - 12}" text-anchor="middle" font-size="11.5" font-weight="600" fill="#475569">${item.rating} ★</text>
    `;
  });

  el.innerHTML = `
    <svg viewBox="0 0 ${width} ${height}" style="width:100%;height:auto;display:block;">
      <line x1="${padL}" y1="${padT}" x2="${padL}" y2="${padT + plotH}" stroke="#cbd5e1" stroke-width="1"/>
      <line x1="${padL}" y1="${padT + plotH}" x2="${width - 10}" y2="${padT + plotH}" stroke="#cbd5e1" stroke-width="1"/>
      <text x="${padL - 6}" y="${padT + 8}" text-anchor="end" font-size="10.5" fill="#64748b">${maxVal}</text>
      <text x="${padL - 6}" y="${padT + plotH}" text-anchor="end" font-size="10.5" fill="#64748b">0</text>
      ${barsSvg}
    </svg>
    <div style="display:flex;justify-content:center;gap:18px;font-size:12px;color:#475569;margin-top:4px;">
      <span><span style="display:inline-block;width:10px;height:10px;background:#10b981;border-radius:2px;margin-right:5px;"></span>Sentimen Positif</span>
      <span><span style="display:inline-block;width:10px;height:10px;background:#ef4444;border-radius:2px;margin-right:5px;"></span>Sentimen Negatif</span>
    </div>
  `;
}

/**
 * Render Tren Bulanan Sentimen (SVG Polyline Chart)
 */
function renderMonthlyTrendChart(containerId, trendData) {
  const el = document.getElementById(containerId);
  if (!el) return;

  if (!trendData || trendData.length === 0) {
    el.innerHTML = '<p style="color:#64748b;text-align:center;">Belum ada data tren bulanan.</p>';
    return;
  }

  const width = 520;
  const height = 210;
  const padL = 36;
  const padR = 20;
  const padT = 18;
  const padB = 34;
  const plotW = width - padL - padR;
  const plotH = height - padT - padB;

  const maxVal = Math.max(
    ...trendData.map((d) => Math.max(d.positif || 0, d.negatif || 0)),
    1
  );

  const stepX = trendData.length > 1 ? plotW / (trendData.length - 1) : plotW / 2;

  const posPoints = [];
  const negPoints = [];
  let labelsSvg = "";
  let dotsSvg = "";

  trendData.forEach((d, idx) => {
    const x = trendData.length > 1 ? padL + idx * stepX : padL + plotW / 2;
    const yPos = padT + plotH - ((d.positif || 0) / maxVal) * plotH;
    const yNeg = padT + plotH - ((d.negatif || 0) / maxVal) * plotH;

    posPoints.push(`${x},${yPos}`);
    negPoints.push(`${x},${yNeg}`);

    dotsSvg += `
      <circle cx="${x}" cy="${yPos}" r="4.5" fill="#10b981" stroke="#fff" stroke-width="1.5">
        <title>${d.bulan} - Positif: ${d.positif}</title>
      </circle>
      <circle cx="${x}" cy="${yNeg}" r="4.5" fill="#ef4444" stroke="#fff" stroke-width="1.5">
        <title>${d.bulan} - Negatif: ${d.negatif}</title>
      </circle>
    `;
    labelsSvg += `<text x="${x}" y="${height - 10}" text-anchor="middle" font-size="11" font-weight="600" fill="#475569">${d.bulan}</text>`;
  });

  el.innerHTML = `
    <svg viewBox="0 0 ${width} ${height}" style="width:100%;height:auto;display:block;">
      <line x1="${padL}" y1="${padT}" x2="${padL}" y2="${padT + plotH}" stroke="#cbd5e1" stroke-width="1"/>
      <line x1="${padL}" y1="${padT + plotH}" x2="${width - padR}" y2="${padT + plotH}" stroke="#cbd5e1" stroke-width="1"/>
      <text x="${padL - 6}" y="${padT + 8}" text-anchor="end" font-size="10.5" fill="#64748b">${maxVal}</text>
      <text x="${padL - 6}" y="${padT + plotH}" text-anchor="end" font-size="10.5" fill="#64748b">0</text>
      ${trendData.length > 1 ? `<polyline fill="none" stroke="#10b981" stroke-width="2.5" points="${posPoints.join(" ")}"/>` : ""}
      ${trendData.length > 1 ? `<polyline fill="none" stroke="#ef4444" stroke-width="2.5" points="${negPoints.join(" ")}"/>` : ""}
      ${dotsSvg}
      ${labelsSvg}
    </svg>
  `;
}
