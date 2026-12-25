// Tự thêm dấu chấm hàng nghìn khi nhập tiền; máy chủ nhận cả hai dạng.
document.querySelectorAll('[data-tien]').forEach(function (o) {
  function dinhDang() {
    var so = o.value.replace(/\D/g, '');
    o.value = so.replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  }
  dinhDang();
  o.addEventListener('input', dinhDang);
});
// Hỏi lại trước các thao tác quan trọng; ô lý do nằm ngay trong hộp hỏi.
document.querySelectorAll('form[data-ly-do]').forEach(function (f) {
  f.addEventListener('submit', function (e) {
    var l = window.prompt(f.dataset.lyDo);
    if (!l || !l.trim()) { e.preventDefault(); return; }
    f.querySelector('[name=ly_do]').value = l;
  });
});
document.querySelectorAll('form[data-hoi]').forEach(function (f) {
  f.addEventListener('submit', function (e) { if (!window.confirm(f.dataset.hoi)) e.preventDefault(); });
});
// Chỉ hiện ô thuế sàn khấu trừ khi bán qua sàn TMĐT (UC08-3a).
var kenh = document.querySelectorAll('input[name="kenh_ban"]');
if (kenh.length) {
  var hien = function () {
    var chon = document.querySelector('input[name="kenh_ban"]:checked');
    var san = !!chon && chon.value === 'SAN_TMDT';
    ['thue_gtgt_san_khau_tru', 'thue_tncn_san_khau_tru'].forEach(function (t) {
      document.getElementById('o-' + t).hidden = !san;
      if (!san) document.getElementById('id_' + t).value = '';
    });
  };
  kenh.forEach(function (k) { k.addEventListener('change', hien); });
  hien();
}
// Bảng tờ khai 11 cột: mặc định chỉ hiện cột chính; bản in luôn đủ cột.
document.querySelectorAll('[data-thu-gon]').forEach(function (nut) {
  var khung = document.getElementById(nut.dataset.thuGon);
  function dat(gon) {
    khung.classList.toggle('gon', gon);
    nut.setAttribute('aria-expanded', String(!gon));
    nut.textContent = gon ? 'Hiện đủ các cột' : 'Thu gọn bảng';
  }
  nut.hidden = false;
  dat(true);
  nut.addEventListener('click', function () { dat(!khung.classList.contains('gon')); });
});
