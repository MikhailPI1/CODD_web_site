// Global constants
const FASTAPI_BASE_URL = "http://localhost:8000";

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Auto-dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            if (alert) {
                const bsAlert = new bootstrap.Alert(alert);
                bsAlert.close();
            }
        }, 5000);
    });

    // File upload handling
    const fileInputs = document.querySelectorAll('input[type="file"]');
    fileInputs.forEach(input => {
        input.addEventListener('change', function() {
            const fileName = this.files[0]?.name || 'Файл не выбран';
            const label = this.nextElementSibling;
            if (label && label.classList.contains('custom-file-label')) {
                label.textContent = fileName;
            }
        });
    });

    // Drag and drop for file upload
    const uploadAreas = document.querySelectorAll('.upload-area');
    uploadAreas.forEach(area => {
        area.addEventListener('dragover', function(e) {
            e.preventDefault();
            this.classList.add('dragover');
        });

        area.addEventListener('dragleave', function(e) {
            e.preventDefault();
            this.classList.remove('dragover');
        });

        area.addEventListener('drop', function(e) {
            e.preventDefault();
            this.classList.remove('dragover');
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                const fileInput = this.querySelector('input[type="file"]');
                if (fileInput) {
                    fileInput.files = files;
                    fileInput.dispatchEvent(new Event('change'));
                }
            }
        });
    });

    // Search functionality for documents table
    const searchInput = document.getElementById('searchInput');
    if (searchInput) {
        searchInput.addEventListener('input', function() {
            const searchTerm = this.value.toLowerCase();
            const rows = document.querySelectorAll('#documentsTable tbody tr, .table tbody tr');
            
            rows.forEach(row => {
                const text = row.textContent.toLowerCase();
                if (text.includes(searchTerm)) {
                    row.style.display = '';
                } else {
                    row.style.display = 'none';
                }
            });
        });
    }

    // Theme switcher
    const themeToggle = document.getElementById('themeToggle');
    if (themeToggle) {
        themeToggle.addEventListener('click', function() {
            const html = document.documentElement;
            const currentTheme = html.getAttribute('data-bs-theme');
            const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
            
            html.setAttribute('data-bs-theme', newTheme);
            localStorage.setItem('theme', newTheme);
            
            this.innerHTML = newTheme === 'dark' ? 
                '<i class="fas fa-sun me-2"></i>Светлая тема' : 
                '<i class="fas fa-moon me-2"></i>Темная тема';
            
            // Update badge color
            const badges = document.querySelectorAll('.badge');
            badges.forEach(badge => {
                if (badge.classList.contains('bg-dark')) {
                    badge.classList.remove('bg-dark');
                    badge.classList.add('bg-secondary');
                } else if (badge.classList.contains('bg-secondary')) {
                    badge.classList.remove('bg-secondary');
                    badge.classList.add('bg-dark');
                }
            });
        });

        // Load saved theme
        const savedTheme = localStorage.getItem('theme') || 'dark';
        document.documentElement.setAttribute('data-bs-theme', savedTheme);
        
        // Update toggle button text
        if (savedTheme === 'light') {
            themeToggle.innerHTML = '<i class="fas fa-moon me-2"></i>Темная тема';
        }
    }

    // Statistics chart
    const statsCtx = document.getElementById('statsChart');
    if (statsCtx) {
        fetch('/api/documents/stats')
            .then(response => response.json())
            .then(data => {
                if (!data.error) {
                    new Chart(statsCtx, {
                        type: 'doughnut',
                        data: {
                            labels: ['Всего документов', 'Общий размер (MB)', 'Недавние загрузки'],
                            datasets: [{
                                data: [data.total, Math.round(data.total_size / (1024*1024)), data.recent_uploads || 0],
                                backgroundColor: [
                                    'rgba(102, 126, 234, 0.8)',
                                    'rgba(79, 172, 254, 0.8)',
                                    'rgba(240, 147, 251, 0.8)'
                                ],
                                borderWidth: 2,
                                borderColor: '#2d3748'
                            }]
                        },
                        options: {
                            responsive: true,
                            maintainAspectRatio: false,
                            plugins: {
                                legend: {
                                    position: 'bottom',
                                    labels: {
                                        color: '#e9ecef',
                                        font: {
                                            size: 12
                                        },
                                        padding: 20
                                    }
                                },
                                tooltip: {
                                    callbacks: {
                                        label: function(context) {
                                            let label = context.label || '';
                                            if (label) {
                                                label += ': ';
                                            }
                                            label += context.parsed;
                                            return label;
                                        }
                                    }
                                }
                            }
                        }
                    });
                }
            })
            .catch(error => {
                console.error('Error loading stats:', error);
            });
    }

    // Document preview modal
    const previewModal = document.getElementById('previewModal');
    if (previewModal) {
        previewModal.addEventListener('show.bs.modal', function(event) {
            const button = event.relatedTarget;
            const documentId = button.getAttribute('data-document-id');
            const documentName = button.getAttribute('data-document-name');
            
            const modalTitle = previewModal.querySelector('.modal-title');
            const modalBody = previewModal.querySelector('.modal-body');
            
            modalTitle.textContent = documentName;
            modalBody.innerHTML = `
                <div class="text-center py-4">
                    <i class="fas fa-file fa-4x text-primary mb-3"></i>
                    <p class="text-muted mb-3">Предпросмотр документа</p>
                    <div class="d-flex gap-2 justify-content-center">
                        <a href="${FASTAPI_BASE_URL}/documents/download/${documentId}" 
                           class="btn btn-primary" download>
                            <i class="fas fa-download me-2"></i>Скачать
                        </a>
                        <button type="button" class="btn btn-outline-secondary" data-bs-dismiss="modal">
                            Закрыть
                        </button>
                    </div>
                </div>
            `;
        });
    }

    // Auto-refresh dashboard data every 30 seconds
    if (window.location.pathname === '/dashboard') {
        setInterval(() => {
            fetch('/api/documents/stats')
                .then(response => response.json())
                .then(data => {
                    if (!data.error) {
                        // Update stats cards
                        const statNumbers = document.querySelectorAll('.stat-number');
                        if (statNumbers.length >= 3) {
                            statNumbers[0].textContent = data.total;
                            statNumbers[1].textContent = Math.round(data.total_size / (1024*1024));
                            statNumbers[3].textContent = data.recent_uploads || 0;
                        }
                    }
                })
                .catch(error => console.error('Error refreshing stats:', error));
        }, 30000);
    }

    // Form validation enhancements
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            const submitBtn = this.querySelector('button[type="submit"]');
            if (submitBtn) {
                const originalText = submitBtn.innerHTML;
                submitBtn.innerHTML = '<span class="loading"></span> Обработка...';
                submitBtn.disabled = true;
                
                // Re-enable after 10 seconds if still disabled
                setTimeout(() => {
                    if (submitBtn.disabled) {
                        submitBtn.innerHTML = originalText;
                        submitBtn.disabled = false;
                    }
                }, 10000);
            }
        });
    });
});

