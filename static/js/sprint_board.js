/** Change task status using a menu. Dragging belongs to Backlog Management. */
document.addEventListener('DOMContentLoaded', () => {
    const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value;
    document.querySelectorAll('.task-status-select').forEach((select) => {
        select.addEventListener('change', async () => {
            const previousStatus = select.dataset.currentStatus;
            select.disabled = true;
            const data = new FormData();
            data.append('status', select.value);
            try {
                const response = await fetch(select.dataset.url, {
                    method: 'POST', headers: { 'X-CSRFToken': csrfToken }, body: data,
                });
                if (response.redirected) {
                    window.location.assign(response.url);
                    return;
                }
                const result = await response.json();
                if (!response.ok || !result.ok) {
                    throw new Error(Object.values(result.errors || {}).flat().join(' ') || 'Unable to update task status.');
                }
                window.location.reload();
            } catch (error) {
                select.value = previousStatus;
                select.disabled = false;
                alert(error.message || 'Unable to update task status. Please try again.');
            }
        });
    });
});
