window.OBApp = window.OBApp || {};

window.OBApp.AuthView = (() => {
  const { ScheduleStore } = window.OBApp;

  const authScreen = document.getElementById('auth-screen');
  const loginForm = document.getElementById('login-form');
  const loginError = document.getElementById('login-error');
  const quickCoachButtons = document.getElementById('quick-coach-buttons');

  function renderQuickButtons(onSuccess) {
    quickCoachButtons.innerHTML = '';
    ScheduleStore.getCoaches().forEach((coach) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'btn btn-coach-quick';
      btn.dataset.quickUser = coach.id;
      btn.innerHTML = `<span class="coach-swatch" style="background:${coach.color}"></span><span>${coach.name}</span>`;
      quickCoachButtons.appendChild(btn);
    });

    document.querySelectorAll('[data-quick-user]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const res = ScheduleStore.quickLogin(btn.dataset.quickUser);
        if (res.ok) onSuccess(res.user);
      });
    });
  }

  function init(onLoginSuccess) {
    renderQuickButtons(onLoginSuccess);

    loginForm.addEventListener('submit', (e) => {
      e.preventDefault();
      const u = document.getElementById('login-username').value;
      const p = document.getElementById('login-password').value;
      const res = ScheduleStore.authenticate(u, p);
      if (!res.ok) {
        loginError.textContent = res.error;
        loginError.classList.remove('hidden');
        return;
      }
      loginError.classList.add('hidden');
      onLoginSuccess(res.user);
    });
  }

  function show() {
    authScreen.classList.remove('hidden');
    loginForm.reset();
  }

  function hide() {
    authScreen.classList.add('hidden');
  }

  return { init, show, hide };
})();
