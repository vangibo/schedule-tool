window.OBApp = window.OBApp || {};

window.OBApp.Timetable = (() => {
  const { ScheduleTemplate, ScheduleStore } = window.OBApp;

  function render(db, containerEl, { currentUser, selectedWeek, isOwnerView, statusFilter, coachFilter }) {
    const weekClasses = db.classes.filter((c) => c.weekKey === selectedWeek.weekKey);

    const knownRowIds = new Set(ScheduleTemplate.TIME_ROWS.map((r) => r.rowId));
    const customTimes = [];
    weekClasses.forEach((c) => {
      if (!knownRowIds.has(c.rowId) && !customTimes.some((t) => t.rowId === c.rowId)) {
        customTimes.push({ rowId: c.rowId, weekdayTime: c.time, weekendTime: c.time });
      }
    });
    const allRows = [...ScheduleTemplate.TIME_ROWS, ...customTimes];

    const dayHeaders = selectedWeek.days;
    const table = document.createElement('table');
    table.className = 'timetable';

    const thead = document.createElement('thead');
    thead.innerHTML = `
      <tr>
        <th class="time-col">Time</th>
        <th>${dayHeaders[0].label}</th>
        <th>${dayHeaders[1].label}</th>
        <th>${dayHeaders[2].label}</th>
        <th>${dayHeaders[3].label}</th>
        <th>${dayHeaders[4].label}</th>
        <th>${dayHeaders[5].label}</th>
        <th class="sat-hours-col">Sat / Sun Hours</th>
        <th>${dayHeaders[6].label}</th>
      </tr>
    `;
    table.appendChild(thead);

    const tbody = document.createElement('tbody');

    allRows.forEach((row) => {
      const tr = document.createElement('tr');

      const timeTd = document.createElement('td');
      timeTd.className = 'time-cell';
      timeTd.textContent = row.weekdayTime || '—';
      tr.appendChild(timeTd);

      const renderDayCell = (dayKey) => {
        const td = document.createElement('td');
        const cellClasses = weekClasses.filter((c) => c.day === dayKey && c.rowId === row.rowId);

        if (cellClasses.length === 0) {
          td.className = 'empty-slot';
          return td;
        }

        const filtered = cellClasses.filter((cls) => {
          const st = ScheduleStore.getClassStatus(cls);
          if (statusFilter === 'needs-coverage' && st === 'green') return false;
          if (['green', 'yellow', 'red'].includes(statusFilter) && st !== statusFilter) return false;
          if (coachFilter !== 'all' && !cls.coaches.includes(coachFilter)) return false;
          return true;
        });

        if (filtered.length === 0) {
          td.className = 'empty-slot';
          return td;
        }

        filtered.forEach((cls) => {
          const st = ScheduleStore.getClassStatus(cls);
          const box = document.createElement('div');
          box.className = `tt-class-box status-${st} ${isOwnerView ? 'clickable' : ''}`;
          if (isOwnerView) {
            box.dataset.action = 'edit';
            box.dataset.class = cls.id;
            box.title = 'Click to edit or override coach assignments';
          }

          const metaHtml = cls.className || isOwnerView
            ? `<div class="tt-class-meta">
                ${cls.className ? `<span class="tt-class-title">${cls.className}</span>` : '<span></span>'}
                ${isOwnerView ? `<span style="color:#475569">Edit</span>` : ''}
              </div>`
            : '';

          const slotsHtml = cls.coaches.map((coachId, idx) => {
            const isOpen = !coachId;
            const isMe = coachId === currentUser.id;
            const alreadyInClass = cls.coaches.includes(currentUser.id);
            const coach = coachId ? ScheduleStore.getAccountById(coachId) : null;

            let btnHtml = '';
            if (!isOwnerView && currentUser.role === 'coach') {
              if (isMe) {
                btnHtml = `<button class="btn btn-release btn-xs" data-action="release" data-class="${cls.id}" data-slot="${idx}">Release</button>`;
              } else if (isOpen && !alreadyInClass) {
                btnHtml = `<button class="btn btn-claim btn-xs" data-action="claim" data-class="${cls.id}" data-slot="${idx}">Claim</button>`;
              }
            }

            return `
              <div class="tt-slot ${isOpen ? 'is-open' : ''} ${isMe ? 'is-me' : ''}">
                <span class="tt-coach-name">
                  ${coach ? `<span class="coach-swatch" style="background:${coach.color}"></span>${coach.name}` : 'Available'}
                </span>
                ${btnHtml}
              </div>
            `;
          }).join('');

          box.innerHTML = `${metaHtml}<div class="tt-slots-grid">${slotsHtml}</div>`;
          td.appendChild(box);
        });

        return td;
      };

      ['mon', 'tue', 'wed', 'thu', 'fri', 'sat'].forEach((dayKey) => {
        tr.appendChild(renderDayCell(dayKey));
      });

      const satHoursTd = document.createElement('td');
      satHoursTd.className = 'weekend-time-cell';
      satHoursTd.textContent = row.weekendTime || '—';
      tr.appendChild(satHoursTd);

      tr.appendChild(renderDayCell('sun'));

      tbody.appendChild(tr);
    });

    table.appendChild(tbody);
    containerEl.innerHTML = '';
    containerEl.appendChild(table);
  }

  return { render };
})();
