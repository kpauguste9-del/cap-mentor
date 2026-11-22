<details class="profile-menu" id="profile-menu">
    <summary aria-label="Menu du profil de Yassine Benali">
        <span class="avatar" aria-hidden="true">YB</span>
        <span class="profile-caption" aria-hidden="true">Yassine Benali</span>
    </summary>
    <div class="profile-panel">
        <p class="profile-name">Yassine Benali</p>
        <a class="profile-action" href="{{ route('overview') }}" data-back>← Retour</a>
        <form method="post" action="{{ route('demo.logout') }}">
            @csrf
            <button class="profile-action sign-out" type="submit">Se déconnecter</button>
        </form>
    </div>
</details>
