window.OBApp = window.OBApp || {};

window.OBApp.Modals = (() => {
  const { ScheduleTemplate, ScheduleStore, Toast } = window.OBApp;

  const editModal = document.getElementById('edit-modal');
  const editClassForm = document.getElementById('edit-class-form');
  const editClassId = document.getElementById('edit-class-id');
  const editClassName = document.getElementById('edit-class-name');
  const editCoach1 = document.getElementById('edit-coach-1');
  const editCoach2 = document.getElementById('edit-coach-2');
  const modalSubtitle = document.getElementById('modal-subtitle');
  const modalError = document.getElementById('modal-error');
  const btnDeleteClass = document.getElementById('btn-delete-class');

  const addModal = document.getElementById('add-modal');
  const addClassForm = document.getElementById('add-class-form');
  const addWeek = document.getElementById('add-week');
  const addDay = document.getElementById('add-day');
  const addTime = document.getElementById('add-time');
  const addClassName = document.getElementById('add-class-name');
  const addCoach1 = document.getElementById('add-coach-1');
  const addCoach2 = document.getElementById('add-coach-2');
  const addModalError = document.getElementById('add-modal-error');

  let getUserFn = () => null;

  function populateDropdowns() {
    const weeks = ScheduleTemplate.getRollingWeeks(4);
    addWeek.innerHTML = '';
    weeks.forEach((w) => {
      addWeek.appendChild(new Option(`${w.title}: ${w.rangeLabel}`, w.weekKey));
    });

    addDay.innerHTML = '';
    ScheduleTemplate.DAYS.forEach((d) => {
      addDay.appendChild(new Option(d.label, d.key));
    });

    const coaches = ScheduleStore.getCoaches();
    [editCoach1, editCoach2, addCoach1, addCoach2].forEach((sel) => {
      sel.innerHTML = '<option value="">-- Available for Coverage --</option>';
      coaches.forEach((c) => sel.appendChild(new Option(c.name, c.id)));
    });
  }

  function openEdit(classId) {
    const user = getUserFn();
    if (user?.role !== 'owner') return;
    const db = ScheduleStore.loadDB();
    const cls = db.classes.find((c) => c.id === classId);
    if (!cls) return;

    editClassId.value = cls.id;
    editClassName.value = cls.className || '';
    editCoach1.value = cls.coaches[0] || '';
    editCoach2.value = cls.coaches[1] || '';
    modalSubtitle.textContent = ScheduleStore.formatClassLabel(cls);
    modalError.classList.add('hidden');
    btnDeleteClass.classList.remove('hidden');
    editModal.classList.remove('hidden');
  }

  function closeEdit() {
    editModal.classList.add('hidden');
  }

  function openAdd(selectedWeekKey) {
    const user = getUserFn();
    if (user?.role !== 'owner') return;
    addClassForm.reset();
    addWeek.value = selectedWeekKey;
    addModalError.classList.add('hidden');
    addModal.classList.remove('hidden');
  }

  function closeAdd() {
    addModal.classList.add('hidden');
  }

  function init(getCurrentUser) {
    getUserFn = getCurrentUser;
    populateDropdowns();

    document.getElementById('modal-close').addEventListener('click', closeEdit);
    document.getElementById('modal-cancel').addEventListener('click', closeEdit);
    document.getElementById('add-modal-close').addEventListener('click', closeAdd);
    document.getElementById('add-modal-cancel').addEventListener('click', closeAdd);

    editClassForm.addEventListener('submit', (e) => {
      e.preventDefault();
      const res = ScheduleStore.ownerUpdateClass(getUserFn(), editClassId.value, {
        className: editClassName.value,
        coach1: editCoach1.value || null,
        coach2: editCoach2.value || null,
      });
      if (!res.ok) {
        modalError.textContent = res.error;
        modalError.classList.remove('hidden');
        return;
      }
      closeEdit();
      Toast.show(res.summary, 'success');
    });

    btnDeleteClass.addEventListener('click', () => {
      const res = ScheduleStore.ownerDeleteClass(getUserFn(), editClassId.value);
      if (res.ok) {
        closeEdit();
        Toast.show(res.summary, 'warn');
      } else {
        modalError.textContent = res.error;
        modalError.classList.remove('hidden');
      }
    });

    addClassForm.addEventListener('submit', (e) => {
      e.preventDefault();
      const res = ScheduleStore.ownerAddClass(getUserFn(), {
        weekKey: addWeek.value,
        day: addDay.value,
        time: addTime.value,
        className: addClassName.value,
        coach1: addCoach1.value || null,
        coach2: addCoach2.value || null,
      });
      if (!res.ok) {
        addModalError.textContent = res.error;
        addModalError.classList.remove('hidden');
        return;
      }
      closeAdd();
      Toast.show(res.summary, 'success');
    });
  }

  return { init, openEdit, openAdd };
})();
