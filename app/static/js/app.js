// Gossip Stalker - Main JavaScript File

// Global variables
let currentPage = 1;
let isLoading = false;
let autoRefreshInterval = null;

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

function initializeApp() {
    // Initialize tooltips
    initializeTooltips();
    
    // Initialize auto-refresh
    initializeAutoRefresh();
    
    // Initialize search functionality
    initializeSearch();
    
    // Initialize filters
    initializeFilters();
    
    // Initialize infinite scroll
    initializeInfiniteScroll();
    
    // Initialize real-time updates
    initializeRealTimeUpdates();
    
    // Add loading states to buttons
    initializeLoadingStates();
    
    console.log('Gossip Stalker app initialized successfully!');
}

// Tooltip initialization
function initializeTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

// Auto-refresh functionality
function initializeAutoRefresh() {
    const autoRefreshToggle = document.getElementById('autoRefreshToggle');
    if (autoRefreshToggle) {
        autoRefreshToggle.addEventListener('change', function() {
            if (this.checked) {
                startAutoRefresh();
            } else {
                stopAutoRefresh();
            }
        });
    }
}

function startAutoRefresh() {
    if (autoRefreshInterval) {
        clearInterval(autoRefreshInterval);
    }
    
    autoRefreshInterval = setInterval(function() {
        refreshCurrentPage();
    }, 30000); // Refresh every 30 seconds
    
    showNotification('Auto-refresh ativado', 'success');
}

function stopAutoRefresh() {
    if (autoRefreshInterval) {
        clearInterval(autoRefreshInterval);
        autoRefreshInterval = null;
    }
    
    showNotification('Auto-refresh desativado', 'info');
}

function refreshCurrentPage() {
    if (isLoading) return;
    
    const refreshButton = document.querySelector('.refresh-btn');
    if (refreshButton) {
        refreshButton.innerHTML = '<i class="fas fa-sync-alt fa-spin"></i> Atualizando...';
    }
    
    // Simulate page refresh without full reload
    setTimeout(function() {
        location.reload();
    }, 1000);
}

// Search functionality
function initializeSearch() {
    const searchInput = document.getElementById('searchInput');
    if (searchInput) {
        let searchTimeout;
        
        searchInput.addEventListener('input', function() {
            clearTimeout(searchTimeout);
            const query = this.value.trim();
            
            searchTimeout = setTimeout(function() {
                performSearch(query);
            }, 500); // Debounce search
        });
    }
}

function performSearch(query) {
    if (query.length < 2) {
        clearSearchResults();
        return;
    }
    
    showLoadingSpinner('searchResults');
    
    // Simulate API call
    fetch(`/api/search?q=${encodeURIComponent(query)}`)
        .then(response => response.json())
        .then(data => {
            displaySearchResults(data);
        })
        .catch(error => {
            console.error('Search error:', error);
            showNotification('Erro na busca', 'danger');
        })
        .finally(() => {
            hideLoadingSpinner('searchResults');
        });
}

function displaySearchResults(results) {
    const resultsContainer = document.getElementById('searchResults');
    if (!resultsContainer) return;
    
    if (results.length === 0) {
        resultsContainer.innerHTML = '<div class="text-center py-3"><i class="fas fa-search"></i> Nenhum resultado encontrado</div>';
        return;
    }
    
    let html = '<div class="list-group">';
    results.forEach(result => {
        html += `
            <a href="/profiles/${result.username}" class="list-group-item list-group-item-action">
                <div class="d-flex align-items-center">
                    <img src="${result.profile_pic_url || '/static/default-avatar.png'}" 
                         alt="${result.username}" 
                         class="rounded-circle me-3" 
                         width="40" height="40">
                    <div>
                        <div class="fw-bold">
                            @${result.username}
                            ${result.is_verified ? '<i class="fas fa-check-circle text-primary ms-1"></i>' : ''}
                        </div>
                        <small class="text-muted">${result.full_name || 'Nome não disponível'}</small>
                    </div>
                </div>
            </a>
        `;
    });
    html += '</div>';
    
    resultsContainer.innerHTML = html;
}

function clearSearchResults() {
    const resultsContainer = document.getElementById('searchResults');
    if (resultsContainer) {
        resultsContainer.innerHTML = '';
    }
}

// Filter functionality
function initializeFilters() {
    const filterForm = document.getElementById('filterForm');
    if (filterForm) {
        filterForm.addEventListener('submit', function(e) {
            e.preventDefault();
            applyFilters();
        });
    }
    
    // Real-time filter updates
    const filterInputs = document.querySelectorAll('.filter-input');
    filterInputs.forEach(input => {
        input.addEventListener('change', function() {
            applyFilters();
        });
    });
}

function applyFilters() {
    const formData = new FormData(document.getElementById('filterForm'));
    const params = new URLSearchParams();
    
    for (let [key, value] of formData.entries()) {
        if (value) {
            params.append(key, value);
        }
    }
    
    const url = new URL(window.location);
    url.search = params.toString();
    
    window.location = url;
}

function clearFilters() {
    const filterForm = document.getElementById('filterForm');
    if (filterForm) {
        filterForm.reset();
        
        const url = new URL(window.location);
        url.search = '';
        window.location = url;
    }
}

// Infinite scroll
function initializeInfiniteScroll() {
    const loadMoreBtn = document.getElementById('loadMoreBtn');
    if (loadMoreBtn) {
        loadMoreBtn.addEventListener('click', loadMoreContent);
    }
    
    // Auto-load on scroll
    window.addEventListener('scroll', function() {
        if (isNearBottom() && !isLoading) {
            loadMoreContent();
        }
    });
}

