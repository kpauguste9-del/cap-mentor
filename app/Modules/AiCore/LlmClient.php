<?php

declare(strict_types=1);

namespace App\Modules\AiCore;

use Illuminate\Support\Facades\Http;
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
            'coach' => 'coach/v1.md',
            'exambank' => 'exambank/v1.md',
        };

        $response = Http::acceptJson()->withToken($key)->timeout(25)->post(
            'https://api.openai.com/v1/chat/completions',
            [
                'model' => config('cap-mentor.model'),
                'response_format' => ['type' => 'json_object'],
                'max_completion_tokens' => 1600,
                'messages' => [
                    ['role' => 'system', 'content' => file_get_contents(resource_path('prompts/'.$prompt))],
                    ['role' => 'user', 'content' => json_encode($input, JSON_THROW_ON_ERROR | JSON_UNESCAPED_UNICODE)],
                ],
            ],
        )->throw();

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
