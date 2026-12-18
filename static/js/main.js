document.addEventListener("DOMContentLoaded", function () {

    // Automatically close success and error messages.
    const alerts = document.querySelectorAll(".alert");

    alerts.forEach(function (alert) {
        setTimeout(function () {
            const closeButton = alert.querySelector(".btn-close");

            if (closeButton) {
                closeButton.click();
            }
        }, 4000);
    });

    // Prevent accidental form submission when quantity is invalid.
    const quantityForms = document.querySelectorAll(".quantity-form");

    quantityForms.forEach(function (form) {
        form.addEventListener("submit", function (event) {
            const quantityInput = form.querySelector(
                'input[name="quantity"]'
            );

            const quantity = Number(quantityInput.value);

            if (!Number.isInteger(quantity) || quantity < 1 || quantity > 99) {
                event.preventDefault();
                alert("Please enter a quantity between 1 and 99.");
            }
        });
    });

});
