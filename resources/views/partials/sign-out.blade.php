<form class="{{ $formClass }}" method="post" action="{{ route('demo.logout') }}">
    @csrf
    <button class="profile-action sign-out" type="submit">
        <span class="sign-out-icon" aria-hidden="true">→</span>
        Se déconnecter
    </button>
</form>
