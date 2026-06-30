// content.js
// Kullanıcının metin seçimini izler ve StudySupporter lokal API'sine gönderir.

document.addEventListener('mouseup', function (e) {
  // Sadece sol tık serbest bırakıldığında
  if (e.button !== 0) return;

  const selection = window.getSelection();
  const text = selection.toString().trim();

  if (text.length > 0) {
    // Tüm paragrafı bağlam cümlesi olarak alalım
    let context = "";
    if (selection.anchorNode && selection.anchorNode.parentNode) {
        context = selection.anchorNode.parentNode.textContent.trim();
    }

    const payload = {
      text: text,
      context: context || text,
      app_title: document.title
    };

    fetch('http://127.0.0.1:8080', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(payload)
    }).then(response => {
      // Başarılı olursa hiçbir UI gösterme, masaüstü uygulaması popup açacak
    }).catch(err => {
      // StudySupporter masaüstü uygulaması kapalıysa sessizce başarısız ol
      console.debug("StudySupporter bulunamadı:", err);
    });
  }
});
