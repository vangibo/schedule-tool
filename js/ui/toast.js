window.OBApp = window.OBApp || {};

window.OBApp.Toast = (() => {
  const container = document.getElementById('toast-container');

  function show(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => {
      toast.remove();
    }, 4200);
  }

  return { show };
})();
