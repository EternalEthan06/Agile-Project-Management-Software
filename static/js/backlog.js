/**
 * AgileFlow Backlog Client Interactivity
 * FIT2101 - Project Pulse
 */

document.addEventListener('DOMContentLoaded', () => {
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
    const listViewContainer = document.getElementById('listViewContainer');

    if (viewToggle && listViewContainer) {
        const applyView = (isCardView) => {
            listViewContainer.setAttribute('data-view', isCardView ? 'card' : 'list');
            labelCard.classList.toggle('active', isCardView);
        };

        // Set initial state (List View is default)
        applyView(false);

        viewToggle.addEventListener('change', () => {
            applyView(viewToggle.checked);
        });
    }
});
