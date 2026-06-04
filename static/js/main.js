/* ============================================================
   SIWEL BRYLE – Main JavaScript
   ============================================================ */
'use strict';

// ─────────────────────────────────────────────
// Loader
// ─────────────────────────────────────────────
(function initLoader() {
  const loader = document.getElementById('loader');
  if (!loader) return;
  window.addEventListener('load', () => {
    setTimeout(() => loader.classList.add('hide'), 2200);
  });
})();

// ─────────────────────────────────────────────
// Navbar scroll effect
// ─────────────────────────────────────────────
(function initNavbar() {
  const navbar = document.querySelector('.navbar-custom');
  if (!navbar) return;
  const handler = () => {
    navbar.classList.toggle('scrolled', window.scrollY > 50);
    // Active link
    const sections = document.querySelectorAll('section[id]');
    const scrollY  = window.scrollY + 100;
    sections.forEach(sec => {
      const top    = sec.offsetTop;
      const height = sec.offsetHeight;
      const id     = sec.getAttribute('id');
      const link   = document.querySelector(`.nav-link-custom[href="#${id}"]`);
      if (!link) return;
      if (scrollY >= top && scrollY < top + height) {
        document.querySelectorAll('.nav-link-custom').forEach(l => l.classList.remove('active'));
        link.classList.add('active');
      }
    });
  };
  window.addEventListener('scroll', handler, { passive: true });
})();

// ─────────────────────────────────────────────
// Smooth scroll for anchor links
// ─────────────────────────────────────────────
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
  anchor.addEventListener('click', function (e) {
    const target = document.querySelector(this.getAttribute('href'));
    if (!target) return;
    e.preventDefault();
    const offset = 80;
    const top    = target.getBoundingClientRect().top + window.pageYOffset - offset;
    window.scrollTo({ top, behavior: 'smooth' });
    // Close mobile navbar
    const navCollapse = document.querySelector('.navbar-collapse');
    if (navCollapse && navCollapse.classList.contains('show')) {
      bootstrap.Collapse.getInstance(navCollapse)?.hide();
    }
  });
});

// ─────────────────────────────────────────────
// Back to top
// ─────────────────────────────────────────────
(function initBackToTop() {
  const btn = document.getElementById('backToTop');
  if (!btn) return;
  window.addEventListener('scroll', () => {
    btn.classList.toggle('visible', window.scrollY > 400);
  }, { passive: true });
  btn.addEventListener('click', () => window.scrollTo({ top: 0, behavior: 'smooth' }));
})();

// ─────────────────────────────────────────────
// Scroll Reveal
// ─────────────────────────────────────────────
(function initReveal() {
  const revealEls = document.querySelectorAll('.reveal, .reveal-left, .reveal-right, .stagger-children');
  if (!('IntersectionObserver' in window)) {
    revealEls.forEach(el => el.classList.add('active'));
    return;
  }
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('active');
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });
  revealEls.forEach(el => observer.observe(el));
})();

// ─────────────────────────────────────────────
// Animated Skill Bars
// ─────────────────────────────────────────────
(function initSkills() {
  const fills = document.querySelectorAll('.skill-fill');
  if (!fills.length) return;
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        const fill = entry.target;
        fill.style.width = fill.getAttribute('data-width') + '%';
        observer.unobserve(fill);
      }
    });
  }, { threshold: 0.3 });
  fills.forEach(fill => {
    fill.setAttribute('data-width', fill.style.width || '0');
    fill.style.width = '0';
    observer.observe(fill);
  });
})();

// ─────────────────────────────────────────────
// Animated Counters
// ─────────────────────────────────────────────
(function initCounters() {
  const counters = document.querySelectorAll('.counter');
  if (!counters.length) return;
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (!entry.isIntersecting) return;
      const el      = entry.target;
      const target  = +el.getAttribute('data-target');
      const suffix  = el.getAttribute('data-suffix') || '';
      const dur     = 2000;
      const step    = target / (dur / 16);
      let current   = 0;
      const tick = () => {
        current += step;
        if (current >= target) {
          el.textContent = target.toLocaleString() + suffix;
          return;
        }
        el.textContent = Math.floor(current).toLocaleString() + suffix;
        requestAnimationFrame(tick);
      };
      tick();
      observer.unobserve(el);
    });
  }, { threshold: 0.5 });
  counters.forEach(c => observer.observe(c));
})();

