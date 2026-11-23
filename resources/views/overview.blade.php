@extends('layouts.cap-mentor', ['pageTitle' => 'Vue d’ensemble', 'dashboard' => true])

@section('content')
<main class="overview">
  <div class="intro">
    <div><h1>Bonjour, Yassine.</h1><p>Chaque élève mérite de prendre confiance.</p></div>
  </div>
  <div class="featured">
    <section class="hero" data-tour-target="module" aria-labelledby="hero-title">
      <div>
        <p class="eyebrow">Votre prochaine victoire</p>
        <h2 id="hero-title">La confiance commence dès la première rencontre.</h2>
        <p>Apprenez à rassurer un parent inquiet, sans surpromettre.</p>
        <div class="hero-actions"><button class="primary" data-screen="Les mots qui rassurent" data-detail="Module 2 sur 5. Entraînez-vous à écouter un parent inquiet et à reformuler sa préoccupation.">Reprendre le module <x-icon name="arrow-right" /></button><small>8 min · Module 2 sur 5</small></div>
      </div>
    </section>
    <section class="panel progress-card" data-tour-target="progression" aria-labelledby="journey-title">
      <h2 id="journey-title">Votre parcours essentiel</h2>
      <strong>20 <sup>%</sup></strong>
      <small>1 module validé sur 5</small>
      <progress value="1" max="5" aria-label="Modules validés">20 %</progress>
      <button class="text-button" data-screen="Ma formation" data-detail="Votre parcours compte cinq modules. Vous avez validé le premier et pouvez reprendre le deuxième.">Voir ma formation <x-icon name="arrow-right" /></button>
    </section>
  </div>
  <section class="quick-actions" data-tour-target="raccourcis" aria-label="Actions rapides">
    <button class="panel quick-action" data-screen="Agent vocal" data-detail="Aperçu de l’exercice « Rassurer un parent ». Préparez une question ouverte pour accueillir l’inquiétude du parent.">
      <span class="action-icon"><x-icon name="mic" /></span>
      <span><strong>S’entraîner avec l’agent vocal</strong><small>Simuler un échange avec un parent</small></span>
      <x-icon name="arrow-right" class="action-arrow" />
    </button>
    <button class="panel quick-action" data-screen="Préparer le prochain cours" data-detail="Bibliothèque · Retrouvez vos ressources enregistrées pour votre prochain cours.">
      <span class="action-icon"><x-icon name="book-open" /></span>
      <span><strong>Préparer le prochain cours</strong><small>Retrouver les ressources enregistrées</small></span>
      <x-icon name="arrow-right" class="action-arrow" />
    </button>
  </section>
  <div class="lower">
    <section class="panel plan" data-tour-target="plan" aria-labelledby="plan-title">
      <div class="plan-heading"><h2 id="plan-title">Votre plan du jour</h2><small>Environ 15 min</small></div>
      <ol>
        <li><button data-screen="Les mots qui rassurent" data-detail="Formation express · La première rencontre. Exercez-vous à reformuler ce qu’un parent vous confie."><span class="step" aria-hidden="true">01</span><span class="step-text"><strong>Les mots qui rassurent</strong><small>Formation express · La première rencontre</small></span><small class="duration">8 min <x-icon name="arrow-right" /></small></button></li>
        <li><button data-screen="Rassurer un parent" data-detail="Réunion guidée. Le parent vous dit que son enfant a perdu confiance. Quelle question lui poseriez-vous ?"><span class="step" aria-hidden="true">02</span><span class="step-text"><strong>« Mon enfant a perdu confiance. »</strong><small>Réunion guidée · Rassurer un parent</small></span><small class="duration">5 min <x-icon name="arrow-right" /></small></button></li>
        <li><button data-screen="Préparer le prochain cours" data-detail="Bibliothèque · Retrouvez vos ressources enregistrées pour votre prochain cours."><span class="step" aria-hidden="true">03</span><span class="step-text"><strong>Préparer le prochain cours</strong><small>Bibliothèque · Vos ressources enregistrées</small></span><small class="duration">2 min <x-icon name="arrow-right" /></small></button></li>
      </ol>
    </section>
    <section class="panel tip" data-tour-target="conseil" aria-labelledby="tip-title">
      <p class="eyebrow">Le réflexe relationnel</p>
      <h2 id="tip-title">Écouter avant<br> de proposer.</h2>
      <blockquote>« Qu’est-ce qui vous préoccupe le plus dans sa scolarité aujourd’hui ? »</blockquote>
      <p class="meta">Une question ouverte pour accueillir l’inquiétude et construire la confiance.</p>
      <button class="text-button" data-screen="Boîte à phrases" data-detail="Autre question ouverte à essayer : « À quel moment votre enfant se sent-il le plus à l’aise en classe ? »">Explorer la boîte à phrases <x-icon name="arrow-right" /></button>
    </section>
  </div>
  <section class="metrics" data-tour-target="indicateurs" aria-label="Indicateurs">
    <article class="panel metric"><h2>Fidélisation des élèves</h2><div><strong>88 %</strong><span>+ 8 pts ce mois-ci</span></div><small>Élèves encore actifs après 30 jours</small></article>
    <article class="panel metric"><h2>Entraînements réalisés</h2><div><strong>06</strong><span>2 cette semaine</span></div><small>Des situations proches du réel</small></article>
    <article class="panel metric"><h2>Confiance à l’oral</h2><div><strong>4,2 / 5</strong><span>+ 0,6 point</span></div><small>Bilan de vos entretiens guidés</small></article>
  </section>
  <section class="panel shortcuts" data-tour-target="liens" aria-label="Raccourcis">
    <div><h3>Ne restez pas seul face aux premières séances.</h3><p class="meta">Échangez entre régions et préparez vos cours avec un mentor.</p><button class="text-button" data-screen="Communauté">Ouvrir la communauté <x-icon name="arrow-right" /></button></div>
    <div><h3>Votre salle, à votre rythme.</h3><p class="meta">Reliez élèves, établissements et chapitres, puis actualisez leur avancement.</p><button class="text-button" data-screen="Mes classes">Organiser mes classes <x-icon name="arrow-right" /></button></div>
  </section>
</main>
<dialog id="screen-preview" aria-labelledby="preview-title">
  <h2 id="preview-title"></h2>
  <p id="preview-description"></p>
  <form method="dialog"><button class="primary">Fermer</button></form>
</dialog>
@include('partials.guided-tour')
@endsection
