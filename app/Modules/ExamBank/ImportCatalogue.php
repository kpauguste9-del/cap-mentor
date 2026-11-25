<?php

declare(strict_types=1);

namespace App\Modules\ExamBank;

use Illuminate\Support\Facades\DB;
use RuntimeException;

final class ImportCatalogue
{
    public function import(string $path): int
    {
        $file = fopen($path, 'rb');
        if ($file === false) {
            throw new RuntimeException('Catalogue CSV inaccessible.');
        }

        try {
            return DB::transaction(function () use ($file): int {
                $headers = fgetcsv($file, escape: '');
                if ($headers === false) {
                    throw new RuntimeException('Catalogue CSV vide.');
                }
                $headers[0] = preg_replace('/^\xEF\xBB\xBF/', '', (string) $headers[0]);
                if (array_diff(['id', 'titre', 'niveau', 'themes', 'url', 'lien_sujet', 'lien_corrige'], $headers)) {
                    throw new RuntimeException('En-têtes du catalogue CSV invalides.');
                }

                $count = 0;
                while (($values = fgetcsv($file, escape: '')) !== false) {
                    if ($values === [null]) {
                        continue;
                    }
                    if (count($values) !== count($headers)) {
                        throw new RuntimeException('Ligne CSV incomplète.');
                    }
                    $row = array_combine($headers, $values);
                    $id = trim((string) $row['id']);
                    $level = ExamLevel::normalize((string) $row['niveau']);
                    $title = trim((string) $row['titre']);
                    $url = $this->url($row['url']);
                    if ($id === '' || $level === '' || $title === '' || $url === null) {
                        throw new RuntimeException('Référence du catalogue invalide à la ligne '.($count + 2).'.');
                    }

                    DB::table('cap_exam_entries')->upsert([[
                        'external_id' => $id, 'title' => $title, 'level' => $level,
                        'topics' => (string) $row['themes'], 'source_url' => $url,
                        'stream' => $row['filiere'] ?? null,
                        'language' => $row['langue'] ?? null,
                        'exam_kind' => $row['type_epreuve'] ?? null,
                        'subject_url' => $this->url($row['lien_sujet']),
                        'answer_url' => $this->url($row['lien_corrige']),
                        'search_text' => $title.' '.$row['themes'],
                    ]], ['external_id'], ['title', 'level', 'topics', 'stream', 'language', 'exam_kind', 'source_url', 'subject_url', 'answer_url', 'search_text']);
                    $count++;
                }

                return $count;
            });
        } finally {
            fclose($file);
        }
    }

    private function url(?string $value): ?string
    {
        $value = trim($value ?? '');
        if (preg_match('/[\x00-\x1F\x7F]/', $value) === 1) {
            return null;
        }
        $value = preg_replace_callback('/[^\x21-\x7E]+/u', static fn (array $part): string => rawurlencode($part[0]), $value) ?? '';

        return filter_var($value, FILTER_VALIDATE_URL)
            && in_array(parse_url($value, PHP_URL_SCHEME), ['https', 'http'], true)
            ? $value : null;
    }
}
