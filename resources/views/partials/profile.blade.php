<div class="account-controls" data-tour-target="compte">
    @include('partials.sign-out', ['formClass' => 'sign-out-desktop'])

    <details class="profile-menu" id="profile-menu">
        <summary aria-label="Menu du profil de Yassine Benali">
            <span class="avatar" aria-hidden="true">YB</span>
            <span class="profile-caption" aria-hidden="true">Yassine Benali</span>
        </summary>
        <div class="profile-panel">
            <p class="profile-name">Yassine Benali</p>
            <a class="profile-action" href="{{ route('overview') }}" data-back><x-icon name="arrow-left" /> Retour</a>
            @include('partials.sign-out', ['formClass' => 'sign-out-mobile'])
        </div>
    </details>
</div>
