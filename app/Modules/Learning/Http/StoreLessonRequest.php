<?php

declare(strict_types=1);

namespace App\Modules\Learning\Http;

use Illuminate\Foundation\Http\FormRequest;

final class StoreLessonRequest extends FormRequest
{
    /** @return array<string, list<string>> */
    public function rules(): array
    {
        return [
            'message' => ['required', 'string', 'max:800'],
            'level' => ['required', 'string', 'max:80'],
            'mastery' => ['required', 'string', 'max:100'],
            'duration_minutes' => ['required', 'integer', 'between:5,240'],
            'previous_id' => ['nullable', 'uuid'],
        ];
    }
}
