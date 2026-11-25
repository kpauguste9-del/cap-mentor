<?php

declare(strict_types=1);

namespace App\Modules\Learning;

use App\Modules\ExamBank\ExamBankAgent;

final readonly class PrepareLesson
{
    public function __construct(private CoachAgent $coach, private ExamBankAgent $bank) {}

    /** @param array<string, mixed> $context
     * @return array<string, mixed>
     */
    public function __invoke(array $context): array
    {
        $lesson = $this->coach->prepare($context);
        $results = trim($lesson['search_query']) === '' ? [] : $this->bank->search(
            $lesson['search_query'], $context['level'], $context['mastery'],
        );

        return ['lesson' => $lesson, 'exercises' => $results];
    }
}
