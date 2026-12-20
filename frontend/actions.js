// Gradio supplies element (the HTML component) and trigger (the Python event bridge).
const find = selector => element.querySelector(selector);
let busy = false, pending = null, dragging = null, lastSearch = null;
let version = find('.pb')?.dataset.version;
const values = form => Object.fromEntries(new FormData(form));

function send(action, data = {}) {
  if (busy) return;
  busy = true;
  // Close the browser's modal layer before Gradio updates the HTML in place.
  [...element.querySelectorAll('dialog[open]')].reverse().forEach(dialog => dialog.close());
  pending = {
    action,
    data:
      action === 'login'
        ? {email: data.email}
        : action === 'register'
          ? {full_name: data.full_name, email: data.email, role: data.role}
          : data,
  };
  find('.pb')?.classList.add('waiting');
  trigger('click', {payload: {action, data}});
}

function showEditor(kind, item = {}) {
  const dialog = find('#' + kind + '-dialog');
  if (!dialog) return;
  const form = dialog.querySelector('form');
  form.reset();
  form.querySelectorAll('input').forEach(field => field.setCustomValidity(''));
  form.elements.namedItem('id').value = '';
  for (const [key, val] of Object.entries(item)) {
    const input = form.elements.namedItem(key);
    if (input) input.value = val ?? '';
  }
  const del = dialog.querySelector('[data-op="delete-task"]');
  if (del) del.hidden = !item.id;
  dialog.querySelector('h2').textContent = (item.id ? 'Edit ' : 'New ') + kind;
  dialog.querySelector('.form-error').hidden = true;
  dialog.showModal();
  form.querySelector('input:not([type=hidden])')?.focus();
}

function showRegister(item = {}) {
  const dialog = find('#register-dialog');
  if (!dialog) return;
  const form = dialog.querySelector('form');
  form.reset();
  form.querySelectorAll('input').forEach(field => field.setCustomValidity(''));
  const passInput = form.elements.namedItem('password');
  if (passInput) {
    passInput.type = 'password';
    const revealBtn = passInput.closest('.prefix')?.querySelector('[data-op="reveal"]');
    if (revealBtn) revealBtn.setAttribute('aria-label', 'Show password');
  }
  for (const [key, val] of Object.entries(item)) {
    const input = form.elements.namedItem(key);
    if (input) input.value = val ?? '';
  }
  const err = dialog.querySelector('.form-error');
  if (err) err.hidden = true;
  dialog.showModal();
  (form.querySelector('input[name=full_name]') || form.querySelector('input'))?.focus();
}

function confirmation(kind, id, label) {
  const dialog = find('#confirm-dialog');
  if (!dialog) return;
  dialog.dataset.kind = kind;
  dialog.dataset.id = id;
  dialog.querySelector('h2').textContent = 'Delete ' + kind + '?';
  dialog.querySelector('.confirm-text').textContent = 'Delete “' + label + '”' +
    (kind === 'project' ? ' and all its tasks and history?' : ' and its history?') + ' This cannot be undone.';
  dialog.querySelector('[data-op="confirm-delete"]').textContent = 'Delete ' + kind;
  dialog.showModal();
}

function filter(form) {
  const args = values(form);
  lastSearch = document.activeElement?.name === 'search_title' ? args.search_title : null;
  send('filter', args);
}

// A new render (even for the same result) releases the submit lock.
// Failed writes restore the user's draft so errors never erase unsaved input.
new MutationObserver(() => {
  const root = find('.pb');
  if (!root || root.dataset.version === version) return;
  version = root.dataset.version;
  busy = false;
  find('.filters')?.reset();
  find('.shell')?.classList.remove('expanded');
  const request = pending;
  pending = null;
  if (!request) return;
  if (root.dataset.failed === '1') {
    if (request.action === 'login' && find('form[data-form=login] input[name=email]')) {
      find('form[data-form=login] input[name=email]').value = request.data.email || '';
      find('form[data-form=login] input[name=password]').value = '';
      find('form[data-form=login] input[name=password]').focus();
    }
    if (request.action === 'register' && find('#register-dialog')) {
      const loginErr = find('.login-form .form-error');
      const errText = loginErr?.textContent || 'Check the form and try again.';
      if (loginErr) loginErr.hidden = true;
      showRegister(request.data);
      const msg = find('#register-dialog .form-error');
      if (msg) {
        msg.hidden = false;
        msg.textContent = errText;
      }
      find('#register-dialog input[name=password]')?.focus();
    }
    if (['save_task', 'save_project'].includes(request.action)) {
      showEditor(request.action.split('_')[1], request.data);
      const msg = find('dialog[open] .form-error');
      if (msg) {
        msg.hidden = false;
        msg.textContent = find('.banner')?.textContent || 'Check the form and try again.';
      }
    }
  }
  if (request.action === 'filter' && lastSearch !== null) {
    const field = find('input[type=search]');
    if (field) {
      field.focus();
      field.setSelectionRange(field.value.length, field.value.length);
    }
  }
  if (['login', 'register', 'logout', 'dashboard', 'board', 'select'].includes(request.action)) {
    window.scrollTo(0, 0);
  }
}).observe(element, {childList: true, subtree: true, attributes: true, attributeFilter: ['data-version']});

