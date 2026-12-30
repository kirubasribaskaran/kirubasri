document.addEventListener('click', function (event) {
    var button = event.target.closest('[data-toggle-target]');
    if (!button) return;

    var input = document.getElementById(button.dataset.toggleTarget);
    if (!input) return;

    var showing = input.type === 'password';
    input.type = showing ? 'text' : 'password';
    button.textContent = showing ? 'Hide' : 'Show';
    button.setAttribute('aria-label', showing ? 'Hide password' : 'Show password');
});