<?php

declare(strict_types=1);

namespace App\Modules\ExamBank\Latex;

use InvalidArgumentException;

final class LessonSheet
{
    /** @param list<array<string, mixed>> $exercises */
    public function render(string $objective, array $exercises, string $profile): string
    {
        $package = match ($profile) {
            'college' => 'ProfCollege',
            'lycee' => 'ProfLycee',
            default => throw new InvalidArgumentException('Modèle TeX inconnu.'),
        };

        $body = [];
        foreach ($exercises as $exercise) {
            $body[] = '\\section*{'.$this->escape($exercise['title']).'}';
            if (is_string($exercise['excerpt'])) {
                $body[] = ($exercise['excerpt_format'] ?? '') === 'mineru'
                    ? $this->renderMineru($exercise['excerpt'])
                    : $this->escape($exercise['excerpt']);
            } else {
                $body[] = '\\emph{Référence seule. Consultez la source pour accéder à l’énoncé.}';
            }
            $source = $exercise['subject_url'] ?? $exercise['source_url'];
            $page = $exercise['page'] === null ? '' : ', page '.(int) $exercise['page'];
            $body[] = '\\par \\footnotesize Source'.$page.' : '.$this->escape($source).'\\normalsize';
        }

        return implode("\n\n", [
            '\\documentclass[a4paper,11pt]{article}',
            '\\usepackage[french]{babel}',
            '\\usepackage{amsmath,amssymb}',
            '\\usepackage{'.$package.'}',
            '\\begin{document}',
            '\\section*{'.$this->escape($objective === '' ? 'Fiche de séance' : $objective).'}',
            ...$body,
            '\\end{document}',
            '',
        ]);
    }

    private function renderMineru(string $excerpt): string
    {
        $parts = preg_split('/(\$[^$\r\n]+\$)/u', $excerpt, flags: PREG_SPLIT_DELIM_CAPTURE) ?: [$excerpt];
        foreach ($parts as $index => $part) {
            if ($index % 2 === 0) {
                $lines = preg_split('/\R/u', $part) ?: [$part];
                $parts[$index] = implode("\n\\par ", array_map($this->escape(...), $lines));

                continue;
            }

            $formula = trim(substr($part, 1, -1));
            $plain = preg_replace('/\\\\(?:sqrt|times|cdot|div|frac|in|mathbb|mathrm|left|right|leq|geq|neq|pm|wedge|overrightarrow|vec|operatorname|quad|qquad|ldots|pi|alpha|beta|theta|infty)(?![A-Za-z])|\\\\[,;! ]/u', '', $formula);
            // Only allow math tokens that cannot load commands, files, or environments.
            if ($plain === null || preg_match('/\A[\p{L}\p{N}\s {}^_+\-=.,;:()\[\]\/|<>!*]+\z/u', $plain) !== 1
                || substr_count($plain, '{') !== substr_count($plain, '}')) {
                $parts[$index] = '\\textbf{Formule à vérifier dans la source}';

                continue;
            }

            $parts[$index] = '\\('.$formula.'\\)';
        }

        return implode('', $parts);
    }

    private function escape(string $text): string
    {
        return strtr($text, [
            '\\' => '\\textbackslash{}', '{' => '\\{', '}' => '\\}',
            '$' => '\\$', '&' => '\\&', '#' => '\\#', '%' => '\\%',
            '_' => '\\_', '~' => '\\textasciitilde{}', '^' => '\\textasciicircum{}',
            "\r" => ' ', "\n" => ' ',
        ]);
    }
}