// Utility functions
const DocManager = {
    // Format file size
    formatFileSize: function(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    },

    // Format date
    formatDate: function(dateString) {
        if (!dateString) return 'Неизвестно';
        const date = new Date(dateString);
        return date.toLocaleDateString('ru-RU') + ' ' + date.toLocaleTimeString('ru-RU', {
            hour: '2-digit',
            minute: '2-digit'
        });
    },

    // Confirm dialog with custom styling
    confirmAction: function(message, callback) {
        if (confirm(message)) {
            if (typeof callback === 'function') {
                callback();
            }
        }
    },

    // Show notification
    showNotification: function(message, type = 'info') {
        const alertClass = {
            'success': 'alert-success',
            'error': 'alert-danger',
            'warning': 'alert-warning',
            'info': 'alert-info'
        }[type] || 'alert-info';

        const alertDiv = document.createElement('div');
        alertDiv.className = `alert ${alertClass} alert-dismissible fade show`;
        alertDiv.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;

        const container = document.querySelector('.container-fluid') || document.querySelector('.container');
        if (container) {
            container.insertBefore(alertDiv, container.firstChild);
        }

        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (alertDiv.parentNode) {
                const bsAlert = new bootstrap.Alert(alertDiv);
                bsAlert.close();
            }
        }, 5000);
    }
};