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
});
