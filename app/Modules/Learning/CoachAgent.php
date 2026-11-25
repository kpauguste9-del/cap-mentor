<?php

declare(strict_types=1);

namespace App\Modules\Learning;

use App\Modules\AiCore\LlmClient;
use Illuminate\Support\Facades\Validator;

final readonly class CoachAgent
{
    public function __construct(private LlmClient $client) {}

    /** @param array<string, mixed> $context
     * @return array<string, mixed>
     */
    public function prepare(array $context): array
    {
        $result = Validator::make($this->client->complete('coach', $context), [
            'reply' => ['required', 'string', 'max:3000'],
            'objective' => ['present', 'string', 'max:300'],
            'search_query' => ['present', 'string', 'max:300'],
            'steps' => ['present', 'array', 'max:10'],
            'steps.*' => ['required', 'string', 'max:800'],
            'observation_ids' => ['present', 'array', 'list', 'max:5'],
            'observation_ids.*' => ['required', 'string', 'distinct', 'max:100'],
        ])->validate();
        $eligible = array_column($context['observations'] ?? [], 'id');
        $result['observation_ids'] = array_values(array_intersect($result['observation_ids'], $eligible));

        return $result;
    }
}
