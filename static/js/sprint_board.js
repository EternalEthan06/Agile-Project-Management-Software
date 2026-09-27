document.addEventListener('DOMContentLoaded', () => {

    /* =========================================
       US-17: Kanban / List View Toggle
       ========================================= */

    const viewToggle = document.getElementById('sprintViewToggle');
    const kanbanView = document.getElementById('kanbanView');
    const listView = document.getElementById('sprintListView');

    if (viewToggle && kanbanView && listView) {

        const applyView = (isListView) => {
            kanbanView.style.display = isListView ? 'none' : 'grid';
            listView.style.display = isListView ? 'block' : 'none';
        };

        applyView(false);

        viewToggle.addEventListener('change', () => {
            applyView(viewToggle.checked);
        });
    }


    /* =========================================
       US-16: Manage Sprint Task Status
       ========================================= */

    const statusSelects =
        document.querySelectorAll('.task-status-select');

    statusSelects.forEach((select) => {

        select.addEventListener('change', () => {

            const newStatus = select.value;

            const taskCard =
                select.closest('.sprint-task-card');

            if (!taskCard) {
                return;
            }

            /*
             * Update the status stored on the task card.
             */
            taskCard.dataset.status = newStatus;

            /*
             * Update the status text next to the story points.
             */
            const metaElements =
                taskCard.querySelectorAll('.sprint-task-meta span');

            if (metaElements.length >= 2) {
                metaElements[1].textContent =
                    formatStatus(newStatus);
            }

            /*
             * Move the task card to the correct Kanban column.
             */
            moveTaskToStatusColumn(taskCard, newStatus);

            /*
             * Update the numbers shown in each column.
             */
            updateColumnCounts();

            console.log(
                `Task ${taskCard.dataset.taskId} status changed to ${newStatus}`
            );
        });
    });


    /*
     * Convert status values into readable text.
     */
    function formatStatus(status) {

        const statusNames = {
            'not_started': 'Not Started',
            'in_progress': 'In Progress',
            'completed': 'Completed'
        };

        return statusNames[status] || status;
    }


    /*
     * Move a task card to the correct Kanban column.
     */
    function moveTaskToStatusColumn(taskCard, status) {

        const columnMap = {
            'not_started': 'notStartedTasks',
            'in_progress': 'inProgressTasks',
            'completed': 'completedTasks'
        };

        const targetListId = columnMap[status];

        if (!targetListId) {
            return;
        }

        const targetList =
            document.getElementById(targetListId);

        if (!targetList) {
            return;
        }

        targetList.appendChild(taskCard);
    }


    /*
     * Update Kanban column counts.
     */
    function updateColumnCounts() {

        const notStartedTasks =
            document.querySelectorAll(
                '#notStartedTasks .sprint-task-card'
            ).length;

        const inProgressTasks =
            document.querySelectorAll(
                '#inProgressTasks .sprint-task-card'
            ).length;

        const completedTasks =
            document.querySelectorAll(
                '#completedTasks .sprint-task-card'
            ).length;

        const notStartedCount =
            document.getElementById('notStartedCount');

        const inProgressCount =
            document.getElementById('inProgressCount');

        const completedCount =
            document.getElementById('completedCount');

        if (notStartedCount) {
            notStartedCount.textContent = notStartedTasks;
        }

        if (inProgressCount) {
            inProgressCount.textContent = inProgressTasks;
        }

        if (completedCount) {
            completedCount.textContent = completedTasks;
        }
    }


    /* =========================================
       US-18: Manage Sprint Time Worked
       ========================================= */

    const timeInputs =
        document.querySelectorAll('.time-worked-input');

    timeInputs.forEach((input) => {

        input.addEventListener('change', () => {

            const taskCard =
                input.closest('.sprint-task-card');

            if (!taskCard) {
                return;
            }

            const taskId =
                taskCard.dataset.taskId;

            const timeWorked =
                input.value.trim();

            /*
             * Accept formats such as:
             * 2h
             * 30m
             * 2h 30m
             * 0h 0m
             */
            const timePattern =
                /^(?:(\d+)\s*h)?\s*(?:(\d+)\s*m)?$/i;

            const match =
                timeWorked.match(timePattern);

            /*
             * Reject empty or invalid input.
             */
            if (
                !match ||
                (!match[1] && !match[2])
            ) {
                alert(
                    'Please enter time in a format such as 2h 30m.'
                );

                input.focus();
                return;
            }

            const hours =
                match[1] ? parseInt(match[1], 10) : 0;

            const minutes =
                match[2] ? parseInt(match[2], 10) : 0;

            /*
             * Minutes must be between 0 and 59.
             */
            if (minutes >= 60) {
                alert(
                    'Minutes must be between 0 and 59.'
                );

                input.focus();
                return;
            }

            /*
             * Use one consistent format.
             */
            const formattedTime =
                `${hours}h ${minutes}m`;

            input.value = formattedTime;

            /*
             * Update the same task in List View.
             */
            updateListViewTime(
                taskId,
                formattedTime
            );

            /*
             * Frontend only for now.
             * Backend integration will save this
             * value to the database later.
             */
            console.log(
                `Task ${taskId} time worked changed to ${formattedTime}`
            );
        });
    });


    /*
     * Update Time Worked in List View
     * for the same task.
     */
    function updateListViewTime(taskId, formattedTime) {

        const listRows =
            document.querySelectorAll(
                '#sprintListBody tr'
            );

        listRows.forEach((row) => {

            const moveButton =
                row.querySelector(
                    '[data-action="list-move"]'
                );

            if (!moveButton) {
                return;
            }

            if (moveButton.dataset.taskId === taskId) {

                /*
                 * Time Worked is the 7th column.
                 */
                const timeCell =
                    row.children[6];

                if (timeCell) {
                    timeCell.textContent =
                        formattedTime;
                }
            }
        });
    }


    /* =========================================
       US-15: Move Tasks
       ========================================= */

    const moveButtons =
        document.querySelectorAll(
            '[data-action="move"]'
        );

    moveButtons.forEach((button) => {

        button.addEventListener('click', () => {

            const taskCard =
                button.closest('.sprint-task-card');

            if (!taskCard) {
                return;
            }

            const taskId =
                taskCard.dataset.taskId;

            const moveSelect =
                taskCard.querySelector(
                    '.sprint-move-select'
                );

            if (!moveSelect) {
                return;
            }

            const destination =
                moveSelect.value;

            if (!destination) {
                alert('Please select a destination first.');
                return;
            }

            console.log(
                `Task ${taskId} should move to ${destination}`
            );

            alert(
                `Task ${taskId} will be moved to ${formatDestination(destination)}.`
            );
        });
    });


    /*
     * Convert destination value into readable text.
     */
    function formatDestination(destination) {

        const destinationNames = {
            'backlog': 'Product Backlog',
            'sprint1': 'Sprint 1',
            'sprint2': 'Sprint 2',
            'sprint3': 'Sprint 3'
        };

        return destinationNames[destination] || destination;
    }


    /* =========================================
       US-15: Move button in List View
       ========================================= */

    const listMoveButtons =
        document.querySelectorAll(
            '[data-action="list-move"]'
        );

    listMoveButtons.forEach((button) => {

        button.addEventListener('click', () => {

            const taskId =
                button.dataset.taskId;

            alert(
                `Move options for Task ${taskId} are ready for backend integration.`
            );

            console.log(
                `List view: move task ${taskId}`
            );
        });
    });


    /* =========================================
       Sprint Selector
       ========================================= */

    const sprintSelect =
        document.getElementById('sprintSelect');

    if (sprintSelect) {

        sprintSelect.addEventListener('change', () => {

            console.log(
                `Selected sprint: ${sprintSelect.value}`
            );
        });
    }

});