function isNearBottom() {
    return window.innerHeight + window.scrollY >= document.body.offsetHeight - 1000;
}

function loadMoreContent() {
    if (isLoading) return;
    
    isLoading = true;
    currentPage++;
    
    const loadMoreBtn = document.getElementById('loadMoreBtn');
    if (loadMoreBtn) {
        loadMoreBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Carregando...';
        loadMoreBtn.disabled = true;
    }
    
    const url = new URL(window.location);
    url.searchParams.set('page', currentPage);
    
    fetch(url)
        .then(response => response.text())
        .then(html => {
            const parser = new DOMParser();
            const doc = parser.parseFromString(html, 'text/html');
            const newContent = doc.querySelector('.content-container');
            
            if (newContent) {
                const currentContent = document.querySelector('.content-container');
                currentContent.appendChild(newContent);
            }
        })
        .catch(error => {
            console.error('Load more error:', error);
            showNotification('Erro ao carregar mais conteúdo', 'danger');
        })
        .finally(() => {
            isLoading = false;
            
            if (loadMoreBtn) {
                loadMoreBtn.innerHTML = '<i class="fas fa-plus"></i> Carregar Mais';
                loadMoreBtn.disabled = false;
            }
        });
}

// Real-time updates
function initializeRealTimeUpdates() {
    // Check for new events every minute
    setInterval(checkForUpdates, 60000);
}

function checkForUpdates() {
    fetch('/api/stats/summary')
        .then(response => response.json())
        .then(data => {
            updateCounters(data);
        })
        .catch(error => {
            console.error('Update check error:', error);
        });
}

function updateCounters(data) {
    // Update various counters on the page
    const counters = {
        'totalProfiles': data.total_profiles,
        'eventsToday': data.events_today,
        'totalEvents': data.total_events
    };
    
    Object.entries(counters).forEach(([id, value]) => {
        const element = document.getElementById(id);
        if (element && element.textContent !== value.toString()) {
            animateCounter(element, parseInt(element.textContent) || 0, value);
        }
    });
}

function animateCounter(element, start, end) {
    const duration = 1000;
    const startTime = performance.now();
    
    function updateCounter(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        
        const current = Math.floor(start + (end - start) * progress);
        element.textContent = current.toLocaleString();
        
        if (progress < 1) {
            requestAnimationFrame(updateCounter);
        }
    }
    
    requestAnimationFrame(updateCounter);
}

// Loading states
function initializeLoadingStates() {
    const buttons = document.querySelectorAll('.btn[data-loading-text]');
    buttons.forEach(button => {
        button.addEventListener('click', function() {
            showButtonLoading(this);
        });
    });
}

function showButtonLoading(button) {
    const originalText = button.innerHTML;
    const loadingText = button.getAttribute('data-loading-text') || 'Carregando...';
    
    button.innerHTML = `<i class="fas fa-spinner fa-spin"></i> ${loadingText}`;
    button.disabled = true;
    
    // Store original text for restoration
    button.setAttribute('data-original-text', originalText);
}

function hideButtonLoading(button) {
    const originalText = button.getAttribute('data-original-text');
    if (originalText) {
        button.innerHTML = originalText;
        button.disabled = false;
        button.removeAttribute('data-original-text');
    }
}

// Utility functions
function showLoadingSpinner(containerId) {
    const container = document.getElementById(containerId);
    if (container) {
        container.innerHTML = '<div class="text-center py-4"><div class="loading-spinner"></div></div>';
    }
}

function hideLoadingSpinner(containerId) {
    const container = document.getElementById(containerId);
    if (container) {
        container.innerHTML = '';
    }
}

function showNotification(message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
    notification.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
    notification.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(notification);
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        if (notification.parentNode) {
            notification.remove();
        }
    }, 5000);
}

function formatNumber(num) {
    if (num >= 1000000) {
        return (num / 1000000).toFixed(1) + 'M';
    } else if (num >= 1000) {
        return (num / 1000).toFixed(1) + 'K';
    }
    return num.toString();
}

function formatDate(dateString) {
    const date = new Date(dateString);
    const now = new Date();
    const diff = now - date;
    
    const minutes = Math.floor(diff / 60000);
    const hours = Math.floor(diff / 3600000);
    const days = Math.floor(diff / 86400000);
    
    if (minutes < 1) {
        return 'Agora mesmo';
    } else if (minutes < 60) {
        return `${minutes} min atrás`;
    } else if (hours < 24) {
        return `${hours}h atrás`;
    } else if (days < 7) {
        return `${days}d atrás`;
    } else {
        return date.toLocaleDateString('pt-BR');
    }
}

function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(() => {
        showNotification('Copiado para a área de transferência!', 'success');
    }).catch(err => {
        console.error('Erro ao copiar:', err);
        showNotification('Erro ao copiar', 'danger');
    });
}

function shareUrl(url, title) {
    if (navigator.share) {
        navigator.share({
            title: title,
            url: url
        }).catch(err => {
            console.error('Erro ao compartilhar:', err);
        });
    } else {
        copyToClipboard(url);
    }
}

// Export functions for global use
window.GossipStalker = {
    refreshCurrentPage,
    performSearch,
    applyFilters,
    clearFilters,
    showNotification,
    formatNumber,
    formatDate,
    copyToClipboard,
    shareUrl,
    showButtonLoading,
    hideButtonLoading
};