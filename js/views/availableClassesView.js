window.OBApp = window.OBApp || {};

window.OBApp.AvailableClassesView = (() => {
  const { ScheduleTemplate, ClassCard } = window.OBApp;

  const container = document.getElementById('available-classes-content');
  const filterOpenWeek = document.getElementById('filter-open-week');
  const filterOpenDay = document.getElementById('filter-open-day');

  function populateDayFilter() {
    filterOpenDay.innerHTML = '<option value="all">All Days</option>';
    ScheduleTemplate.DAYS.forEach((d) => {
      filterOpenDay.appendChild(new Option(d.label, d.key));
    });
  }

  function render(db, { currentUser, selectedWeekKey }) {
    const weekScope = filterOpenWeek.value;
    const dayFilter = filterOpenDay.value;
    container.innerHTML = '';

    const openClasses = db.classes.filter((c) => {
      const hasOpen = c.coaches.some((p) => !p);
      const matchesWeek = weekScope === 'all' || c.weekKey === selectedWeekKey;
      const matchesDay = dayFilter === 'all' || c.day === dayFilter;
      return hasOpen && matchesWeek && matchesDay;
    });

    if (openClasses.length === 0) {
      container.innerHTML = '<div class="empty-state">No open coaching positions match your filter. Every class is fully staffed!</div>';
      return;
    }

    openClasses.forEach((cls) => container.appendChild(ClassCard.create(cls, currentUser)));
  }

  function init(onChange) {
    populateDayFilter();
    filterOpenWeek.addEventListener('change', onChange);
    filterOpenDay.addEventListener('change', onChange);
  }

  return { init, render };
})();
