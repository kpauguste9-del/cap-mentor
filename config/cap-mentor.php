<?php

declare(strict_types=1);

return [
    'api_base' => env('CAP_MENTOR_AI_BASE_URL', 'https://api.openai.com/v1'),
    'api_key' => env('CAP_MENTOR_AI_KEY'),
    'observer_credential' => env('CAP_MENTOR_OBSERVER_CREDENTIAL'),
    'observation_export' => env('CAP_MENTOR_OBSERVATION_EXPORT'),
    'mineru_revision' => env('CAP_MENTOR_MINERU_REVISION', '1'),
    'mineru_url' => env('CAP_MENTOR_MINERU_URL'),
    'model' => env('CAP_MENTOR_AI_MODEL', 'gpt-4.1-mini'),
];
