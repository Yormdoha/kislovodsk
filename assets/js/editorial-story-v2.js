(() => {
  'use strict';

  const doc = document.documentElement;
  doc.classList.add('js');

  // Scroll progress: visual only, does not interfere with gallery behavior.
  const progressFill = document.getElementById('story-progress-fill');
  let progressTicking = false;
  const updateProgress = () => {
    if (!progressFill || progressTicking) return;
    progressTicking = true;
    window.requestAnimationFrame(() => {
      const scrollable = document.documentElement.scrollHeight - window.innerHeight;
      const amount = scrollable > 0 ? Math.min(1, Math.max(0, window.scrollY / scrollable)) : 0;
      progressFill.style.transform = `scaleX(${amount})`;
      progressTicking = false;
    });
  };
  window.addEventListener('scroll', updateProgress, { passive: true });
  window.addEventListener('resize', updateProgress);
  updateProgress();

  // Reveal effects are enabled only when the observer is available.
  if ('IntersectionObserver' in window) {
    doc.classList.add('reveal-ready');
    const revealObserver = new IntersectionObserver((entries, observer) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          observer.unobserve(entry.target);
        }
      });
    }, { rootMargin: '0px 0px -7% 0px', threshold: 0.04 });

    document.querySelectorAll('.story-reveal').forEach((element) => revealObserver.observe(element));

    const nav = document.querySelector('.story-nav');
    const navLinks = [...document.querySelectorAll('.story-nav a[href^="#act-"]')];
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    const keepActiveLinkVisible = (link) => {
      if (!nav || !link || window.matchMedia('(min-width: 761px)').matches) return;
      const navBox = nav.getBoundingClientRect();
      const linkBox = link.getBoundingClientRect();
      const inset = 10;
      if (linkBox.left < navBox.left + inset || linkBox.right > navBox.right - inset) {
        const targetLeft = nav.scrollLeft + linkBox.left - navBox.left - (nav.clientWidth - link.clientWidth) / 2;
        nav.scrollTo({ left: Math.max(0, targetLeft), behavior: reduceMotion ? 'auto' : 'smooth' });
      }
    };

    const actObserver = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        const activeId = `#${entry.target.id}`;
        navLinks.forEach((link) => {
          const active = link.getAttribute('href') === activeId;
          link.classList.toggle('is-active', active);
          if (active) {
            link.setAttribute('aria-current', 'location');
            keepActiveLinkVisible(link);
          } else {
            link.removeAttribute('aria-current');
          }
        });
        document.body.dataset.act = entry.target.dataset.act || '';
      });
    }, { rootMargin: '-38% 0px -52% 0px', threshold: 0 });

    document.querySelectorAll('.story-act[data-act]').forEach((act) => actObserver.observe(act));
  } else {
    document.querySelectorAll('.story-reveal').forEach((element) => element.classList.add('is-visible'));
  }

  // PhotoSwipe: full-size href and real dimensions are produced by the Liquid include.
  (async () => {
    try {
      const { default: PhotoSwipeLightbox } = await import(
        'https://unpkg.com/photoswipe@5.4.4/dist/photoswipe-lightbox.esm.min.js'
      );
      const lightbox = new PhotoSwipeLightbox({
        gallery: '#story-gallery-v2',
        children: 'a.story-photo',
        pswpModule: () => import(
          'https://unpkg.com/photoswipe@5.4.4/dist/photoswipe.esm.min.js'
        ),
        bgOpacity: 0.97,
        showHideAnimationType: 'fade',
        wheelToZoom: true,
        closeOnVerticalDrag: true,
        showAnimationDuration: 450,
        hideAnimationDuration: 300
      });

      lightbox.on('uiRegister', () => {
        lightbox.pswp.ui.registerElement({
          name: 'editorial-caption',
          order: 9,
          isButton: false,
          appendTo: 'root',
          html: '',
          onInit: (element, pswp) => {
            element.className = 'pswp__editorial-caption';
            const updateCaption = () => {
              const source = pswp.currSlide?.data?.element;
              element.textContent = source?.dataset?.caption || '';
              element.hidden = !element.textContent;
            };
            pswp.on('change', updateCaption);
            updateCaption();
          }
        });
      });

      lightbox.init();
    } catch (error) {
      console.warn('PhotoSwipe не загрузился; оригиналы останутся доступны по прямым ссылкам.', error);
    }
  })();
})();
