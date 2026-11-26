<?php

declare(strict_types=1);

namespace App\Modules\AiCore;

use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use RuntimeException;

final class LlmClient
{
    /** @param array<string, mixed> $input
     * @return array<string, mixed>
     */
    public function complete(string $agent, array $input): array
    {
        $key = config('cap-mentor.api_key');
        if (! is_string($key) || $key === '') {
            throw new RuntimeException('Configurer CAP_MENTOR_AI_KEY pour activer les agents.');
        }

        $prompt = match ($agent) {
            'coach' => 'coach',
            'exambank' => 'exambank',
        };

        $directory = resource_path('prompts/'.$prompt);
        $model = config('cap-mentor.model');
        $startedAt = microtime(true);

        $response = Http::acceptJson()->withToken($key)->withoutRedirecting()->timeout(25)->post(
            rtrim(config('cap-mentor.api_base'), '/').'/chat/completions',
            [
                'model' => $model,
                'response_format' => [
                    'type' => 'json_schema',
                    'json_schema' => [
                        'name' => $agent.'_v1',
                        'strict' => true,
                        'schema' => json_decode(file_get_contents($directory.'/schema.v1.json'), true, flags: JSON_THROW_ON_ERROR),
                    ],
                ],
                'max_completion_tokens' => 1600,
                'messages' => [
                    ['role' => 'system', 'content' => file_get_contents($directory.'/v1.md')],
                    ['role' => 'user', 'content' => json_encode($input, JSON_THROW_ON_ERROR | JSON_UNESCAPED_UNICODE)],
                ],
            ],
        )->throw();

        Log::info('cap_mentor.ai_completion', [
            'agent' => $agent, 'prompt_version' => 'v1', 'model' => $model,
            'tokens' => $response->json('usage.total_tokens'),
            'latency_ms' => (int) ((microtime(true) - $startedAt) * 1000),
            'provider_request_id' => $response->header('x-request-id'),
        ]);

        $raw = $response->json('choices.0.message.content');
        if (! is_string($raw)) {
            throw new RuntimeException('Réponse IA indisponible.');
        }

        $result = json_decode($raw, true, flags: JSON_THROW_ON_ERROR);
        if (! is_array($result) || array_is_list($result)) {
            throw new RuntimeException('Réponse IA invalide.');
        }

        return $result;
    }
}
