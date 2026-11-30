window.OBApp = window.OBApp || {};

window.OBApp.ScheduleStore = (() => {
  const DB_KEY = 'ob_scheduler_db_v2';
  const SESSION_KEY = 'ob_scheduler_session_user_id';
  const CHANNEL_NAME = 'ob_scheduler_sync_v2';

  const { Accounts, ScheduleTemplate } = window.OBApp;
  const listeners = new Set();
  const channel = typeof BroadcastChannel !== 'undefined' ? new BroadcastChannel(CHANNEL_NAME) : null;

  function syncRollingWindow(db) {
    const weeks = ScheduleTemplate.getRollingWeeks(4);
    const activeWeekKeys = new Set(weeks.map((w) => w.weekKey));
    let changed = false;

    const existingWeekKeys = new Set(db.classes.map((c) => c.weekKey));
    const filtered = db.classes.filter((c) => activeWeekKeys.has(c.weekKey));
    if (filtered.length !== db.classes.length) {
      db.classes = filtered;
      changed = true;
    }

    weeks.forEach((w) => {
      if (!existingWeekKeys.has(w.weekKey)) {
        db.classes.push(...ScheduleTemplate.createClassesForWeek(w.weekKey));
        changed = true;
      }
    });

    return changed;
  }

  function loadDB() {
    const raw = localStorage.getItem(DB_KEY);
    if (raw) {
      try {
        const parsed = JSON.parse(raw);
        if (parsed && Array.isArray(parsed.classes) && Array.isArray(parsed.auditLog)) {
          if (syncRollingWindow(parsed)) {
            localStorage.setItem(DB_KEY, JSON.stringify(parsed));
          }
          return parsed;
        }
      } catch (e) {
        // Fallback to seed
      }
    }

    const weeks = ScheduleTemplate.getRollingWeeks(4);
    const initial = {
      version: 1,
      updatedAt: Date.now(),
      classes: ScheduleTemplate.createRollingClasses(weeks),
      auditLog: [],
    };
    localStorage.setItem(DB_KEY, JSON.stringify(initial));
    return initial;
  }

  function notifyListeners(meta = null) {
    const snapshot = loadDB();
    listeners.forEach((fn) => fn(snapshot, meta));
  }

  function saveDB(db, broadcastMeta = null) {
    db.updatedAt = Date.now();
    db.version = (db.version || 0) + 1;
    localStorage.setItem(DB_KEY, JSON.stringify(db));

    if (channel) {
      channel.postMessage({ type: 'DB_UPDATED', meta: broadcastMeta, version: db.version });
    }
    notifyListeners(broadcastMeta);
  }

  if (channel) {
    channel.onmessage = (event) => {
      if (event.data && event.data.type === 'DB_UPDATED') {
        notifyListeners(event.data.meta || null);
      }
    };
  }

  window.addEventListener('storage', (event) => {
    if (event.key === DB_KEY) {
      notifyListeners({ external: true });
    }
  });

  function subscribe(fn) {
    listeners.add(fn);
    return () => listeners.delete(fn);
  }

  function getAccountById(id) {
    return Accounts.find((acc) => acc.id === id) || null;
  }

  function getCoaches() {
    return Accounts.filter((acc) => acc.role === 'coach');
  }

  function authenticate(username, password) {
    const normalized = String(username || '').trim().toLowerCase();
    const account = Accounts.find((acc) => acc.username.toLowerCase() === normalized);
    if (!account || account.password !== password) {
      return { ok: false, error: 'Invalid username or password.' };
    }
    sessionStorage.setItem(SESSION_KEY, account.id);
    return { ok: true, user: account };
  }

  function quickLogin(userId) {
    const account = getAccountById(userId);
    if (!account) return { ok: false, error: 'Account not found.' };
    sessionStorage.setItem(SESSION_KEY, account.id);
    return { ok: true, user: account };
  }

  function getCurrentUser() {
    const id = sessionStorage.getItem(SESSION_KEY);
    return id ? getAccountById(id) : null;
  }

  function logout() {
    sessionStorage.removeItem(SESSION_KEY);
  }

  function formatClassLabel(cls) {
    const weeks = ScheduleTemplate.getRollingWeeks(4);
    const week = weeks.find((w) => w.weekKey === cls.weekKey);
    const dayObj = week ? week.days.find((d) => d.key === cls.day) : null;
    const dayLabel = dayObj ? dayObj.fullLabel : cls.day;
    const weekTag = week ? `W${week.weekNumber} · ` : '';
    const title = cls.className ? ` (${cls.className})` : '';
    return `${weekTag}${dayLabel} · ${cls.time}${title}`;
  }

  function getClassStatus(cls) {
    const openCount = cls.coaches.filter((c) => !c).length;
    if (openCount === 0) return 'green';
    if (openCount === 1) return 'yellow';
    return 'red';
  }

  function releasePosition(user, classId, slotIndex) {
    if (!user || user.role !== 'coach') {
      return { ok: false, error: 'Only coaches can release their assigned classes.' };
    }
    const db = loadDB();
    const cls = db.classes.find((c) => c.id === classId);
    if (!cls) return { ok: false, error: 'Class not found.' };
    if (cls.coaches[slotIndex] !== user.id) {
      return { ok: false, error: 'You can only release a coaching position assigned to you.' };
    }

    cls.coaches[slotIndex] = null;
    const summary = `${user.name} released Position ${slotIndex + 1} for ${formatClassLabel(cls)}`;
    saveDB(db, { action: 'release', summary, actorId: user.id });
    return { ok: true, summary };
  }

  function claimPosition(user, classId, slotIndex) {
    if (!user || user.role !== 'coach') {
      return { ok: false, error: 'Only coaches can claim available classes.' };
    }
    const db = loadDB();
    const cls = db.classes.find((c) => c.id === classId);
    if (!cls) return { ok: false, error: 'Class not found.' };

    if (cls.coaches[slotIndex] !== null) {
      return { ok: false, error: 'This position has already been claimed by another coach.' };
    }
    if (cls.coaches.includes(user.id)) {
      return { ok: false, error: 'You are already assigned to the other position in this class.' };
    }

    cls.coaches[slotIndex] = user.id;
    const summary = `${user.name} claimed Position ${slotIndex + 1} for ${formatClassLabel(cls)}`;
    saveDB(db, { action: 'claim', summary, actorId: user.id });
    return { ok: true, summary };
  }

  function ownerUpdateClass(user, classId, { className, coach1, coach2 }) {
    if (!user || user.role !== 'owner') {
      return { ok: false, error: 'Unauthorized: Owner permission required.' };
    }
    if (coach1 && coach2 && coach1 === coach2) {
      return { ok: false, error: 'A class must have two different coaches (or leave a position open).' };
    }

    const db = loadDB();
    const cls = db.classes.find((c) => c.id === classId);
    if (!cls) return { ok: false, error: 'Class not found.' };

    cls.className = (className || '').trim();
    cls.coaches = [coach1 || null, coach2 || null];

    const c1Name = coach1 ? (getAccountById(coach1)?.name || coach1) : 'Open';
    const c2Name = coach2 ? (getAccountById(coach2)?.name || coach2) : 'Open';
    const summary = `Owner updated ${formatClassLabel(cls)}: [${c1Name} | ${c2Name}]`;
    saveDB(db, { action: 'override', summary, actorId: user.id });
    return { ok: true, summary };
  }

  function ownerAddClass(user, { weekKey, day, time, className, coach1, coach2 }) {
    if (!user || user.role !== 'owner') {
      return { ok: false, error: 'Unauthorized: Owner permission required.' };
    }
    if (coach1 && coach2 && coach1 === coach2) {
      return { ok: false, error: 'Cannot assign the same coach to both positions.' };
    }
    const cleanTime = (time || '').trim();
    if (!cleanTime) return { ok: false, error: 'Please enter a class time.' };

    const db = loadDB();
    const matchingRow = ScheduleTemplate.TIME_ROWS.find(
      (r) =>
        (r.weekdayTime && r.weekdayTime.toLowerCase() === cleanTime.toLowerCase()) ||
        (r.weekendTime && r.weekendTime.toLowerCase() === cleanTime.toLowerCase())
    );

    const newClass = {
      id: `${weekKey}__${day}-${cleanTime.toLowerCase().replace(/[^a-z0-9]/g, '')}-${Date.now().toString(36)}`,
      weekKey,
      day,
      rowId: matchingRow ? matchingRow.rowId : `custom-${cleanTime}`,
      time: cleanTime,
      className: (className || '').trim(),
      coaches: [coach1 || null, coach2 || null],
    };

    db.classes.push(newClass);
    const summary = `Owner added class: ${formatClassLabel(newClass)}`;
    saveDB(db, { action: 'override', summary, actorId: user.id });
    return { ok: true, summary };
  }

  function ownerDeleteClass(user, classId) {
    if (!user || user.role !== 'owner') {
      return { ok: false, error: 'Unauthorized: Owner permission required.' };
    }
    const db = loadDB();
    const idx = db.classes.findIndex((c) => c.id === classId);
    if (idx === -1) return { ok: false, error: 'Class not found.' };

    const [removed] = db.classes.splice(idx, 1);
    const summary = `Owner removed class: ${formatClassLabel(removed)}`;
    saveDB(db, { action: 'override', summary, actorId: user.id });
    return { ok: true, summary };
  }

  function resetSchedule(user) {
    if (!user || user.role !== 'owner') {
      return { ok: false, error: 'Unauthorized: Owner permission required.' };
    }
    const weeks = ScheduleTemplate.getRollingWeeks(4);
    const db = {
      version: 1,
      updatedAt: Date.now(),
      classes: ScheduleTemplate.createRollingClasses(weeks),
      auditLog: [],
    };
    saveDB(db, { action: 'override', summary: 'Rolling 4-week schedule reset to default.', actorId: user.id });
    return { ok: true };
  }

  return {
    loadDB,
    subscribe,
    getAccountById,
    getCoaches,
    authenticate,
    quickLogin,
    getCurrentUser,
    logout,
    formatClassLabel,
    getClassStatus,
    releasePosition,
    claimPosition,
    ownerUpdateClass,
    ownerAddClass,
    ownerDeleteClass,
    resetSchedule,
  };
})();
