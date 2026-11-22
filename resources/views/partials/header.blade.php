<header>
    <div class="header-group">
        <span class="crumb">Espace professeur</span>
        <span class="slash" aria-hidden="true">/</span>
        <strong>Vue d’ensemble</strong>
    </div>
    <div class="header-group">
        <span class="badge">Espace démo</span>
        <button class="notification" aria-label="Notifications" data-screen="Notifications" data-detail="Vous n’avez aucune notification dans cet espace de démonstration.">
            <span aria-hidden="true">♧</span>
        </button>
        <details class="profile-menu" id="profile-menu">
            <summary aria-label="Menu du profil de Yassine Benali">
                <span class="avatar" aria-hidden="true">YB</span>
                <span class="profile">Yassine Benali</span>
                <span aria-hidden="true">▾</span>
            </summary>
            <div class="profile-panel">
                <p class="profile-name">Yassine Benali</p>
                <a class="profile-action" href="{{ route('overview') }}" data-back>← Retour</a>
                <fieldset class="theme-options">
                    <legend>Apparence</legend>
                    <label><input type="radio" name="theme" value="light" checked> Clair</label>
                    <label><input type="radio" name="theme" value="dark"> Sombre</label>
                </fieldset>
                <form method="post" action="{{ route('demo.logout') }}">
                    @csrf
                    <button class="profile-action sign-out" type="submit">Se déconnecter</button>
                </form>
            </div>
        </details>
    </div>
</header>
