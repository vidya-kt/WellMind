document.addEventListener("DOMContentLoaded", () => {

    const deleteBtn = document.getElementById("delete-btn");
    const selectAll = document.getElementById("selectAll");
    const checkboxes = document.querySelectorAll(".select-item");
    const confirmDeleteBtn = document.getElementById("confirmDeleteBtn");
    const form = document.getElementById("reportForm");

    if (!deleteBtn) return; // No reports → no button

    deleteBtn.disabled = true; // start disabled

    function updateDeleteButton() {
        const anyChecked = [...checkboxes].some(cb => cb.checked);
        deleteBtn.disabled = !anyChecked;
    }

    checkboxes.forEach(cb => {
        cb.addEventListener("change", updateDeleteButton);
    });

    if (selectAll) {
        selectAll.addEventListener("change", function () {
            checkboxes.forEach(cb => cb.checked = selectAll.checked);
            updateDeleteButton();
        });
    }

    confirmDeleteBtn.addEventListener("click", () => {
        form.action = "/delete-reports";
        form.submit();
    });

});