element.addEventListener('submit', e => {
  const form = e.target.closest('[data-form]');
  if (!form) return;
  e.preventDefault();
  if (busy) return;
  if (form.dataset.form === 'filter') return filter(form);
  const title = form.querySelector('[name=title],[name=name],[name=full_name]');
  if (title && !title.value.trim()) {
    title.setCustomValidity('Enter a name or title.');
    title.reportValidity();
    return;
  }
  send(form.dataset.form, values(form));
});

element.addEventListener('input', e => e.target.setCustomValidity?.(''));

element.addEventListener('change', e => {
  if (e.target.matches('.filters select')) filter(e.target.form);
});

element.addEventListener('search', e => {
  if (e.target.matches('.filters input') && !e.target.value && !busy) filter(e.target.form);
}, true);

element.addEventListener('click', e => {
  const b = e.target.closest('[data-op]');
  if (!b || busy) return;
  e.preventDefault();
  const op = b.dataset.op;
  switch (op) {
    case 'menu':
      find('.shell')?.classList.toggle('expanded');
      break;
    case 'fill': {
      const emailInput = find('form[data-form=login] input[name=email]');
      const passInput = find('form[data-form=login] input[name=password]');
      if (emailInput) emailInput.value = b.dataset.email || '';
      if (passInput) passInput.value = b.dataset.pass || '';
      find('form[data-form=login] button.primary')?.focus();
      break;
    }
    case 'open-register':
      showRegister();
      break;
    case 'reveal': {
      const input = b.closest('.prefix')?.querySelector('input') || find('input[name=password]');
      if (!input) break;
      input.type = input.type === 'password' ? 'text' : 'password';
      b.setAttribute('aria-label', input.type === 'text' ? 'Hide password' : 'Show password');
      break;
    }
    case 'close':
      b.closest('dialog')?.close();
      break;
    case 'new-task':
      showEditor('task', {status: b.dataset.status || 'TODO'});
      break;
    case 'new-project':
      find('.shell')?.classList.remove('expanded');
      showEditor('project');
      break;
    case 'edit-task':
    case 'edit-project':
      showEditor(op.split('-')[1], JSON.parse(b.dataset.info));
      break;
    case 'delete-task': {
      const task = JSON.parse(find('.card[data-id="' + values(b.form).id + '"]').dataset.info);
      confirmation('task', task.id, task.title);
      break;
    }
    case 'delete-project':
      confirmation('project', b.dataset.id, b.dataset.name);
      break;
    case 'confirm-delete': {
      const info = b.closest('dialog').dataset;
      send('delete_' + info.kind, {id: info.id});
      break;
    }
    case 'select':
      send('select', {id: b.dataset.id});
      break;
    default:
      send(op);
  }
});

element.addEventListener('keydown', e => {
  if (e.key === 'Escape' && !find('dialog[open]')) find('.shell')?.classList.remove('expanded');
});

// Keyboard and touch users can make the same move in the task editor.
element.addEventListener('dragstart', e => {
  const card = e.target.closest('.card');
  if (!card || busy) return;
  dragging = {id: card.dataset.id, status: card.closest('.lane').dataset.status};
  e.dataTransfer.effectAllowed = 'move';
  e.dataTransfer.setData('text/plain', dragging.id);
  card.classList.add('dragging');
});

function endDrag() {
  dragging = null;
  element.querySelectorAll('.over,.dragging').forEach(x => x.classList.remove('over', 'dragging'));
}

element.addEventListener('dragend', endDrag);

element.addEventListener('dragover', e => {
  const lane = e.target.closest('.lane');
  if (!dragging || !lane) return;
  e.preventDefault();
  if (dragging.status !== lane.dataset.status) lane.classList.add('over');
});

element.addEventListener('dragleave', e => {
  const lane = e.target.closest('.lane');
  if (lane && !lane.contains(e.relatedTarget)) lane.classList.remove('over');
});

element.addEventListener('drop', e => {
  const lane = e.target.closest('.lane');
  if (!lane || !dragging) return;
  e.preventDefault();
  if (dragging.status !== lane.dataset.status) send('move', {id: dragging.id, status: lane.dataset.status});
  endDrag();
});