<?php

declare(strict_types=1);

namespace App\Modules\ExamBank;

use Illuminate\Support\Facades\DB;
use RuntimeException;
use Symfony\Component\Process\Process;

final class IndexExamPdf
{
    public function __construct(private readonly MineruPdf $mineru) {}

    public function index(string $reference, string $path): int
    {
        $source = DB::table('cap_exam_entries')->where('external_id', $reference)->whereNull('page')->first();
        if ($source === null || ! is_file($path) || filesize($path) > 50_000_000) {
            throw new RuntimeException('Référence inconnue, PDF inaccessible ou taille supérieure à 50 Mo.');
        }
        $pdf = realpath($path);
        $endpoint = config('cap-mentor.mineru_url');
        $useMineru = is_string($endpoint) && $endpoint !== '';
        $pages = $useMineru ? $this->mineru->pages($pdf, $endpoint) : $this->extractText($pdf);

        $entries = [];
        foreach ($pages as $offset => $text) {
            $page = $offset + 1;
            if (! $useMineru && mb_strlen(trim($text)) < 20) {
                $text = $this->recognizeScan($pdf, $page);
            }
            if (trim($text) === '') {
                continue;
            }

            $marker = '/^\h*(?:\(\h*\p{Nd}+(?:[.,]\p{Nd}+)?\h*(?:pts?|points?)\h*\)\h*)?(?:exercice|problème|تمرين|مسألة)\h*(?:n[°ºo]\h*)?(\p{Nd}+)/imu';
            preg_match_all($marker, $text, $matches, PREG_OFFSET_CAPTURE);
            $starts = array_column($matches[0], 1) ?: [0];
            $parts = [];
            foreach ($starts as $index => $start) {
                $parts[] = substr($text, $start, ($starts[$index + 1] ?? strlen($text)) - $start);
            }
            foreach ($parts as $index => $part) {
                $excerpt = trim($part);
                if (mb_strlen($excerpt) < 20) {
                    continue;
                }
                $entries[] = [
                    'external_id' => 'pdf:'.hash('sha256', $reference.':'.$page.':'.$index),
                    'parent_id' => $source->id,
                    'title' => isset($matches[1][$index]) ? $source->title.' — Exercice '.$matches[1][$index][0] : $source->title,
                    'level' => $source->level,
                    'topics' => $source->topics, 'stream' => $source->stream,
                    'language' => $source->language, 'exam_kind' => $source->exam_kind, 'source_url' => $source->source_url,
                    'subject_url' => $source->subject_url, 'answer_url' => $source->answer_url,
                    'page' => $page, 'excerpt' => $useMineru ? $excerpt : mb_substr($excerpt, 0, 2000),
                    'excerpt_format' => $useMineru ? 'mineru' : 'text',
                    'search_text' => $source->title.' '.$source->topics.' '.mb_substr($excerpt, 0, 12000),
                ];
            }
        }

        if ($entries === []) {
            throw new RuntimeException('Aucun contenu exploitable extrait du PDF.');
        }

        DB::transaction(function () use ($source, $entries): void {
            DB::table('cap_exam_entries')->where('id', $source->id)->lockForUpdate()->first();
            DB::table('cap_exam_entries')->where('parent_id', $source->id)->delete();
            foreach (array_chunk($entries, 50) as $chunk) {
                DB::table('cap_exam_entries')->insert($chunk);
            }
        });

        return count($entries);
    }

    /** @return list<string> */
    private function extractText(string $pdf): array
    {
        $process = new Process(['pdftotext', '-f', '1', '-l', '100', '-layout', $pdf, '-'], timeout: 30);
        $process->mustRun();
        $pages = explode("\f", $process->getOutput());
        if (end($pages) === '') {
            array_pop($pages);
        }

        return $pages;
    }

    private function recognizeScan(string $pdf, int $page): string
    {
        $render = new Process(['pdftoppm', '-f', (string) $page, '-l', (string) $page, '-r', '150', '-singlefile', '-png', $pdf], timeout: 25);
        $render->mustRun();
        $ocr = new Process(['tesseract', 'stdin', 'stdout', '-l', 'fra+ara'], input: $render->getOutput(), timeout: 30);
        $ocr->mustRun();

        return $ocr->getOutput();
    }
}
