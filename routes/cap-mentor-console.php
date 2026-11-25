<?php

declare(strict_types=1);

use App\Modules\ExamBank\ImportCatalogue;
use App\Modules\ExamBank\IndexExamPdf;
use App\Modules\Learning\PrepareLesson;
use App\Modules\Learning\VerifiedObservations;
use Illuminate\Support\Facades\Artisan;
use Illuminate\Support\Facades\Validator;

Artisan::command('cap-mentor:importer {csv}', function (ImportCatalogue $catalogue): int {
    $count = $catalogue->import($this->argument('csv'));
    $this->info($count.' références importées.');

    return 0;
})->purpose('Importe le catalogue de la banque marocaine');

Artisan::command('cap-mentor:seance {message} {niveau} {maitrise} {--duree=55} {--observations=} {--professeur=}', function (PrepareLesson $prepare, VerifiedObservations $observations): int {
    $context = Validator::make([
        'message' => $this->argument('message'),
        'level' => $this->argument('niveau'),
        'mastery' => $this->argument('maitrise'),
        'duration_minutes' => $this->option('duree'),
    ], [
        'message' => ['required', 'string', 'max:800'],
        'level' => ['required', 'string', 'max:80'],
        'mastery' => ['required', 'string', 'max:100'],
        'duration_minutes' => ['required', 'integer', 'between:5,240'],
    ])->validate();

    if ($this->option('observations') !== null) {
        $credential = config('cap-mentor.observer_credential');
        $teacher = $this->option('professeur');
        if (! is_string($credential) || $credential === '' || ! is_string($teacher) || $teacher === '') {
            $this->error('Un identifiant de professeur et le code officiel du certificat sont requis.');

            return 1;
        }
        $context['observations'] = $observations->load($this->option('observations'), $teacher, $credential);
    }

    $this->line(json_encode($prepare($context), JSON_THROW_ON_ERROR | JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES));

    return 0;
})->purpose('Propose une séance et des références adaptées');

Artisan::command('cap-mentor:indexer-pdf {reference} {pdf}', function (IndexExamPdf $indexer): int {
    $count = $indexer->index($this->argument('reference'), $this->argument('pdf'));
    $this->info($count.' extraits indexés.');

    return 0;
})->purpose('Indexe un PDF local vérifié et rattaché au catalogue');

Artisan::command('cap-mentor:indexer-lot {manifest}', function (IndexExamPdf $indexer): int {
    $manifest = realpath($this->argument('manifest'));
    if ($manifest === false || ! is_file($manifest)) {
        $this->error('Manifeste inaccessible.');

        return 1;
    }
    $entries = json_decode(file_get_contents($manifest), true, flags: JSON_THROW_ON_ERROR);
    if (! is_array($entries) || array_is_list($entries)) {
        $this->error('Le manifeste doit associer chaque référence à un fichier PDF local.');

        return 1;
    }
    $failures = 0;
    foreach ($entries as $reference => $path) {
        try {
            if (! is_string($path) || $path === '') {
                throw new InvalidArgumentException('Chemin PDF vide ou invalide.');
            }
            $local = str_starts_with($path, '/') ? $path : dirname($manifest).'/'.$path;
            $count = $indexer->index((string) $reference, $local);
            $this->info($reference.' · '.$count.' extraits');
        } catch (Throwable $error) {
            $failures++;
            $this->error($reference.' · '.$error->getMessage());
        }
    }

    return $failures === 0 ? 0 : 1;
})->purpose('Indexe un lot de PDF locaux vérifiés');