// ─────────────────────────────────────────────
// Particles Canvas
// ─────────────────────────────────────────────
(function initParticles() {
  const canvas = document.getElementById('particles-canvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');

  const resize = () => {
    canvas.width  = canvas.parentElement.offsetWidth;
    canvas.height = canvas.parentElement.offsetHeight;
  };
  resize();
  window.addEventListener('resize', resize, { passive: true });

  const count = Math.min(60, Math.floor(window.innerWidth / 20));
  const particles = Array.from({ length: count }, () => ({
    x:    Math.random() * canvas.width,
    y:    Math.random() * canvas.height,
    r:    Math.random() * 2 + 0.5,
    dx:   (Math.random() - 0.5) * 0.4,
    dy:   (Math.random() - 0.5) * 0.4,
    col:  Math.random() > 0.5 ? 'rgba(255,46,99,' : 'rgba(8,217,214,',
    a:    Math.random() * 0.5 + 0.1,
  }));

  let mouse = { x: null, y: null };
  canvas.parentElement.addEventListener('mousemove', e => {
    const rect = canvas.getBoundingClientRect();
    mouse.x = e.clientX - rect.left;
    mouse.y = e.clientY - rect.top;
  }, { passive: true });
  canvas.parentElement.addEventListener('mouseleave', () => {
    mouse.x = null; mouse.y = null;
  });

  const draw = () => {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    particles.forEach(p => {
      // Mouse repulsion
      if (mouse.x !== null) {
        const dx = p.x - mouse.x;
        const dy = p.y - mouse.y;
        const dist = Math.sqrt(dx * dx + dy * dy);
        if (dist < 100) {
          p.x += (dx / dist) * 1.5;
          p.y += (dy / dist) * 1.5;
        }
      }
      p.x += p.dx;
      p.y += p.dy;
      if (p.x < 0) p.x = canvas.width;
      if (p.x > canvas.width) p.x = 0;
      if (p.y < 0) p.y = canvas.height;
      if (p.y > canvas.height) p.y = 0;

      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fillStyle = p.col + p.a + ')';
      ctx.fill();
    });

    // Lines
    for (let i = 0; i < particles.length; i++) {
      for (let j = i + 1; j < particles.length; j++) {
        const dx = particles[i].x - particles[j].x;
        const dy = particles[i].y - particles[j].y;
        const d  = Math.sqrt(dx * dx + dy * dy);
        if (d < 90) {
          ctx.beginPath();
          ctx.moveTo(particles[i].x, particles[i].y);
          ctx.lineTo(particles[j].x, particles[j].y);
          ctx.strokeStyle = `rgba(255,255,255,${0.06 * (1 - d / 90)})`;
          ctx.lineWidth = 0.6;
          ctx.stroke();
        }
      }
    }
    requestAnimationFrame(draw);
  };
  draw();
})();

// ─────────────────────────────────────────────
// Theme Toggle
// ─────────────────────────────────────────────
(function initTheme() {
  const btn   = document.getElementById('themeToggle');
  const icon  = document.getElementById('themeIcon');
  if (!btn) return;
  const saved = localStorage.getItem('theme') || 'dark';
  document.documentElement.setAttribute('data-theme', saved);
  updateIcon(saved);

  btn.addEventListener('click', () => {
    const current = document.documentElement.getAttribute('data-theme');
    const next    = current === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    localStorage.setItem('theme', next);
    updateIcon(next);
  });

  function updateIcon(theme) {
    if (!icon) return;
    icon.className = theme === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-fill';
  }
})();

// ─────────────────────────────────────────────
// Portfolio Filter
// ─────────────────────────────────────────────
(function initPortfolioFilter() {
  const filterBtns  = document.querySelectorAll('.filter-btn');
  const portfolioGrid = document.getElementById('portfolioGrid');
  if (!filterBtns.length || !portfolioGrid) return;

  filterBtns.forEach(btn => {
    btn.addEventListener('click', async function () {
      filterBtns.forEach(b => b.classList.remove('active'));
      this.classList.add('active');
      const cat = this.getAttribute('data-filter');

      // Animate out
      portfolioGrid.style.opacity = '0';
      portfolioGrid.style.transform = 'translateY(10px)';

      try {
        const res     = await fetch(`/projects?category=${cat}`);
        const projects = await res.json();
        renderProjects(projects, portfolioGrid);
      } catch {
        // fallback: filter existing DOM items
        filterDOM(cat, portfolioGrid);
      }

      setTimeout(() => {
        portfolioGrid.style.transition = 'opacity 0.4s ease, transform 0.4s ease';
        portfolioGrid.style.opacity    = '1';
        portfolioGrid.style.transform  = 'translateY(0)';
      }, 50);
    });
  });
})();

function renderProjects(projects, grid) {
  if (!grid) return;
  grid.innerHTML = projects.map(p => `
    <div class="portfolio-item" data-category="${p.category}">
      <img src="${p.image_url || 'https://images.unsplash.com/photo-1574717024653-61fd2cf4d44d?w=600'}"
           alt="${p.title}" loading="lazy">
      ${p.featured ? '<div class="featured-star"><i class="bi bi-star-fill"></i></div>' : ''}
      <div class="portfolio-overlay">
        <span class="portfolio-cat-badge">${p.category}</span>
        <h5>${p.title}</h5>
        <p>${p.description || ''}</p>
      </div>
    </div>
  `).join('');
}

