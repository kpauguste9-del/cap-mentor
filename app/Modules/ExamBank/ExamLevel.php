<?php

declare(strict_types=1);

namespace App\Modules\ExamBank;

final class ExamLevel
{
    public static function normalize(string $value): string
    {
        $value = trim($value);

        return match (mb_strtolower($value)) {
            '1ac' => '1AC',
            '2ac' => '2AC',
            '3ac' => '3AC',
            'tc', 'tronc commun' => 'TC',
            '1bac', '1ère bac', '1re bac' => '1BAC',
            '2bac', '2ème bac', '2e bac' => '2BAC',
            default => $value,
        };
    }
}
