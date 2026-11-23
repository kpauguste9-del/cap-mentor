<!doctype html>
<html lang="fr">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{{ $pageTitle }} · Cap Mentor</title>
    <script src="{{ asset('assets/theme.js') }}"></script>
    <link rel="stylesheet" href="{{ asset('assets/cap-mentor.css') }}">
    <script src="{{ asset('assets/cap-mentor.js') }}" defer></script>
</head>
<body @class(['dashboard' => $dashboard ?? false, 'login-page' => ! ($dashboard ?? false)])>
    @if ($dashboard ?? false)
        @include('partials.sidebar')
        @include('partials.header')
    @endif

    @yield('content')
    @stack('scripts')
</body>
</html>
