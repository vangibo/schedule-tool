window.OBApp = window.OBApp || {};

window.OBApp.ClassCard = (() => {
  const { ScheduleTemplate, ScheduleStore } = window.OBApp;

  function renderCoachPill(coachId) {
    if (!coachId) {
      return `<span class="open-label">Available for Coverage</span>`;
    }
    const coach = ScheduleStore.getAccountById(coachId);
    const color = coach ? coach.color : '#64748b';
    const name = coach ? coach.name : coachId;
    return `<span class="coach-pill"><span class="coach-swatch" style="background:${color}"></span>${name}</span>`;
  }

  function getStatusLabel(status) {
    if (status === 'green') return 'Fully Staffed';
    if (status === 'yellow') return '1 Position Open';
    return '2 Positions Open';
  }

  function create(cls, currentUser, { hideDayHeader = false } = {}) {
    const status = ScheduleStore.getClassStatus(cls);
    const weeks = ScheduleTemplate.getRollingWeeks(4);
    const weekObj = weeks.find((w) => w.weekKey === cls.weekKey);
    const dayObj = weekObj ? weekObj.days.find((d) => d.key === cls.day) : null;
    const weekTag = weekObj ? `Week ${weekObj.weekNumber}` : '';
    const dayLabel = dayObj ? dayObj.fullLabel : cls.day;

    const card = document.createElement('div');
    card.className = `class-card status-${status}`;

    const positionsHtml = cls.coaches.map((coachId, idx) => {
      const isOpen = !coachId;
      const isMe = coachId === currentUser.id;
      const alreadyInClass = cls.coaches.includes(currentUser.id);

      let actionHtml = '';
      if (currentUser.role === 'coach') {
        if (isMe) {
          actionHtml = `<button class="btn btn-release btn-sm" data-action="release" data-class="${cls.id}" data-slot="${idx}">Release Class</button>`;
        } else if (isOpen) {
          const disabledAttr = alreadyInClass ? 'disabled title="You are already assigned to this class"' : '';
          actionHtml = `<button class="btn btn-claim btn-sm" data-action="claim" data-class="${cls.id}" data-slot="${idx}" ${disabledAttr}>Claim Class</button>`;
        }
      } else if (currentUser.role === 'owner') {
        actionHtml = `<button class="btn btn-ghost btn-sm" data-action="edit" data-class="${cls.id}">Manage</button>`;
      }

      return `
        <div class="position-row ${isOpen ? 'is-open' : ''} ${isMe ? 'is-me' : ''}">
          <div class="position-info">
            <span class="slot-label">Pos ${idx + 1}</span>
            ${renderCoachPill(coachId)}
          </div>
          ${actionHtml}
        </div>
      `;
    }).join('');

    card.innerHTML = `
      <div class="class-card-top">
        <div>
          <div class="class-day-time">${hideDayHeader ? cls.time : `${weekTag} &middot; ${dayLabel} &middot; ${cls.time}`}</div>
          ${cls.className ? `<span class="class-name-tag">${cls.className}</span>` : ''}
        </div>
        <span class="status-pill ${status}">${getStatusLabel(status)}</span>
      </div>
      <div class="positions-list">${positionsHtml}</div>
    `;

    return card;
  }

  return { create };
})();
