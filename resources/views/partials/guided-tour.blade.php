<dialog class="guided-tour" aria-labelledby="tour-title" aria-describedby="tour-description">
    <div class="tour-spotlight" aria-hidden="true"></div>
    <section class="tour-card">
        <div class="tour-header">
            <span class="tour-emblem"><x-icon name="graduation-cap" /></span>
            <div>
                <p class="eyebrow">Visite guidée</p>
                <p class="tour-count" data-tour-count></p>
            </div>
            <button type="button" class="tour-skip" data-tour-close>Passer</button>
        </div>
        <h2 id="tour-title" tabindex="-1"></h2>
        <p id="tour-description"></p>
        <div class="tour-track" data-tour-track aria-hidden="true"></div>
        <div class="tour-actions">
            <button type="button" class="tour-previous" data-tour-prev><x-icon name="arrow-left" /> Précédent</button>
            <button type="button" class="primary tour-next" data-tour-next><span>Suivant</span><x-icon name="arrow-right" /></button>
        </div>
    </section>
</dialog>

@push('scripts')
    <script src="{{ asset('assets/guided-tour.js') }}" defer></script>
@endpush
