// main.js — Sports Day Registration System
// Auto-dismiss flash messages after 5 seconds

document.addEventListener('DOMContentLoaded', function () {
    // Flash message auto-dismiss
    const flashes = document.querySelectorAll('.flash-message');
    flashes.forEach(function (el) {
        setTimeout(function () {
            el.style.opacity = '0';
            el.style.transform = 'translateX(50px) scale(0.95)';
            setTimeout(function () { el.remove(); }, 400);
        }, 5000);
    });

    // Flash close button
    document.querySelectorAll('.flash-close').forEach(function (btn) {
        btn.addEventListener('click', function () {
            const msg = btn.closest('.flash-message');
            msg.style.opacity = '0';
            msg.style.transform = 'translateX(50px) scale(0.95)';
            setTimeout(function () { msg.remove(); }, 400);
        });
    });

    // Confirm delete actions
    document.querySelectorAll('.confirm-delete').forEach(function (form) {
        form.addEventListener('submit', function (e) {
            if (!confirm('Are you sure you want to delete this? This action cannot be undone.')) {
                e.preventDefault();
            }
        });
    });

    // Confirm cancel actions
    document.querySelectorAll('.confirm-cancel').forEach(function (form) {
        form.addEventListener('submit', function (e) {
            if (!confirm('Are you sure you want to cancel this registration?')) {
                e.preventDefault();
            }
        });
    });

    // Scroll Animation Observer (Fade In)
    const observerOptions = {
        root: null,
        rootMargin: '0px',
        threshold: 0.15
    };

    const observer = new IntersectionObserver((entries, observer) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('is-visible');
                observer.unobserve(entry.target); // Only animate once
            }
        });
    }, observerOptions);

    // Add fade-in classes to cards and sections dynamically, THEN observe
    document.querySelectorAll('.card, .stat-card, .form-group').forEach((el, index) => {
        if (!el.closest('.hero-section')) { // Skip hero section as it has custom animation
            el.classList.add('fade-in-section');
            if (index < 5) el.style.transitionDelay = `${index * 0.1}s`;
        }
    });

    // Now observe all elements with fade-in-section class
    document.querySelectorAll('.fade-in-section').forEach((section) => {
        observer.observe(section);
    });
});
