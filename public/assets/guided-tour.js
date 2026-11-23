const guidedTour = document.querySelector('.guided-tour');

if (guidedTour) {
  const steps = [
    ['module', 'Reprenez votre formation', 'Utilisez « Reprendre le module » pour continuer la leçon en cours et vous préparer à votre prochain entretien.'],
    ['progression', 'Suivez votre progression', 'Repérez le nombre de modules validés. « Voir ma formation » ouvre l’aperçu du parcours complet.'],
    ['raccourcis', 'Passez à la pratique', 'Ouvrez l’aperçu de l’agent vocal pour vous entraîner, ou retrouvez vos ressources pour préparer le prochain cours.'],
    ['plan', 'Choisissez votre prochaine activité', 'Le plan du jour réunit une leçon, une mise en situation et une préparation de cours. Sélectionnez une ligne pour ouvrir son aperçu.'],
    ['conseil', 'Trouvez les mots justes', 'La boîte à phrases propose des questions ouvertes à réutiliser lors de vos échanges avec les parents.'],
    ['indicateurs', 'Repérez vos progrès', 'Consultez les indicateurs de démonstration sur le suivi des élèves, vos entraînements et votre aisance à l’oral.'],
    ['liens', 'Retrouvez vos espaces de travail', 'Les raccourcis du bas ouvrent la communauté et les outils de gestion de classe.'],
    ['navigation', 'Explorez les rubriques', 'Le menu donne accès à la formation, à l’agent vocal, à la bibliothèque, à vos classes, à la communauté et aux cas du terrain.'],
    ['apparence', 'Adaptez votre espace', 'Le soleil passe en mode clair et la lune en mode sombre. La cloche ouvre les notifications et le bouton « ? » relance cette visite.'],
    ['compte', 'Retrouvez votre profil', 'Ouvrez le cercle avec vos initiales pour revenir en arrière. La déconnexion est au-dessus du profil sur ordinateur et dans son menu sur mobile.'],
  ];

  const storageKey = 'cap-mentor-tour-v1';
  const title = guidedTour.querySelector('#tour-title');
  const description = guidedTour.querySelector('#tour-description');
  const count = guidedTour.querySelector('[data-tour-count]');
  const track = guidedTour.querySelector('[data-tour-track]');
  const card = guidedTour.querySelector('.tour-card');
  const spotlight = guidedTour.querySelector('.tour-spotlight');
  const previous = guidedTour.querySelector('[data-tour-prev]');
  const next = guidedTour.querySelector('[data-tour-next]');
  const launch = document.querySelector('[data-tour-launch]');
  const navigation = document.querySelector('#menu');
  let current = 0;
  let scrollBeforeTour = 0;
  let navigationWasOpen = false;
  let returnFocus;

  function stepTarget(key) {
    const selector = key === 'compte' && matchMedia('(max-width: 760px)').matches
      ? '#profile-menu summary'
      : '[data-tour-target="' + key + '"]';
    return document.querySelector(selector);
  }

  function placeTour() {
    const target = stepTarget(steps[current][0]);
    const rect = target.getBoundingClientRect();
    const viewportWidth = document.documentElement.clientWidth;
    const viewportHeight = window.innerHeight;
    const margin = 12;
    const gap = 16;
    const left = Math.max(4, rect.left - 5);
    const top = Math.max(4, rect.top - 5);
    const right = Math.min(viewportWidth - 4, rect.right + 5);
    const bottom = Math.min(viewportHeight - 4, rect.bottom + 5);
    Object.assign(spotlight.style, {
      left: left + 'px',
      top: top + 'px',
      width: Math.max(0, right - left) + 'px',
      height: Math.max(0, bottom - top) + 'px',
    });

    const width = card.offsetWidth;
    const height = card.offsetHeight;
    let x = left;
    let y = bottom + gap;
    if (right + gap + width <= viewportWidth - margin) {
      x = right + gap;
      y = top;
    } else if (left - gap - width >= margin) {
      x = left - gap - width;
      y = top;
    } else if (y + height > viewportHeight - margin) {
      y = top - height - gap;
      if (y < margin) {
        y = top > viewportHeight - bottom ? margin : viewportHeight - height - margin;
      }
    }
    card.style.left = Math.max(margin, Math.min(x, viewportWidth - width - margin)) + 'px';
    card.style.top = Math.max(margin, Math.min(y, viewportHeight - height - margin)) + 'px';
  }

  function showStep() {
    const [key, heading, copy] = steps[current];
    navigation.open = key === 'navigation' || !matchMedia('(max-width: 760px)').matches || navigationWasOpen;
    const target = stepTarget(key);
    const rect = target.getBoundingClientRect();
    if (rect.top < 12 || rect.bottom > window.innerHeight - 12) {
      target.scrollIntoView({ block: 'center', behavior: 'instant' });
    }
    title.textContent = heading;
    description.textContent = copy;
    count.textContent = 'Étape ' + (current + 1) + ' sur ' + steps.length;
    track.style.setProperty('--tour-progress', (current + 1) / steps.length * 100 + '%');
    previous.disabled = current === 0;
    next.querySelector('span').textContent = current === steps.length - 1 ? 'Terminer' : 'Suivant';
    placeTour();
    title.focus({ preventScroll: true });
  }

  function startTour() {
    current = 0;
    scrollBeforeTour = window.scrollY;
    navigationWasOpen = navigation.open;
    returnFocus = document.activeElement;
    guidedTour.showModal();
    showStep();
  }

  launch.hidden = false;
  launch.addEventListener('click', startTour);
  guidedTour.querySelector('[data-tour-close]').addEventListener('click', () => guidedTour.close());
  previous.addEventListener('click', () => {
    current -= 1;
    showStep();
  });
  next.addEventListener('click', () => {
    if (current === steps.length - 1) {
      guidedTour.close();
    } else {
      current += 1;
      showStep();
    }
  });
  guidedTour.addEventListener('close', () => {
    try {
      localStorage.setItem(storageKey, 'seen');
    } catch {
      // The guide remains usable when browser storage is disabled.
    }
    navigation.open = navigationWasOpen;
    window.scrollTo({ top: scrollBeforeTour, behavior: 'instant' });
    (returnFocus === document.body ? launch : returnFocus).focus({ preventScroll: true });
  });
  window.addEventListener('resize', () => {
    if (guidedTour.open) {
      showStep();
    }
  });
  window.addEventListener('scroll', () => {
    if (guidedTour.open) {
      placeTour();
    }
  }, { passive: true, capture: true });

  try {
    if (!localStorage.getItem(storageKey)) {
      startTour();
    }
  } catch {
    // Avoid reopening the tour on every page when storage is unavailable.
  }
}
