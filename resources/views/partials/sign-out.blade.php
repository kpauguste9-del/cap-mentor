<form class="{{ $formClass }}" method="post" action="{{ route('demo.logout') }}">
    @csrf
    <button class="profile-action sign-out" type="submit">
        <x-icon name="log-out" />
        Se déconnecter
    </button>
</form>
