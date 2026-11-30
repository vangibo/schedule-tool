window.OBApp = window.OBApp || {};

window.OBApp.MyScheduleView = (() => {
  const { ScheduleTemplate, ClassCard } = window.OBApp;

  const container = document.getElementById('my-schedule-content');
  const title = document.getElementById('my-schedule-title');
  const subtitle = document.getElementById('my-schedule-subtitle');
  const filterMyWeek = document.getElementById('filter-my-week');

  function setWeekScope(scope) {
    filterMyWeek.value = scope;
  }

  function render(db, { currentUser, selectedWeekKey }) {
    const weekScope = filterMyWeek.value;
    container.innerHTML = '';

    const scopedClasses = weekScope === 'selected'
      ? db.classes.filter((c) => c.weekKey === selectedWeekKey)
      : db.classes;

    if (currentUser.role === 'owner') {
      container.className = 'cards-grid';
      title.textContent = 'Classes Needing Coverage';
      subtitle.textContent = 'Open coaching positions across the rolling 4-week schedule. Click Manage to assign a coach, or open See Live Schedule.';
      const needing = scopedClasses.filter((c) => c.coaches.some((p) => !p));
      if (needing.length === 0) {
        container.innerHTML = '<div class="empty-state">All classes in this view are fully staffed (Green)!</div>';
        return;
      }
      needing.forEach((cls) => container.appendChild(ClassCard.create(cls, currentUser)));
      return;
    }

    container.className = 'my-schedule-days';
    title.textContent = 'My Schedule';
    subtitle.textContent = `Classes assigned to ${currentUser.name}, organized by day. Click "Release Class" if you need coverage.`;
    const myClasses = scopedClasses.filter((c) => c.coaches.includes(currentUser.id));

    if (myClasses.length === 0) {
      container.innerHTML = '<div class="empty-state">You have no assigned classes in this view. Check "Available Classes" to claim open slots.</div>';
      return;
    }

    const weeks = ScheduleTemplate.getRollingWeeks(4);
    const rowOrder = new Map(ScheduleTemplate.TIME_ROWS.map((r, i) => [r.rowId, i]));

    weeks.forEach((week) => {
      if (weekScope === 'selected' && week.weekKey !== selectedWeekKey) return;

      week.days.forEach((dayObj) => {
        const dayClasses = myClasses
          .filter((c) => c.weekKey === week.weekKey && c.day === dayObj.key)
          .sort((a, b) => (rowOrder.get(a.rowId) ?? 99) - (rowOrder.get(b.rowId) ?? 99));

        if (dayClasses.length === 0) return;

        const group = document.createElement('div');
        group.className = 'day-group';
        group.innerHTML = `
          <div class="day-group-header">
            <div class="day-group-title">
              <span>${dayObj.fullLabel}</span>
            </div>
            <span class="day-class-count">${dayClasses.length} ${dayClasses.length === 1 ? 'class' : 'classes'}</span>
          </div>
          <div class="day-group-list"></div>
        `;

        const listEl = group.querySelector('.day-group-list');
        dayClasses.forEach((cls) => {
          listEl.appendChild(ClassCard.create(cls, currentUser, { hideDayHeader: true }));
        });
        container.appendChild(group);
      });
    });
  }

  function init(onChange) {
    filterMyWeek.addEventListener('change', onChange);
  }

  return { init, render, setWeekScope };
})();
