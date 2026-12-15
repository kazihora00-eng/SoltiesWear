(() => {
  const fab = document.getElementById('aiFab');
  const panel = document.getElementById('aiPanel');
  const close = document.getElementById('aiClose');
  const form = document.getElementById('aiForm');
  const input = document.getElementById('aiInput');
  const messages = document.getElementById('aiMessages');
  const language = document.getElementById('aiLanguage');
  const budget = document.getElementById('aiBudget');
  const photo = document.getElementById('aiPhoto');
  const photoButton = document.getElementById('aiPhotoButton');

  fab.addEventListener('click', () => { panel.hidden = false; input.focus(); });
  close.addEventListener('click', () => { panel.hidden = true; });

  function addBubble(text, who='bot') {
    const el = document.createElement('div');
    el.className = `ai-bubble ${who}`;
    el.textContent = text;
    messages.appendChild(el);
    messages.scrollTop = messages.scrollHeight;
    return el;
  }
  function csrfToken() {
    const match = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/);
    return match ? decodeURIComponent(match[1]) : '';
  }
  function addProducts(products) {
    if (!products || !products.length) return;
    const wrap = document.createElement('div');
    wrap.className = 'ai-products';
    products.forEach(p => {
      const card = document.createElement('a');
      card.className = 'ai-product';
      card.href = p.url || '/shop/';
      if (p.image) {
        const img = document.createElement('img');
        img.src = p.image; img.alt = p.name; card.appendChild(img);
      }
      const title = document.createElement('strong'); title.textContent = p.name;
      const price = document.createElement('span'); price.textContent = `रु. ${p.price}`;
      card.append(title, price);
      wrap.appendChild(card);
    });
    messages.appendChild(wrap);
    messages.scrollTop = messages.scrollHeight;
  }

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const message = input.value.trim();
    if (!message) return;
    addBubble(message, 'user');
    input.value = '';
    const waiting = addBubble('Solties AI is thinking…');
    try {
      const response = await fetch('/ai/chat/', {
        method: 'POST',
        headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrfToken()},
        body: JSON.stringify({message, language: language.value, budget: budget.value || null})
      });
      const data = await response.json();
      waiting.remove();
      if (!response.ok) throw new Error(data.error || 'AI request failed');
      addBubble(data.answer || 'Please try again.');
      addProducts(data.products);
    } catch (err) {
      waiting.textContent = err.message || 'AI अहिले उपलब्ध छैन।';
    }
  });

  photoButton.addEventListener('click', async () => {
    if (!photo.files.length) { addBubble('पहिले कपडाको फोटो छान्नुहोस्।'); return; }
    const formData = new FormData();
    formData.append('photo', photo.files[0]);
    const waiting = addBubble('फोटो हेरेर मिल्दो कपडा खोज्दैछु…');
    try {
      const response = await fetch('/ai/image-search/', {
        method: 'POST',
        headers: {'X-CSRFToken': csrfToken()},
        body: formData
      });
      const data = await response.json();
      waiting.remove();
      if (!response.ok) throw new Error(data.error || 'Photo search failed');
      addBubble(`${data.message} ${data.description || ''}`);
      addProducts(data.products);
    } catch (err) {
      waiting.textContent = err.message || 'Photo search असफल भयो।';
    }
  });
})();
