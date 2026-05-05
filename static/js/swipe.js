/* Tinder-style swipe */
(function () {
  const stack     = document.getElementById('card-stack');
  const btnLike   = document.getElementById('btn-like');
  const btnPass   = document.getElementById('btn-pass');
  if (!stack) return;

  let cards = Array.from(stack.querySelectorAll('.swipe-card')).reverse(); // top = last in DOM
  let current = null;

  function getTopCard() {
    const visible = stack.querySelectorAll('.swipe-card');
    return visible.length ? visible[visible.length - 1] : null;
  }

  function layCards() {
    const all = stack.querySelectorAll('.swipe-card');
    all.forEach((c, i) => {
      const fromBottom = all.length - 1 - i;
      c.style.transform = `scale(${1 - fromBottom * 0.03}) translateY(${fromBottom * 10}px)`;
      c.style.zIndex = i;
    });
  }

  layCards();

  function sendSwipe(userId, liked) {
    return fetch('/swipe', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: userId, liked: liked })
    }).then(r => r.json());
  }

  function removeCard(card, direction) {
    const userId = card.dataset.id;
    const liked  = direction === 'right';

    card.style.transition = 'transform 0.4s ease, opacity 0.4s ease';
    const dx = direction === 'right' ? window.innerWidth : -window.innerWidth;
    card.style.transform = `translateX(${dx}px) rotate(${liked ? 20 : -20}deg)`;
    card.style.opacity   = '0';

    sendSwipe(userId, liked).then(data => {
      if (data.match) {
        document.getElementById('match-name').textContent = data.other_name;
        document.getElementById('match-popup').classList.add('show');
      }
    });

    setTimeout(() => {
      card.remove();
      layCards();
    }, 380);
  }

  /* Button controls */
  btnLike.addEventListener('click', () => {
    const card = getTopCard();
    if (card) removeCard(card, 'right');
  });
  btnPass.addEventListener('click', () => {
    const card = getTopCard();
    if (card) removeCard(card, 'left');
  });

  /* Drag / swipe */
  let startX, startY, isDragging = false;
  let ox = 0, oy = 0;

  function onPointerDown(e) {
    const card = e.currentTarget;
    if (card !== getTopCard()) return;
    isDragging = true;
    current    = card;
    const point = e.touches ? e.touches[0] : e;
    startX = point.clientX;
    startY = point.clientY;
    current.style.transition = 'none';
    e.preventDefault();
  }

  function onPointerMove(e) {
    if (!isDragging || !current) return;
    const point = e.touches ? e.touches[0] : e;
    ox = point.clientX - startX;
    oy = point.clientY - startY;
    const rot  = ox * 0.08;
    current.style.transform = `translate(${ox}px, ${oy}px) rotate(${rot}deg)`;

    const likeLbl = current.querySelector('.swipe-label.like');
    const nopeLbl = current.querySelector('.swipe-label.nope');
    const ratio   = Math.min(Math.abs(ox) / 80, 1);
    if (ox > 0) {
      likeLbl.style.opacity = ratio;
      nopeLbl.style.opacity = 0;
    } else {
      nopeLbl.style.opacity = ratio;
      likeLbl.style.opacity = 0;
    }
  }

  function onPointerUp() {
    if (!isDragging || !current) return;
    isDragging = false;
    const threshold = 90;
    if (ox > threshold) {
      removeCard(current, 'right');
    } else if (ox < -threshold) {
      removeCard(current, 'left');
    } else {
      // snap back
      current.style.transition = 'transform 0.35s cubic-bezier(0.34,1.56,0.64,1)';
      current.querySelector('.swipe-label.like').style.opacity = 0;
      current.querySelector('.swipe-label.nope').style.opacity = 0;
      layCards();
    }
    current = null;
    ox = 0; oy = 0;
  }

  stack.querySelectorAll('.swipe-card').forEach(card => {
    card.addEventListener('mousedown',  onPointerDown);
    card.addEventListener('touchstart', onPointerDown, { passive: false });
  });
  document.addEventListener('mousemove',  onPointerMove);
  document.addEventListener('touchmove',  onPointerMove, { passive: false });
  document.addEventListener('mouseup',    onPointerUp);
  document.addEventListener('touchend',   onPointerUp);
})();
