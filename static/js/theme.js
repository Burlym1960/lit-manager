/** Lit Manager — Theme, dark mode, search autocomplete */

(function () {
    const STORAGE_KEY = 'lit-manager-theme';

    function applyTheme(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        localStorage.setItem(STORAGE_KEY, theme);
        const icon = document.getElementById('theme-icon');
        if (icon) {
            icon.className = theme === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-fill';
        }
    }

    function initTheme() {
        const saved = localStorage.getItem(STORAGE_KEY);
        const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
        applyTheme(saved || (prefersDark ? 'dark' : 'light'));
    }

    document.addEventListener('DOMContentLoaded', function () {
        initTheme();

        const toggle = document.getElementById('theme-toggle');
        if (toggle) {
            toggle.addEventListener('click', function () {
                const current = document.documentElement.getAttribute('data-theme');
                applyTheme(current === 'dark' ? 'light' : 'dark');
            });
        }

        // Search autocomplete
        const searchInputs = document.querySelectorAll('[data-autocomplete="search"]');
        searchInputs.forEach(function (input) {
            let timer;
            const dropdown = input.closest('.search-autocomplete-wrap')?.querySelector('.autocomplete-dropdown');
            if (!dropdown) return;

            input.addEventListener('input', function () {
                clearTimeout(timer);
                const q = this.value.trim();
                if (q.length < 2) { dropdown.classList.remove('show'); return; }
                timer = setTimeout(async function () {
                    const res = await fetch('/api/search/autocomplete/?q=' + encodeURIComponent(q));
                    const data = await res.json();
                    dropdown.innerHTML = data.results.map(function (r) {
                        return '<a class="autocomplete-item d-block text-decoration-none" href="' + r.url + '">' +
                            '<strong>' + r.title + '</strong><br><small class="text-muted">' + r.author + '</small></a>';
                    }).join('') || '<div class="autocomplete-item text-muted">No results</div>';
                    dropdown.classList.add('show');
                }, 250);
            });

            document.addEventListener('click', function (e) {
                if (!input.contains(e.target) && !dropdown.contains(e.target)) {
                    dropdown.classList.remove('show');
                }
            });
        });

        // Animated counters
        document.querySelectorAll('[data-count]').forEach(function (el) {
            const target = parseInt(el.dataset.count, 10) || 0;
            if (typeof animateNumber === 'function') animateNumber(el, target);
        });

        // Auto-dismiss toasts
        document.querySelectorAll('.message-toast').forEach(function (toast) {
            if (toast.classList.contains('alert-success')) {
                setTimeout(function () {
                    bootstrap.Alert.getOrCreateInstance(toast)?.close();
                }, 5000);
            }
        });
    });
})();

function animateNumber(el, target, duration) {
    duration = duration || 1200;
    const start = performance.now();
    function step(now) {
        const progress = Math.min((now - start) / duration, 1);
        el.textContent = Math.floor(progress * target);
        if (progress < 1) requestAnimationFrame(step);
        else el.textContent = target;
    }
    requestAnimationFrame(step);
}
