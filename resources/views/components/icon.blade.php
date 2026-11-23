@props(['name'])

<svg {{ $attributes->class('ui-icon') }} aria-hidden="true" focusable="false" width="24" height="24" viewBox="0 0 24 24">
    <use href="{{ asset('assets/icons.svg') }}#{{ $name }}"></use>
</svg>
