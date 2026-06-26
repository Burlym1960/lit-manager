// Lit Manager - Main JavaScript
// Handles interactivity, animations, and UI enhancements

document.addEventListener('DOMContentLoaded', function() {
    initializeTooltips();
    initializeAnimations();
    handleMessages();
    initializeForms();
    initializeCounters();
});

/**
 * Animate dashboard stat counters on page load
 */
function initializeCounters() {
    document.querySelectorAll('.stat-number[data-count]').forEach(function(el) {
        const target = parseInt(el.dataset.count, 10) || 0;
        if (typeof animateNumber === 'function') {
            animateNumber(el, target);
        }
    });
}

/**
 * Initialize Bootstrap tooltips
 */
function initializeTooltips() {
    const tooltipTriggerList = [].slice.call(
        document.querySelectorAll('[data-bs-toggle="tooltip"]')
    );
    tooltipTriggerList.map(function(tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

/**
 * Initialize scroll animations
 */
function initializeAnimations() {
    // Animate elements on scroll
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };
    
    const observer = new IntersectionObserver(function(entries) {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.style.opacity = '1';
                entry.target.style.transform = 'translateY(0)';
            }
        });
    }, observerOptions);
    
    document.querySelectorAll('.card, .book-card, .stat-card').forEach(el => {
        el.style.opacity = '0';
        el.style.transform = 'translateY(20px)';
        el.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
        observer.observe(el);
    });
}

/**
 * Handle message auto-dismiss
 */
function handleMessages() {
    const messages = document.querySelectorAll('.message-toast');
    messages.forEach(msg => {
        // Auto-dismiss success messages after 5 seconds
        if (msg.classList.contains('alert-success')) {
            setTimeout(() => {
                const alert = new bootstrap.Alert(msg);
                alert.close();
            }, 5000);
        }
    });
}

/**
 * Initialize form handlers
 */
function initializeForms() {
    // Form validation feedback
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            if (!form.checkValidity()) {
                e.preventDefault();
                e.stopPropagation();
            }
            form.classList.add('was-validated');
        });
    });
    
    // Add character count to textareas
    document.querySelectorAll('textarea').forEach(textarea => {
        const maxLength = textarea.getAttribute('maxlength');
        if (maxLength) {
            const counter = document.createElement('small');
            counter.className = 'form-text d-block mt-2';
            counter.textContent = `0 / ${maxLength} characters`;
            textarea.parentNode.insertBefore(counter, textarea.nextSibling);
            
            textarea.addEventListener('input', function() {
                counter.textContent = `${this.value.length} / ${maxLength} characters`;
            });
        }
    });
}

/**
 * Animate numbers from 0 to target value
 */
function animateNumber(element, target, duration = 1000) {
    const start = 0;
    const increment = target / (duration / 16);
    let current = start;
    
    const timer = setInterval(() => {
        current += increment;
        if (current >= target) {
            element.textContent = target;
            clearInterval(timer);
        } else {
            element.textContent = Math.floor(current);
        }
    }, 16);
}

/**
 * Search highlighting
 */
function highlightSearchTerms(query) {
    if (!query) return;
    
    const regex = new RegExp(`(${query})`, 'gi');
    document.querySelectorAll('.book-card-title, .book-card-author').forEach(el => {
        if (el.textContent.match(regex)) {
            el.innerHTML = el.textContent.replace(regex, '<mark>$1</mark>');
        }
    });
}

/**
 * Handle smooth scroll for anchor links
 */
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function(e) {
        e.preventDefault();
        const target = document.querySelector(this.getAttribute('href'));
        if (target) {
            target.scrollIntoView({ behavior: 'smooth' });
        }
    });
});

/**
 * Handle hover effects on book cards
 */
document.querySelectorAll('.book-card').forEach(card => {
    card.addEventListener('mouseenter', function() {
        this.style.transform = 'translateY(-8px)';
    });
    
    card.addEventListener('mouseleave', function() {
        this.style.transform = 'translateY(0)';
    });
});

/**
 * Format dates to readable format
 */
function formatDate(dateString) {
    const options = { year: 'numeric', month: 'long', day: 'numeric' };
    return new Date(dateString).toLocaleDateString('en-US', options);
}

/**
 * Copy to clipboard functionality
 */
function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(() => {
        showNotification('Copied to clipboard!', 'success');
    }).catch(err => {
        showNotification('Failed to copy', 'error');
    });
}

/**
 * Show toast notification
 */
function showNotification(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show message-toast`;
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    const container = document.querySelector('.messages-container') || 
                      document.body.insertBefore(document.createElement('div'), document.body.firstChild);
    container.className = 'messages-container';
    container.appendChild(alertDiv);
    
    // Auto-dismiss
    setTimeout(() => {
        const alert = new bootstrap.Alert(alertDiv);
        alert.close();
    }, 5000);
}

/**
 * Handle lazy loading of images
 */
if ('IntersectionObserver' in window) {
    const imageObserver = new IntersectionObserver((entries, observer) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                const img = entry.target;
                if (img.dataset.src) {
                    img.src = img.dataset.src;
                    img.removeAttribute('data-src');
                }
                observer.unobserve(img);
            }
        });
    });
    
    document.querySelectorAll('img[data-src]').forEach(img => {
        imageObserver.observe(img);
    });
}
