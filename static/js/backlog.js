/**
 * AgileFlow Backlog Client Interactivity (US15-18)
 * FIT2101 - Project Pulse
 * Handles:
 * - Sort dropdown auto-submit
 * - List <-> Card view toggle
 * - Drag & Drop backlog tasks into Active Sprint in the left sidebar (US-15)
 */

document.addEventListener('DOMContentLoaded', () => {
    const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value || getCookie('csrftoken');

    // 1. Sort Dropdown Auto Submit
    const sortDropdown = document.getElementById('sortSelect');
    const filterForm = document.getElementById('filterForm');

    if (sortDropdown && filterForm) {
        sortDropdown.addEventListener('change', () => {
            filterForm.submit();
        });
    }

    // 2. View Toggle Switch (List <-> Card)
    const viewToggle = document.getElementById('viewToggle');
    const labelCard = document.getElementById('viewLabelCard');
    const listViewContainers = document.querySelectorAll('.list-view-container');
    const cardViewContainers = document.querySelectorAll('.card-view-container');

    if (viewToggle) {
        const viewStorageKey = 'agileflow.backlog.view';
        const applyView = (isCardView) => {
            viewToggle.checked = isCardView;
            listViewContainers.forEach(container => container.style.display = isCardView ? 'none' : 'block');
            cardViewContainers.forEach(container => container.style.display = isCardView ? 'block' : 'none');
            if (labelCard) labelCard.classList.toggle('active', isCardView);
        };

        let savedView = 'list';
        try {
            savedView = sessionStorage.getItem(viewStorageKey) || 'list';
        } catch {
            // Storage unavailable
        }
        applyView(savedView === 'card');

        viewToggle.addEventListener('change', () => {
            applyView(viewToggle.checked);
            try {
                sessionStorage.setItem(viewStorageKey, viewToggle.checked ? 'card' : 'list');
            } catch {
                // Storage restrictions
            }
        });
    }

    // 3. Drag & Drop Backlog Tasks into Sprints (US-15)
    let draggedTaskId = null;

    document.querySelectorAll('.backlog-task-row, .task-card').forEach((taskEl) => {
        taskEl.addEventListener('dragstart', (e) => {
            draggedTaskId = taskEl.dataset.taskId;
            taskEl.classList.add('is-dragging');
            e.dataTransfer.effectAllowed = 'move';
            e.dataTransfer.setData('text/plain', draggedTaskId);

            // Highlight active sprint cards
            document.querySelectorAll('.sprint-item-card[data-status="active"]').forEach((card) => {
                card.classList.add('sprint-drop-active');
            });
        });

        taskEl.addEventListener('dragend', () => {
            taskEl.classList.remove('is-dragging');
            document.querySelectorAll('.sprint-item-card').forEach((card) => {
                card.classList.remove('sprint-drop-active', 'sprint-drop-hover');
            });
            draggedTaskId = null;
        });
    });

    document.querySelectorAll('.sprint-item-card').forEach((sprintCard) => {
        sprintCard.addEventListener('dragover', (e) => {
            e.preventDefault();
            e.dataTransfer.dropEffect = 'move';
            sprintCard.classList.add('sprint-drop-hover');
        });

        sprintCard.addEventListener('dragleave', (e) => {
            if (!sprintCard.contains(e.relatedTarget)) {
                sprintCard.classList.remove('sprint-drop-hover');
            }
        });

        sprintCard.addEventListener('drop', (e) => {
            e.preventDefault();
            sprintCard.classList.remove('sprint-drop-hover', 'sprint-drop-active');

            const taskId = draggedTaskId || e.dataTransfer.getData('text/plain');
            const sprintId = sprintCard.dataset.sprintId;
            const sprintStatus = sprintCard.dataset.status;

            if (!taskId || !sprintId) return;

            if (sprintStatus !== 'active') {
                alert('Tasks can only be moved into an active Sprint. Only one active sprint is allowed at a time.');
                return;
            }

            const formData = new FormData();
            formData.append('sprint_id', sprintId);

            fetch(`/tasks/${taskId}/move/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': csrfToken,
                },
                body: formData,
            })
                .then((res) => res.json())
                .then((data) => {
                    if (data.ok) {
                        // Reload or dynamically update
                        window.location.reload();
                    } else {
                        alert('Could not move task: ' + (data.errors?.sprint_id || 'Validation error'));
                    }
                })
                .catch((err) => {
                    console.error('Move task request failed:', err);
                    alert('Network error moving task.');
                });
        });
    });

    // 4. Sprint Status Dropdown Handler (US-18)
    document.querySelectorAll('.sprint-status-option').forEach((optionBtn) => {
        optionBtn.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();

            const sprintId = optionBtn.dataset.sprintId;
            const newStatus = optionBtn.dataset.status;
            const sprintCard = optionBtn.closest('.sprint-item-card');
            const dropdownBtn = sprintCard?.querySelector('.sprint-status-btn');

            if (!sprintId || !newStatus || !dropdownBtn) return;

            const currentStatus = sprintCard.dataset.status;
            if (currentStatus === newStatus) return;

            const formData = new FormData();
            formData.append('status', newStatus);

            fetch(`/sprints/${sprintId}/status/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': csrfToken,
                },
                body: formData,
            })
                .then(async (res) => {
                    const data = await res.json();
                    if (!res.ok || !data.ok) {
                        const errorMsg = data.errors?.status?.[0] || data.errors?.non_field_errors?.[0] || 'Unable to update sprint status.';
                        alert(errorMsg);
                        return;
                    }

                    // Reload page so sprint list and active sprint constraints update cleanly
                    window.location.reload();
                })
                .catch((err) => {
                    console.error('Sprint status update error:', err);
                    alert('Network error updating sprint status.');
                });
        });
    });

    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === name + '=') {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }
});
