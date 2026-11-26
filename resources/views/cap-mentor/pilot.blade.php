<!doctype html>
<html lang="fr">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="csrf-token" content="{{ csrf_token() }}">
    <title>Préparer une séance | Cap Mentor</title>
    <style>
        body { margin: 0; background: #f8f4ec; color: #202720; font: 1rem/1.55 system-ui, sans-serif; }
        main { max-width: 48rem; margin: 3rem auto; padding: 0 1rem; }
        h1 { font-family: Georgia, serif; font-size: clamp(2rem, 6vw, 3rem); }
        form, article { background: white; padding: 1.3rem; border-radius: .7rem; margin-block: 1rem; }
        label { display: block; margin-block: .6rem .25rem; }
        input, select, textarea, button { font: inherit; padding: .45rem; }
        textarea { display: block; width: 100%; box-sizing: border-box; }
        button { display: block; margin-block-start: 1rem; background: #285345; color: white; border: 0; border-radius: .35rem; padding-inline: 1rem; }
        a { color: #285345; }
    </style>
</head>
<body>
<main>
    <h1>Préparer une séance</h1>
    @if (!$connected)
        <form method="post" action="{{ url('/cap-mentor/connexion') }}">
            @csrf
            <label for="email">Adresse e-mail</label>
            <input type="email" name="email" id="email" value="{{ old('email') }}" autocomplete="username" required>
            <label for="password">Mot de passe</label>
            <input type="password" name="password" id="password" autocomplete="current-password" required>
            @error('email') <p role="alert">Les identifiants sont incorrects.</p> @enderror
            <button type="submit">Se connecter</button>
        </form>
    @else
        <form id="lesson-form">
            <label for="level">Niveau scolaire</label>
            <select name="level" id="level">
                <option value="TC">Tronc commun</option>
                <option value="1BAC">1re année du bac</option>
                <option value="2BAC">2e année du bac</option>
                <option value="1AC">1re année du collège</option>
                <option value="2AC">2e année du collège</option>
                <option value="3AC">3e année du collège</option>
            </select>
            <label for="mastery">Acquis sur la compétence</label>
            <select name="mastery" id="mastery">
                <option value="inconnus">À déterminer</option>
                <option value="consolidation">En consolidation</option>
                <option value="approfondissement">Prêts à approfondir</option>
            </select>
            <label for="duration">Durée en minutes</label>
            <input type="number" name="duration_minutes" id="duration" min="5" max="240" value="55" required>
            <label for="message">Objectif ou modification de la séance</label>
            <textarea name="message" id="message" rows="3" maxlength="800" required></textarea>
            <button type="submit">Envoyer</button>
        </form>
        <p id="status" role="status"></p>
        <section id="conversation" aria-label="Conversation"></section>
        <script>
            const form = document.querySelector('#lesson-form');
            const button = form.querySelector('button');
            const status = document.querySelector('#status');
            const conversation = document.querySelector('#conversation');
            const token = document.querySelector('meta[name="csrf-token"]').content;
            const endpoint = @json(url('/cap-mentor/seances'));
            let previousId = null;
            let previousLevel = null;

            function element(parent, tag, text) {
                const node = document.createElement(tag);
                node.textContent = text;
                parent.append(node);
                return node;
            }

            async function request(url, options = {}) {
                const response = await fetch(url, {
                    ...options,
                    headers: {'Accept': 'application/json', 'Content-Type': 'application/json', 'X-CSRF-TOKEN': token},
                });
                if (!response.ok) throw new Error('Requête indisponible');
                return response.json();
            }

            form.addEventListener('submit', async (event) => {
                event.preventDefault();
                button.disabled = true;
                status.textContent = 'Préparation de la séance en cours…';
                const context = Object.fromEntries(new FormData(form));
                context.previous_id = context.level === previousLevel ? previousId : null;

                try {
                    const {id} = await request(endpoint, {method: 'POST', body: JSON.stringify(context)});
                    for (let attempt = 0; attempt < 55; attempt++) {
                        await new Promise(resolve => setTimeout(resolve, 2000));
                        const {status: state, result} = await request(endpoint + '/' + encodeURIComponent(id));
                        if (state === 'failed') {
                            status.textContent = result?.error_code === 'provider_unavailable'
                                ? 'Le service IA est momentanément indisponible. Réessayez dans quelques instants.'
                                : 'La préparation de la séance a échoué. Vous pouvez relancer la demande.';
                            return;
                        }
                        if (state !== 'ready') {
                            status.textContent = state === 'queued' ? 'Demande en attente…' : 'Préparation de la séance en cours…';
                            continue;
                        }

                        previousId = id;
                        previousLevel = context.level;
                        const turn = document.createElement('article');
                        element(turn, 'h2', context.message);
                        element(turn, 'p', result.lesson.reply);
                        const phases = element(turn, 'ol', '');
                        result.lesson.steps.forEach(step => element(phases, 'li', step));
                        const selections = [];
                        for (const exercise of result.exercises) {
                            const label = element(turn, 'label', '');
                            const choice = document.createElement('input');
                            choice.type = 'checkbox';
                            choice.value = exercise.id;
                            const hasExcerpt = typeof exercise.excerpt === 'string' && exercise.excerpt.trim() !== '';
                            label.append(choice, hasExcerpt ? ' Ajouter l’extrait à la fiche' : ' Ajouter le lien à la fiche');
                            selections.push(choice);
                            const link = element(turn, 'a', exercise.title);
                            const destination = new URL(exercise.subject_url || exercise.source_url);
                            if (['https:', 'http:'].includes(destination.protocol)) {
                                link.href = destination.href;
                            }
                            const availability = hasExcerpt
                                ? 'Extrait disponible · à relire avant diffusion'
                                : 'Référence seule · énoncé absent de la fiche';
                            const page = exercise.page ? ' · Page ' + exercise.page : '';
                            element(turn, 'p', availability + page + ' · ' + exercise.reason);
                        }
                        if (selections.length) {
                            const download = element(turn, 'button', 'Télécharger la fiche LaTeX');
                            download.addEventListener('click', async () => {
                                const exercises = selections.filter(input => input.checked).map(input => Number(input.value));
                                if (!exercises.length) {
                                    status.textContent = 'Sélectionnez au moins un exercice.';
                                    return;
                                }
                                try {
                                    const response = await fetch(endpoint + '/' + encodeURIComponent(id) + '/fiche', {
                                        method: 'POST',
                                        headers: {'Accept': 'application/json', 'Content-Type': 'application/json', 'X-CSRF-TOKEN': token},
                                        body: JSON.stringify({exercises, profile: /^[123]AC$/.test(context.level) ? 'college' : 'lycee'}),
                                    });
                                    if (!response.ok) throw new Error('Export indisponible');
                                    const url = URL.createObjectURL(await response.blob());
                                    const link = document.createElement('a');
                                    link.href = url;
                                    link.download = 'fiche.tex';
                                    link.click();
                                    setTimeout(() => URL.revokeObjectURL(url), 1000);
                                } catch {
                                    status.textContent = 'La fiche LaTeX est indisponible.';
                                }
                            });
                        } else {
                            const searchMessages = {
                                level_unavailable: 'Le catalogue ne contient encore aucune épreuve pour ce niveau.',
                                query_needed: 'Précisez la notion pour rechercher des épreuves.',
                                no_match: 'Aucune référence adaptée à cette demande dans le catalogue.',
                            };
                            element(turn, 'p', searchMessages[result.search_status] ?? searchMessages.no_match);
                        }
                        conversation.prepend(turn);
                        form.elements.message.value = '';
                        status.textContent = 'Proposition prête.';
                        return;
                    }
                    status.textContent = 'La demande est toujours en cours. Réessayez dans un instant.';
                } catch {
                    status.textContent = 'La séance est indisponible. Réessayez dans un instant.';
                } finally {
                    button.disabled = false;
                }
            });
        </script>
    @endif
</main>
</body>
</html>