function filterDOM(cat, grid) {
  const items = grid.querySelectorAll('.portfolio-item');
  items.forEach(item => {
    if (cat === 'all' || item.dataset.category === cat) {
      item.style.display = '';
    } else {
      item.style.display = 'none';
    }
  });
}

// ─────────────────────────────────────────────
// Contact Form
// ─────────────────────────────────────────────
(function initContactForm() {
  const form = document.getElementById('contactForm');
  if (!form) return;

  form.addEventListener('submit', async function (e) {
    e.preventDefault();
    const btn  = form.querySelector('.submit-btn');
    const data = new FormData(form);

    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Sending…';

    try {
      const res  = await fetch('/contact', { method: 'POST', body: data });
      const json = await res.json();
      showToast(json.message, json.status);
      if (json.status === 'success') form.reset();
    } catch {
      showToast('Something went wrong. Please try again.', 'error');
    } finally {
      btn.disabled = false;
      btn.innerHTML = '<i class="bi bi-send-fill me-2"></i>Send Message';
    }
  });
})();

// ─────────────────────────────────────────────
// Toast Notification
// ─────────────────────────────────────────────
function showToast(message, type = 'success') {
  let container = document.querySelector('.toast-container-custom');
  if (!container) {
    container = document.createElement('div');
    container.className = 'toast-container-custom';
    document.body.appendChild(container);
  }

  const toast = document.createElement('div');
  toast.className = `toast-custom ${type}`;
  const icon = type === 'success' ? '✅' : '❌';
  toast.innerHTML = `<span class="toast-icon">${icon}</span><span>${message}</span>`;
  container.appendChild(toast);

  requestAnimationFrame(() => {
    requestAnimationFrame(() => toast.classList.add('show'));
  });

  setTimeout(() => {
    toast.classList.remove('show');
    setTimeout(() => toast.remove(), 400);
  }, 4500);
}

// ─────────────────────────────────────────────
// Admin tab switching
// ─────────────────────────────────────────────
(function initAdminTabs() {
  const links = document.querySelectorAll('.sidebar-link[data-tab]');
  if (!links.length) return;
  links.forEach(link => {
    link.addEventListener('click', function () {
      const tab = this.getAttribute('data-tab');
      links.forEach(l => l.classList.remove('active'));
      this.classList.add('active');
      document.querySelectorAll('.admin-tab').forEach(t => {
        t.style.display = t.id === tab ? 'block' : 'none';
      });
    });
  });
})();

// ─────────────────────────────────────────────
// Admin: mark as read via AJAX
// ─────────────────────────────────────────────
(function initMarkRead() {
  document.querySelectorAll('.mark-read-btn').forEach(btn => {
    btn.addEventListener('click', async function () {
      const id  = this.dataset.id;
      const row = this.closest('tr');
      await fetch(`/admin/contact/read/${id}`, { method: 'POST' });
      this.remove();
      if (row) row.style.opacity = '0.6';
    });
  });
})();

// ─────────────────────────────────────────────
// Typed text effect (hero)
// ─────────────────────────────────────────────
(function initTyped() {
  const el = document.getElementById('typedText');
  if (!el) return;
  const words = ['Video Editor', 'VFX Artist', 'Growth Expert', 'Content Creator'];
  let wi = 0, ci = 0, deleting = false;

  const type = () => {
    const word = words[wi];
    if (!deleting) {
      el.textContent = word.slice(0, ci + 1);
      ci++;
      if (ci === word.length) {
        deleting = true;
        setTimeout(type, 1800);
        return;
      }
    } else {
      el.textContent = word.slice(0, ci - 1);
      ci--;
      if (ci === 0) {
        deleting = false;
        wi = (wi + 1) % words.length;
      }
    }
    setTimeout(type, deleting ? 70 : 110);
  };
  type();
})();

// ─────────────────────────────────────────────
// Cursor glow effect (desktop)
// ─────────────────────────────────────────────
(function initCursorGlow() {
  if (window.matchMedia('(hover: none)').matches) return;
  const glow = document.createElement('div');
  glow.style.cssText = `
    position:fixed;pointer-events:none;z-index:9998;
    width:320px;height:320px;border-radius:50%;
    background:radial-gradient(circle,rgba(255,46,99,0.06) 0%,transparent 70%);
    transform:translate(-50%,-50%);transition:left 0.08s,top 0.08s;
  `;
  document.body.appendChild(glow);
  document.addEventListener('mousemove', e => {
    glow.style.left = e.clientX + 'px';
    glow.style.top  = e.clientY + 'px';
  }, { passive: true });
})();