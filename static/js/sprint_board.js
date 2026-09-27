/**
 * AgileFlow Sprint Board Interactivity (US15-18)
 * Handles:
 * - Kanban drag-and-drop between columns (Not Started, Active, Completed)
 * - List view task status menu dropdown updates
 * - Kanban / List view toggle switch with saved preference
 */

document.addEventListener('DOMContentLoaded', () => {
    const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value || getCookie('csrftoken');

    /* =========================================================
       1. View Toggle Switch (US-17: Kanban <-> List View)
       ========================================================= */
    const viewToggle = document.getElementById('sprintViewToggle');
    const kanbanView = document.getElementById('kanbanView');
    const listView = document.getElementById('sprintListView');

    if (viewToggle && kanbanView && listView) {
        viewToggle.addEventListener('change', () => {
            const isList = viewToggle.checked;
            kanbanView.style.display = isList ? 'none' : 'grid';
            listView.style.display = isList ? 'block' : 'none';

            const sprintId = viewToggle.dataset.sprintId;
            if (sprintId) {
                const formData = new FormData();
                formData.append('view_mode', isList ? 'list' : 'kanban');

                fetch(`/sprints/${sprintId}/board/view/`, {
                    method: 'POST',
                    headers: {
                        'X-CSRFToken': csrfToken,
                    },
                    body: formData,
                }).catch((err) => console.error('Failed to save view preference:', err));
            }
        });
    }

    /* =========================================================
       2. List View Status Selection Menu (US-16)
       ========================================================= */
    document.querySelectorAll('.task-status-option').forEach((button) => {
        button.addEventListener('click', (e) => {
            e.preventDefault();
            const taskId = button.dataset.taskId;
            const newStatus = button.dataset.newStatus;

            updateTaskStatus(taskId, newStatus, () => {
                window.location.reload();
            });
        });
    });

    /* =========================================================
       3. Kanban Drag and Drop (US-16)
       ========================================================= */
    let draggedCard = null;

    // Attach drag events to all cards
    document.querySelectorAll('.sticky-task-card').forEach((card) => {
        card.addEventListener('dragstart', (e) => {
            draggedCard = card;
            card.classList.add('is-dragging');
            e.dataTransfer.effectAllowed = 'move';
            e.dataTransfer.setData('text/plain', card.dataset.taskId);
        });

        card.addEventListener('dragend', () => {
            card.classList.remove('is-dragging');
            document.querySelectorAll('.kanban-column-box').forEach((col) => col.classList.remove('drag-over'));
            draggedCard = null;
        });
    });

    // Attach drop events to all 3 columns
    document.querySelectorAll('.kanban-column-box').forEach((column) => {
        column.addEventListener('dragover', (e) => {
            e.preventDefault();
            e.dataTransfer.dropEffect = 'move';
            column.classList.add('drag-over');
        });

        column.addEventListener('dragleave', (e) => {
            if (!column.contains(e.relatedTarget)) {
                column.classList.remove('drag-over');
            }
        });

        column.addEventListener('drop', (e) => {
            e.preventDefault();
            column.classList.remove('drag-over');

            if (!draggedCard) return;

            const taskId = draggedCard.dataset.taskId;
            const targetStatus = column.dataset.status;
            const currentStatus = draggedCard.dataset.status;

            if (targetStatus === currentStatus) return;

            const targetContainer = column.querySelector('.kanban-tasks-container');
            const placeholder = targetContainer.querySelector('.empty-placeholder');
            if (placeholder) placeholder.remove();

            targetContainer.appendChild(draggedCard);
            draggedCard.dataset.status = targetStatus;

            // Update badge color inside card
            const badge = draggedCard.querySelector('.sticky-task-meta .badge:nth-child(2)');
            if (badge) {
                if (targetStatus === 'completed') {
                    badge.className = 'badge bg-success text-white rounded-pill px-2';
                } else if (targetStatus === 'in_progress') {
                    badge.className = 'badge bg-warning text-dark rounded-pill px-2';
                } else {
                    badge.className = 'badge bg-secondary text-white rounded-pill px-2';
                }
            }

            updateColumnCounts();

            // Send AJAX update
            updateTaskStatus(taskId, targetStatus);
        });
    });

    function updateTaskStatus(taskId, newStatus, callback) {
        const formData = new FormData();
        formData.append('status', newStatus);

        fetch(`/tasks/${taskId}/sprint-status/`, {
            method: 'POST',
            headers: {
                'X-CSRFToken': csrfToken,
            },
            body: formData,
        })
            .then((res) => res.json())
            .then((data) => {
                if (!data.ok) {
                    alert('Could not update task status: ' + (data.errors?.task || data.errors?.status || 'Unknown error'));
                    window.location.reload();
                } else if (callback) {
                    callback(data);
                }
            })
            .catch((err) => {
                console.error('Task status update failed:', err);
                if (callback) callback();
            });
    }

    function updateColumnCounts() {
        document.querySelectorAll('.kanban-column-box').forEach((col) => {
            const count = col.querySelectorAll('.sticky-task-card').length;
            const badge = col.querySelector('.column-count');
            if (badge) badge.textContent = count;
        });
    }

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