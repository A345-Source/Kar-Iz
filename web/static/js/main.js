/* =============================================================================
   KarIZ — Ana JavaScript Dosyasi (web/static/js/main.js)
   ============================================================================= */

document.addEventListener('DOMContentLoaded', function() {
    const hamburger = document.getElementById('hamburger');
    const navLinks = document.getElementById('navLinks');

    if (hamburger && navLinks) {
        hamburger.addEventListener('click', function() {
            navLinks.classList.toggle('open');
        });
    }
});
