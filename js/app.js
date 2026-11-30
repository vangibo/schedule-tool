window.OBApp = window.OBApp || {};

(() => {
  const {
    ScheduleTemplate,
    ScheduleStore,
    Toast,
    Timetable,
    Modals,
    AuthView,
    MyScheduleView,
    AvailableClassesView,
  } = window.OBApp;

  let currentUser = null;
  let selectedWeekKey = ScheduleTemplate.getRollingWeeks(4)[0].weekKey;
  let unsubscribeStore = null;

  const appShell = document.getElementById('app-shell');
  const sidebar = document.getElementById('sidebar');
  const mobileMenuBtn = document.getElementById('mobile-menu-btn');
  const navOwnerLive = document.getElementById('nav-owner-live');
  const navCoachWeekly = document.getElementById('nav-coach-weekly');
  const ownerSidebarTools = document.getElementById('owner-sidebar-tools');

  const userAvatar = document.getElementById('user-avatar');
  const userName = document.getElementById('user-name');
  const userRole = document.getElementById('user-role');
  const btnLogout = document.getElementById('btn-logout');

  const weekSelectorBar = document.getElementById('week-selector-bar');
  const badgeMyCount = document.getElementById('badge-my-count');
  const badgeOpenCount = document.getElementById('badge-open-count');
  const badgeAttentionCount = document.getElementById('badge-attention-count');

  const filterCoachStatus = document.getElementById('filter-coach-status');
  const filterOwnerStatus = document.getElementById('filter-owner-status');
  const filterOwnerCoach = document.getElementById('filter-owner-coach');

  function populateCoachFilter() {
    filterOwnerCoach.innerHTML = '<option value="all">All Coaches</option>';
    ScheduleStore.getCoaches().forEach((c) => {
      filterOwnerCoach.appendChild(new Option(c.name, c.id));
    });
  }

  function getSelectedWeekObj() {
    const weeks = ScheduleTemplate.getRollingWeeks(4);
    return weeks.find((w) => w.weekKey === selectedWeekKey) || weeks[0];
  }

  function switchView(viewName) {
    if (viewName === 'live-schedule' && currentUser?.role !== 'owner') {
      viewName = 'weekly-schedule';
    }

    document.querySelectorAll('.nav-item').forEach((item) => {
      item.classList.toggle('active', item.dataset.view === viewName);
    });

    document.querySelectorAll('.view-section').forEach((sec) => {
      sec.classList.toggle('hidden', sec.id !== `view-${viewName}`);
    });

    sidebar.classList.remove('open');
  }

  function renderWeekSelector(db) {
    const weeks = ScheduleTemplate.getRollingWeeks(4);
    if (!weeks.some((w) => w.weekKey === selectedWeekKey)) {
      selectedWeekKey = weeks[0].weekKey;
    }

    weekSelectorBar.innerHTML = '';
    weeks.forEach((w) => {
      const weekClasses = db.classes.filter((c) => c.weekKey === w.weekKey);
      const openSlots = weekClasses.reduce((sum, c) => sum + c.coaches.filter((p) => !p).length, 0);

      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = `week-tab ${w.weekKey === selectedWeekKey ? 'active' : ''}`;
      btn.innerHTML = `
        <div>
          <span class="week-tab-title">${w.title}</span>
          <span class="week-tab-range">${w.rangeLabel}</span>
        </div>
        <span class="week-tab-badge ${openSlots === 0 ? 'clear' : ''}">
          ${openSlots === 0 ? 'Staffed' : `${openSlots} Open`}
        </span>
      `;
      btn.addEventListener('click', () => {
        selectedWeekKey = w.weekKey;
        MyScheduleView.setWeekScope('selected');
        renderAll(ScheduleStore.loadDB());
      });
      weekSelectorBar.appendChild(btn);
    });
  }

  function updateSidebarBadges(db) {
    const totalOpenAllWeeks = db.classes.reduce((sum, c) => sum + c.coaches.filter((p) => !p).length, 0);
    const totalAttentionAllWeeks = db.classes.filter((c) => ScheduleStore.getClassStatus(c) !== 'green').length;
    const myClassesAllWeeks = currentUser.role === 'coach'
      ? db.classes.filter((c) => c.coaches.includes(currentUser.id)).length
      : db.classes.length;

    badgeMyCount.textContent = myClassesAllWeeks;
    badgeOpenCount.textContent = totalOpenAllWeeks;
    badgeAttentionCount.textContent = totalAttentionAllWeeks;
  }

  function renderTimetables(db) {
    const selectedWeek = getSelectedWeekObj();

    Timetable.render(db, document.getElementById('coach-timetable-container'), {
      currentUser,
      selectedWeek,
      isOwnerView: false,
      statusFilter: filterCoachStatus.value,
      coachFilter: 'all',
    });

    if (currentUser.role === 'owner') {
      Timetable.render(db, document.getElementById('owner-timetable-container'), {
        currentUser,
        selectedWeek,
        isOwnerView: true,
        statusFilter: filterOwnerStatus.value,
        coachFilter: filterOwnerCoach.value,
      });
    }
  }

  function renderAll(db) {
    if (!currentUser) return;
    renderWeekSelector(db);
    updateSidebarBadges(db);
    MyScheduleView.render(db, { currentUser, selectedWeekKey });
    AvailableClassesView.render(db, { currentUser, selectedWeekKey });
    renderTimetables(db);
  }

  function enterApp(user) {
    currentUser = user;
    AuthView.hide();
    appShell.classList.remove('hidden');

    userAvatar.textContent = user.name.slice(0, 2).toUpperCase();
    userAvatar.style.background = user.color;
    userName.textContent = user.name;
    userRole.textContent = user.role === 'owner' ? 'Gym Owner / Admin' : 'Coach';

    const isOwner = user.role === 'owner';
    navOwnerLive.classList.toggle('hidden', !isOwner);
    ownerSidebarTools.classList.toggle('hidden', !isOwner);
    navCoachWeekly.classList.toggle('hidden', isOwner);

    switchView(isOwner ? 'live-schedule' : 'my-schedule');

    if (unsubscribeStore) unsubscribeStore();
    unsubscribeStore = ScheduleStore.subscribe((db, meta) => {
      renderAll(db);
      if (meta && meta.summary && meta.actorId !== currentUser.id) {
        Toast.show(meta.summary, meta.action === 'claim' ? 'success' : 'warn');
      } else if (meta && meta.external) {
        Toast.show('Schedule updated in another session.', 'info');
      }
    });

    renderAll(ScheduleStore.loadDB());
  }

  // Event Delegation for Release, Claim, and Edit
  document.addEventListener('click', (e) => {
    const target = e.target.closest('[data-action]');
    if (!target || !currentUser) return;

    const action = target.dataset.action;
    const classId = target.dataset.class;
    const slotIndex = Number(target.dataset.slot);

    if (action === 'release') {
      const res = ScheduleStore.releasePosition(currentUser, classId, slotIndex);
      if (res.ok) Toast.show(res.summary, 'warn');
      else Toast.show(res.error, 'error');
    } else if (action === 'claim') {
      const res = ScheduleStore.claimPosition(currentUser, classId, slotIndex);
      if (res.ok) Toast.show(res.summary, 'success');
      else Toast.show(res.error, 'error');
    } else if (action === 'edit') {
      Modals.openEdit(classId);
    }
  });

  document.querySelectorAll('.nav-item').forEach((btn) => {
    btn.addEventListener('click', () => switchView(btn.dataset.view));
  });

  mobileMenuBtn.addEventListener('click', () => sidebar.classList.toggle('open'));

  filterCoachStatus.addEventListener('change', () => renderTimetables(ScheduleStore.loadDB()));
  filterOwnerStatus.addEventListener('change', () => renderTimetables(ScheduleStore.loadDB()));
  filterOwnerCoach.addEventListener('change', () => renderTimetables(ScheduleStore.loadDB()));

  btnLogout.addEventListener('click', () => {
    ScheduleStore.logout();
    currentUser = null;
    if (unsubscribeStore) unsubscribeStore();
    appShell.classList.add('hidden');
    AuthView.show();
  });

  document.getElementById('btn-add-class').addEventListener('click', () => {
    Modals.openAdd(selectedWeekKey);
  });

  document.getElementById('btn-reset-schedule').addEventListener('click', () => {
    if (currentUser?.role !== 'owner') return;
    if (confirm('Reset all 4 rolling weeks to the default timetable?')) {
      ScheduleStore.resetSchedule(currentUser);
      Toast.show('Rolling 4-week schedule reset to default.', 'info');
    }
  });

  // Bootstrap Modules
  populateCoachFilter();
  AuthView.init(enterApp);
  Modals.init(() => currentUser);
  MyScheduleView.init(() => MyScheduleView.render(ScheduleStore.loadDB(), { currentUser, selectedWeekKey }));
  AvailableClassesView.init(() => AvailableClassesView.render(ScheduleStore.loadDB(), { currentUser, selectedWeekKey }));

  const existingSession = ScheduleStore.getCurrentUser();
  if (existingSession) {
    enterApp(existingSession);
  }
})();
