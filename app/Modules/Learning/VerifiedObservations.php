<?php

declare(strict_types=1);

namespace App\Modules\Learning;

use Carbon\CarbonImmutable;
use Illuminate\Support\Facades\Validator;
use RuntimeException;

final class VerifiedObservations
{
    /** @return list<array<string, mixed>> */
    public function load(string $path, string $teacher, string $credential): array
    {
        if (! is_file($path) || filesize($path) > 200_000) {
            throw new RuntimeException('Export des observations inaccessible ou trop volumineux.');
        }

        $decoded = json_decode(file_get_contents($path), true, flags: JSON_THROW_ON_ERROR);
        $observations = Validator::make(['observations' => $decoded], [
            'observations' => ['present', 'array', 'list', 'max:100'],
            'observations.*.id' => ['required', 'string', 'max:100'],
            'observations.*.teacher' => ['required', 'string', 'max:100'],
            'observations.*.status' => ['required', 'string'],
            'observations.*.observed_at' => ['required', 'date_format:Y-m-d'],
            'observations.*.rubric_version' => ['required', 'string', 'max:100'],
            'observations.*.certificate' => ['required', 'array'],
            'observations.*.certificate.credential' => ['required', 'string'],
            'observations.*.certificate.status' => ['required', 'string'],
            'observations.*.certificate.valid_from' => ['required', 'date_format:Y-m-d'],
            'observations.*.certificate.valid_through' => ['required', 'date_format:Y-m-d'],
            'observations.*.criteria' => ['required', 'array', 'list', 'max:20'],
            'observations.*.criteria.*.label' => ['required', 'string', 'max:200'],
            'observations.*.criteria.*.score' => ['required', 'numeric'],
            'observations.*.criteria.*.max_score' => ['required', 'numeric', 'gt:0'],
        ])->validate()['observations'];

        $today = CarbonImmutable::today('Africa/Casablanca')->toDateString();
        $eligible = [];
        foreach ($observations as $observation) {
            $certificate = $observation['certificate'];
            $date = $observation['observed_at'];
            if ($observation['teacher'] !== $teacher || $observation['status'] !== 'approved'
                || $certificate['status'] !== 'verified' || $certificate['credential'] !== $credential
                || $date < $certificate['valid_from'] || $date > $certificate['valid_through'] || $date > $today) {
                continue;
            }

            $criteria = array_values(array_filter($observation['criteria'], static fn (array $criterion): bool => $criterion['score'] >= 0 && $criterion['score'] <= $criterion['max_score']
            ));
            if ($criteria === []) {
                continue;
            }
            $eligible[] = [
                'id' => $observation['id'], 'observed_at' => $date,
                'rubric_version' => $observation['rubric_version'],
                'criteria' => array_map(static fn (array $criterion): array => [
                    'label' => $criterion['label'],
                    'score' => $criterion['score'],
                    'max_score' => $criterion['max_score'],
                ], $criteria),
            ];
        }

        usort($eligible, static fn (array $a, array $b): int => $b['observed_at'] <=> $a['observed_at']);

        return array_slice($eligible, 0, 5);
    }
}
