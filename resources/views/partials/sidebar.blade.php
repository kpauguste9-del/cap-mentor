<aside class="sidebar" aria-label="Navigation de Cap Mentor">
  <div class="sidebar-content">
    <p class="brand"><span class="brand-mark"><x-icon name="graduation-cap" /></span><span class="brand-name">Cap <span>Mentor</span></span></p>
    <details id="menu" open>
      <summary class="eyebrow">L’académie des profs <x-icon name="chevron-down" class="navigation-chevron" /></summary>
      <nav aria-label="Sections" data-tour-target="navigation">
        <button aria-current="page"><x-icon name="layout-dashboard" />Vue d’ensemble</button>
        <button data-screen="Ma formation"><x-icon name="graduation-cap" />Ma formation</button>
        <button data-screen="Agent vocal"><x-icon name="mic" />Agent vocal</button>
        <button data-screen="Bibliothèque"><x-icon name="library" />Bibliothèque</button>
        <button data-screen="Mes classes"><x-icon name="users-round" />Mes classes</button>
        <button data-screen="Communauté"><x-icon name="messages-square" />Communauté</button>
        <button data-screen="Cas du terrain"><x-icon name="clipboard-list" />Cas du terrain</button>
      </nav>
    </details>
    <div class="sidebar-bottom">
      <div class="encourage">
        <p class="eyebrow meta">Un peu chaque jour</p>
        <h3>10 minutes pour faire la différence.</h3>
        <button class="text-button" data-screen="Ma formation"><span>Reprendre mon parcours</span> <x-icon name="arrow-right" /></button>
      </div>
      <button class="text-button" data-screen="Besoin d’un conseil ?" data-detail="Les ressources de la bibliothèque vous aident à préparer vos prochaines séances."><x-icon name="circle-help" /> Besoin d’un conseil ?</button>
      <small>Fait pour enseigner, au Maroc.</small>
    </div>
  </div>
  @include('partials.profile')
</aside>
