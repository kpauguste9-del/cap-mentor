const preview = document.querySelector('dialog');

if (preview) {
  for (const button of document.querySelectorAll('[data-screen]')) {
    button.addEventListener('click', () => {
      preview.querySelector('#preview-title').textContent = button.dataset.screen;
      preview.querySelector('#preview-description').textContent =
        button.dataset.detail || 'Cette section sera disponible dans une prochaine étape du prototype.';
      preview.showModal();
    });
  }
}

const menu = document.querySelector('#menu');
if (menu) {
  const mobile = matchMedia('(max-width: 760px)');
  function adaptMenu() {
    menu.open = !mobile.matches;
  }
  adaptMenu();
  mobile.addEventListener('change', adaptMenu);
}

const profile = document.querySelector('#profile-menu');
if (profile) {
  const trigger = profile.querySelector('summary');
  document.addEventListener('click', event => {
    if (!profile.contains(event.target)) {
      profile.open = false;
    }
  });
  profile.addEventListener('keydown', event => {
    if (event.key === 'Escape' && profile.open) {
      profile.open = false;
      trigger.focus();
    }
  });

  for (const choice of profile.querySelectorAll('[name="theme"]')) {
    choice.checked = choice.value === (document.documentElement.dataset.theme || 'light');
    choice.addEventListener('change', () => {
      document.documentElement.dataset.theme = choice.value;
      try {
        localStorage.setItem('cap-mentor-theme', choice.value);
      } catch {
        // Keep the selected theme for the current page.
      }
    });
  }

  profile.querySelector('[data-back]').addEventListener('click', event => {
    profile.open = false;
    const previous = document.referrer && new URL(document.referrer);
    if (history.length > 1 && previous && previous.origin === location.origin &&
        previous.pathname !== location.pathname) {
      event.preventDefault();
      history.back();
    }
  });

  window.addEventListener('pageshow', event => {
    if (event.persisted) {
      location.reload();
    }
  });
}
