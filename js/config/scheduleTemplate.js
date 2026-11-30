window.OBApp = window.OBApp || {};

window.OBApp.ScheduleTemplate = (() => {
  const DAY_DEFS = [
    { key: 'mon', shortName: 'Mon', offset: 0 },
    { key: 'tue', shortName: 'Tues', offset: 1 },
    { key: 'wed', shortName: 'Weds', offset: 2 },
    { key: 'thu', shortName: 'Thurs', offset: 3 },
    { key: 'fri', shortName: 'Fri', offset: 4 },
    { key: 'sat', shortName: 'Sat', offset: 5 },
    { key: 'sun', shortName: 'Sun', offset: 6 },
  ];

  const DAYS = DAY_DEFS.map((d) => ({ key: d.key, label: d.shortName }));

  const TIME_ROWS = [
    { rowId: 'slot-1', weekdayTime: '5:30 AM', weekendTime: '7:30 AM' },
    { rowId: 'slot-2', weekdayTime: '6:30 AM', weekendTime: '8:45 AM' },
    { rowId: 'slot-3', weekdayTime: '7:30 AM', weekendTime: '10:00 AM' },
    { rowId: 'slot-4', weekdayTime: null, weekendTime: '11:30 AM' },
    { rowId: 'slot-5', weekdayTime: '9:15 AM', weekendTime: null },
    { rowId: 'slot-6', weekdayTime: '12:15 PM', weekendTime: null },
    { rowId: 'slot-7', weekdayTime: '4:30 PM', weekendTime: null },
    { rowId: 'slot-8', weekdayTime: '5:30 PM', weekendTime: null },
    { rowId: 'slot-9', weekdayTime: '6:30 PM', weekendTime: null },
  ];

  const WEEKLY_TEMPLATE = [
    { slug: 'mon-530am', day: 'mon', rowId: 'slot-1', time: '5:30 AM', className: '', coaches: ['eric', 'corne'] },
    { slug: 'tue-530am', day: 'tue', rowId: 'slot-1', time: '5:30 AM', className: '', coaches: ['kristy', 'conor'] },
    { slug: 'wed-530am', day: 'wed', rowId: 'slot-1', time: '5:30 AM', className: '', coaches: ['conor', null] },
    { slug: 'thu-530am', day: 'thu', rowId: 'slot-1', time: '5:30 AM', className: '', coaches: ['julian', 'conor'] },
    { slug: 'fri-530am', day: 'fri', rowId: 'slot-1', time: '5:30 AM', className: '', coaches: ['kristy', null] },
    { slug: 'sat-730am', day: 'sat', rowId: 'slot-1', time: '7:30 AM', className: '', coaches: ['eric', 'corne'] },
    { slug: 'sun-730am', day: 'sun', rowId: 'slot-1', time: '7:30 AM', className: '', coaches: ['eric', 'corne'] },

    { slug: 'mon-630am', day: 'mon', rowId: 'slot-2', time: '6:30 AM', className: '', coaches: ['eric', 'corne'] },
    { slug: 'tue-630am', day: 'tue', rowId: 'slot-2', time: '6:30 AM', className: '', coaches: ['kristy', 'conor'] },
    { slug: 'wed-630am', day: 'wed', rowId: 'slot-2', time: '6:30 AM', className: '', coaches: ['conor', 'jeff'] },
    { slug: 'thu-630am', day: 'thu', rowId: 'slot-2', time: '6:30 AM', className: '', coaches: ['julian', 'conor'] },
    { slug: 'fri-630am', day: 'fri', rowId: 'slot-2', time: '6:30 AM', className: '', coaches: ['kristy', 'jeff'] },
    { slug: 'sat-845am', day: 'sat', rowId: 'slot-2', time: '8:45 AM', className: '', coaches: ['eric', 'corne'] },
    { slug: 'sun-845am', day: 'sun', rowId: 'slot-2', time: '8:45 AM', className: '', coaches: ['eric', 'corne'] },

    { slug: 'mon-730am', day: 'mon', rowId: 'slot-3', time: '7:30 AM', className: '', coaches: ['eric', 'corne'] },
    { slug: 'tue-730am', day: 'tue', rowId: 'slot-3', time: '7:30 AM', className: '', coaches: ['kristy', 'conor'] },
    { slug: 'wed-730am', day: 'wed', rowId: 'slot-3', time: '7:30 AM', className: '', coaches: ['conor', 'jeff'] },
    { slug: 'thu-730am', day: 'thu', rowId: 'slot-3', time: '7:30 AM', className: '', coaches: ['julian', 'conor'] },
    { slug: 'fri-730am', day: 'fri', rowId: 'slot-3', time: '7:30 AM', className: '', coaches: ['kristy', 'jeff'] },
    { slug: 'sat-1000am', day: 'sat', rowId: 'slot-3', time: '10:00 AM', className: '', coaches: ['eric', 'corne'] },
    { slug: 'sun-1000am', day: 'sun', rowId: 'slot-3', time: '10:00 AM', className: '', coaches: ['eric', 'corne'] },

    { slug: 'sun-1130am', day: 'sun', rowId: 'slot-4', time: '11:30 AM', className: '', coaches: ['eric', 'corne'] },

    { slug: 'tue-915am', day: 'tue', rowId: 'slot-5', time: '9:15 AM', className: '', coaches: ['conor', 'kristy'] },
    { slug: 'wed-915am', day: 'wed', rowId: 'slot-5', time: '9:15 AM', className: '', coaches: ['jeff', null] },
    { slug: 'thu-915am', day: 'thu', rowId: 'slot-5', time: '9:15 AM', className: '', coaches: ['conor', 'jeff'] },
    { slug: 'fri-915am', day: 'fri', rowId: 'slot-5', time: '9:15 AM', className: '', coaches: ['jeff', null] },

    { slug: 'tue-1215pm', day: 'tue', rowId: 'slot-6', time: '12:15 PM', className: '', coaches: ['conor', 'jeff'] },
    { slug: 'wed-1215pm', day: 'wed', rowId: 'slot-6', time: '12:15 PM', className: '', coaches: ['eric', null] },
    { slug: 'thu-1215pm', day: 'thu', rowId: 'slot-6', time: '12:15 PM', className: '', coaches: ['roisin', 'jeff'] },
    { slug: 'fri-1215pm', day: 'fri', rowId: 'slot-6', time: '12:15 PM', className: '', coaches: ['roisin', null] },

    { slug: 'tue-430pm', day: 'tue', rowId: 'slot-7', time: '4:30 PM', className: '', coaches: ['vanessa', 'cleo'] },
    { slug: 'wed-430pm', day: 'wed', rowId: 'slot-7', time: '4:30 PM', className: '', coaches: [null, 'roisin'] },
    { slug: 'thu-430pm', day: 'thu', rowId: 'slot-7', time: '4:30 PM', className: '', coaches: ['cleo', 'corne'] },
    { slug: 'fri-430pm', day: 'fri', rowId: 'slot-7', time: '4:30 PM', className: '', coaches: ['corne', 'eric'] },

    { slug: 'tue-530pm', day: 'tue', rowId: 'slot-8', time: '5:30 PM', className: '', coaches: ['vanessa', 'cleo'] },
    { slug: 'wed-530pm', day: 'wed', rowId: 'slot-8', time: '5:30 PM', className: 'HYROX', coaches: [null, 'roisin'] },
    { slug: 'thu-530pm', day: 'thu', rowId: 'slot-8', time: '5:30 PM', className: '', coaches: ['cleo', 'corne'] },
    { slug: 'fri-530pm', day: 'fri', rowId: 'slot-8', time: '5:30 PM', className: '', coaches: ['corne', 'eric'] },

    { slug: 'tue-630pm', day: 'tue', rowId: 'slot-9', time: '6:30 PM', className: '', coaches: ['vanessa', 'cleo'] },
    { slug: 'thu-630pm', day: 'thu', rowId: 'slot-9', time: '6:30 PM', className: '', coaches: ['cleo', 'corne'] },
  ];

  function formatISODate(date) {
    const y = date.getFullYear();
    const m = String(date.getMonth() + 1).padStart(2, '0');
    const d = String(date.getDate()).padStart(2, '0');
    return `${y}-${m}-${d}`;
  }

  function getMondayOfCurrentWeek(refDate = new Date()) {
    const d = new Date(refDate.getFullYear(), refDate.getMonth(), refDate.getDate());
    const day = d.getDay();
    const diff = day === 0 ? -6 : 1 - day;
    d.setDate(d.getDate() + diff);
    return d;
  }

  function getRollingWeeks(count = 4) {
    const baseMonday = getMondayOfCurrentWeek();
    const weeks = [];

    for (let w = 0; w < count; w++) {
      const monday = new Date(baseMonday);
      monday.setDate(baseMonday.getDate() + w * 7);

      const sunday = new Date(monday);
      sunday.setDate(monday.getDate() + 6);

      const weekKey = formatISODate(monday);
      const startStr = monday.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
      const endStr = sunday.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });

      const days = DAY_DEFS.map((def) => {
        const dt = new Date(monday);
        dt.setDate(monday.getDate() + def.offset);
        const dateNum = dt.getDate();
        const fullLabel = dt.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' });
        return {
          key: def.key,
          shortName: def.shortName,
          dateNum,
          label: `${def.shortName} ${dateNum}`,
          fullLabel,
        };
      });

      weeks.push({
        weekKey,
        weekNumber: w + 1,
        title: w === 0 ? 'Week 1 (This Week)' : `Week ${w + 1}`,
        rangeLabel: `${startStr} – ${endStr}`,
        days,
      });
    }

    return weeks;
  }

  function createClassesForWeek(weekKey) {
    return WEEKLY_TEMPLATE.map((tpl) => ({
      id: `${weekKey}__${tpl.slug}`,
      weekKey,
      day: tpl.day,
      rowId: tpl.rowId,
      time: tpl.time,
      className: tpl.className,
      coaches: [...tpl.coaches],
    }));
  }

  function createRollingClasses(weeks = getRollingWeeks(4)) {
    return weeks.flatMap((w) => createClassesForWeek(w.weekKey));
  }

  return {
    DAYS,
    TIME_ROWS,
    getRollingWeeks,
    createClassesForWeek,
    createRollingClasses,
  };
})();
