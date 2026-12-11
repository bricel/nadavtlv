/* Site behaviour that WordPress plugins/shortcodes used to provide. */
jQuery(function ($) {
  var WHATSAPP = 'https://wa.me/972507334443';

  /* Full-screen image viewer shared by the sliders and the clients gallery. */
  function lightbox($host, urls, names) {
    var $overlay = $('<div>').attr(names.overlay);
    var $img = $('<img alt="">').attr(names.img || {});
    var $prev = $('<div><i class="fa fa-chevron-right"></i></div>').attr(names.prev);
    var $next = $('<div><i class="fa fa-chevron-left"></i></div>').attr(names.next);
    var $exit = $('<div><i class="fa fa-times"></i></div>').attr(names.exit);
    var current = 0;

    function show(index) {
      current = (index + urls.length) % urls.length;
      $img.hide().attr('src', urls[current]).fadeIn(400);
    }

    $overlay.append($prev, $img, $next, $exit).hide().appendTo($host);
    $overlay.on('click', function () { $overlay.fadeOut('slow'); });
    $next.on('click', function (e) { e.stopPropagation(); show(current + 1); });
    $prev.on('click', function (e) { e.stopPropagation(); show(current - 1); });
    $(document).on('keydown', function (e) {
      if (!$overlay.is(':visible')) return;
      if (e.key === 'Escape') $overlay.fadeOut('slow');
      if (e.key === 'ArrowLeft') show(current + 1);
      if (e.key === 'ArrowRight') show(current - 1);
    });

    return function (index) {
      show(index);
      $overlay.fadeIn('slow');
    };
  }

  /* Hero / property image sliders (Glide). */
  $('.hero-slider').each(function (n) {
    var $slider = $(this);
    if (!window.Glide) return;
    if (!this.id) this.id = 'slider-' + n;

    // Read the image list before Glide clones slides for the carousel.
    var urls = $slider.find('.hero-slider__clickarea').map(function () { return this.href; }).get();
    var dots = '';
    for (var i = 0; i < urls.length; i++) {
      dots += '<button class="slider__bullet glide__bullet" data-glide-dir="=' + i + '" aria-label="' + (i + 1) + '"></button>';
    }
    $slider.find('.glide__bullets').append(dots);

    new Glide('#' + this.id, {
      type: 'carousel',
      perView: 1,
      peek: parseInt($slider.data('peek'), 10) || 0,
      gap: 5,
      autoplay: 6000,
      breakpoints: { 1366: { perView: 1, peek: 0, gap: 5 }, 1000: { perView: 1, peek: 0, gap: 0 } }
    }).mount();

    var open = $slider.hasClass('hero-slider__nolightbox') ? null : lightbox($slider, urls, {
      overlay: { 'class': 'slider-gallery__overlay' },
      img: { 'class': 'slider-gallery__img' },
      prev: { 'class': 'slider-gallery__prev' },
      next: { 'class': 'slider-gallery__next' },
      exit: { 'class': 'slider-gallery__exit' }
    });
    $slider.on('click', '.hero-slider__clickarea', function (e) {
      e.preventDefault();
      if (open) open(Math.max(0, urls.indexOf(this.href)));
    });
  });

  /* Clients gallery. */
  $('#gallery').each(function () {
    var $gallery = $(this);
    var urls = $gallery.find('.image a').map(function () { return this.href; }).get();
    var open = lightbox($gallery, urls, {
      overlay: { id: 'gallery-overlay' },
      prev: { id: 'gallery-prev' },
      next: { id: 'gallery-next' },
      exit: { id: 'gallery-exit' }
    });

    $gallery.find('.img-wrapper').hover(
      function () { $(this).find('.img-overlay').stop().animate({ opacity: 1 }, 333); },
      function () { $(this).find('.img-overlay').stop().animate({ opacity: 0 }, 333); }
    ).on('click', function (e) {
      e.preventDefault();
      open($(this).closest('.image').index());
    });
  });

  /* Contact forms: there is no server on GitHub Pages, so the message is handed to WhatsApp. */
  var LABELS = { fullname: 'שם', phone: 'טלפון', email: 'אימייל', interested: 'מעוניין ב' };
  $('form.js-wa-form').on('submit', function (e) {
    e.preventDefault();
    var form = this;
    var lines = [$(form).data('subject') || 'שלום נדב, פנייה מהאתר:'];
    $.each(LABELS, function (name, label) {
      if (form[name] && form[name].value) lines.push(label + ': ' + form[name].value);
    });
    if (form.msg && form.msg.value) lines.push(form.msg.value);
    window.open(WHATSAPP + '?text=' + encodeURIComponent(lines.join('\n')), '_blank', 'noopener');
  });
});
