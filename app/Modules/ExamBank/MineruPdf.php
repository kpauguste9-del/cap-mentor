<?php

declare(strict_types=1);

namespace App\Modules\ExamBank;

use Illuminate\Support\Facades\Http;
use RuntimeException;
use ZipArchive;

final class MineruPdf
{
    /** @return array<int, string> */
    public function pages(string $pdf, string $endpoint): array
    {
        $archive = tmpfile();
        $input = fopen($pdf, 'rb');
        if ($archive === false || $input === false) {
            throw new RuntimeException('Impossible de préparer le PDF pour MinerU.');
        }

        $zip = new ZipArchive;
        try {
            $path = stream_get_meta_data($archive)['uri'];
            $response = Http::connectTimeout(5)->timeout(190)->withoutRedirecting()
                ->withOptions(['stream' => true, 'read_timeout' => 190])
                ->attach('file', $input, basename($pdf), ['Content-Type' => 'application/pdf'])
                ->post(rtrim($endpoint, '/').'/v1/file_parse', [
                    'output_formats' => 'default',
                    'wait_timeout' => '180',
                ])->throw();
            if ($response->status() !== 200) {
                throw new RuntimeException('MinerU n’a pas terminé le traitement du PDF dans le délai.');
            }

            $body = $response->toPsrResponse()->getBody()->detach();
            if (! is_resource($body)) {
                throw new RuntimeException('Le résultat de MinerU ne peut pas être lu.');
            }
            try {
                $bytes = stream_copy_to_stream($body, $archive, 100_000_001);
            } finally {
                fclose($body);
            }
            if ($bytes === false || $bytes > 100_000_000 || $zip->open($path, ZipArchive::RDONLY) !== true) {
                throw new RuntimeException('MinerU n’a pas renvoyé de résultat ZIP complet.');
            }

            try {
                $file = $zip->statName('middle_json.json');
                if ($file === false || $file['size'] > 20_000_000) {
                    throw new RuntimeException('Le résultat structuré MinerU est absent ou trop volumineux.');
                }
                $json = $zip->getFromName('middle_json.json');
                if ($json === false) {
                    throw new RuntimeException('Impossible de lire le JSON de MinerU.');
                }
                $result = json_decode($json, true, flags: JSON_THROW_ON_ERROR);
            } finally {
                $zip->close();
            }
        } finally {
            fclose($input);
            fclose($archive);
        }

        if (($result['schema'] ?? null) !== 'docvortex.middle' || ! is_array($result['pages'] ?? null)) {
            throw new RuntimeException('Format MinerU non reconnu.');
        }

        $pages = [];
        foreach ($result['pages'] as $page) {
            if (is_int($page['page_idx'] ?? null) && $page['page_idx'] >= 0) {
                $pages[$page['page_idx']] = $this->text($page['blocks'] ?? [], "\n");
            }
        }

        return $pages;
    }

    private function text(array $blocks, string $separator = ''): string
    {
        $text = [];
        foreach ($blocks as $block) {
            $value = $block['content'] ?? $block['html'] ?? '';
            if (is_array($value)) {
                $value = $this->text($value);
            } elseif (is_string($value) && in_array($block['type'] ?? '', ['equation', 'inline_equation', 'interline_equation', 'formula', 'inline_formula'], true)) {
                $value = '$'.trim(trim($value), '$').'$';
            }
            if (is_string($value) && str_contains($value, '<table')) {
                $value = html_entity_decode(strip_tags(preg_replace('/<\/(?:td|th|tr)>|<br\s*\/?>/i', "\n", $value) ?? $value), ENT_QUOTES | ENT_HTML5, 'UTF-8');
            }
            if (is_string($value) && $value !== '') {
                $text[] = $value;
            }
        }

        return implode($separator, $text);
    }
}
