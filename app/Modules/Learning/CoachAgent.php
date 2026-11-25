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
        return Validator::make($this->client->complete('coach', $context), [
            'reply' => ['required', 'string', 'max:3000'],
            'objective' => ['present', 'string', 'max:300'],
            'search_query' => ['present', 'string', 'max:300'],
            'steps' => ['present', 'array', 'max:10'],
            'steps.*' => ['required', 'string', 'max:800'],
        ])->validate();
    }
}
