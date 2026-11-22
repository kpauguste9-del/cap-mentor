@extends('layouts.cap-mentor', ['pageTitle' => 'Connexion'])

@section('content')
<main class="login-shell">
    <section class="panel login-card" aria-labelledby="login-title">
        <p class="brand">Cap <span>Mentor</span></p>
        <h1 id="login-title">Connexion de démonstration</h1>
        <p>Accédez à l’espace professeur avec le profil de démonstration de Yassine Benali.</p>
        <form method="post" action="{{ route('demo.signin') }}">
            @csrf
            <button type="submit" class="primary">Entrer dans la démo →</button>
        </form>
    </section>
</main>
@endsection
