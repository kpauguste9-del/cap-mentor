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
                $body[] = $this->escape($exercise['excerpt']);
            }
            $source = $exercise['subject_url'] ?? $exercise['source_url'];
            $page = $exercise['page'] === null ? '' : ', page '.(int) $exercise['page'];
            $body[] = '\\par \\footnotesize Source'.$page.' : '.$this->escape($source).'\\normalsize';
        }

        return implode("\n\n", [
            '\\documentclass[a4paper,11pt]{article}',
            '\\usepackage[french]{babel}',
            '\\usepackage{amsmath}',
            '\\usepackage{'.$package.'}',
            '\\begin{document}',
            '\\section*{'.$this->escape($objective === '' ? 'Fiche de séance' : $objective).'}',
            ...$body,
            '\\end{document}',
            '',
        ]);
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
