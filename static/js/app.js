(function () {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];

  // Navigasi mobile + bayangan saat scroll
  const burger = $('#burger'), menu = $('#menu'), nav = $('#nav');
  burger.addEventListener('click', () => {
    const open = menu.classList.toggle('buka');
    burger.setAttribute('aria-expanded', open);
  });
  addEventListener('scroll', () => nav.classList.toggle('scrolled', scrollY > 8), { passive: true });

  // Toast
  function toast(teks, jenis = 'ok') {
    const el = document.createElement('div');
    el.className = 'toast ' + jenis; el.textContent = teks;
    $('#toast-live').appendChild(el);
    setTimeout(() => el.remove(), 3200);
  }
  setTimeout(() => $$('.toasts .toast').forEach(t => t.remove()), 5000);

  // Favorit dan bandingkan
  async function kirim(url, tombol, penanda, hitung, pesanOn, pesanOff) {
    try {
      const r = await fetch(url, { method: 'POST', headers: { 'X-CSRF-Token': $('meta[name="csrf-token"]').content } });
      const d = await r.json();
      if (!r.ok) return toast(d.error, 'error');
      $$(`[${penanda}="${tombol.getAttribute(penanda)}"]`).forEach(b => b.classList.toggle('on', d.aktif));
      $(hitung).textContent = d.jumlah;
      toast(d.aktif ? pesanOn : pesanOff);
      if (tombol.hasAttribute('data-reload')) location.reload();
    } catch (e) { toast('Koneksi bermasalah. Coba lagi.', 'error'); }
  }
  document.addEventListener('click', e => {
    const f = e.target.closest('[data-fav]'), c = e.target.closest('[data-cmp]');
    if (f) kirim('/favorit/' + f.dataset.fav, f, 'data-fav', '#fav-n', 'Ditambahkan ke favorit', 'Dihapus dari favorit');
    if (c) kirim('/bandingkan/' + c.dataset.cmp, c, 'data-cmp', '#cmp-n', 'Ditambahkan ke perbandingan', 'Dihapus dari perbandingan');
  });

  // Simulasi kredit
  if ($('#k-harga')) {
    const rp = n => 'Rp ' + Math.round(n).toLocaleString('id-ID');
    const hitung = () => {
      const harga = +$('#k-harga').value || 0, dp = +$('#k-dp').value, th = +$('#k-tenor').value, b = +$('#k-bunga').value;
      const uangMuka = harga * dp / 100, pokok = harga - uangMuka, bunga = pokok * b / 100 * th;
      const total = pokok + bunga, cicil = total / (th * 12);
      $('#o-dp').textContent = dp + '%'; $('#o-tenor').textContent = th + ' tahun'; $('#o-bunga').textContent = String(b).replace('.', ',') + '%';
      $('#r-cicilan').textContent = rp(cicil); $('#r-dp').textContent = rp(uangMuka);
      $('#r-pokok').textContent = rp(pokok); $('#r-bunga').textContent = rp(bunga); $('#r-total').textContent = rp(total + uangMuka);
    };
    $('#k-mobil').addEventListener('change', e => { if (e.target.value) $('#k-harga').value = e.target.value; hitung(); });
    $$('#k-harga,#k-dp,#k-tenor,#k-bunga').forEach(i => i.addEventListener('input', hitung));
    hitung();
  }
})();
