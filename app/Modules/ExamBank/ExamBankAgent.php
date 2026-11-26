<?php

declare(strict_types=1);

namespace App\Modules\ExamBank;

use App\Modules\AiCore\LlmClient;
use Illuminate\Support\Collection;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Validator;

final readonly class ExamBankAgent
{
    public function __construct(private LlmClient $client) {}

    /** @return list<array<string, mixed>> */
    public function search(string $query, string $level, string $mastery): array
    {
        $level = ExamLevel::normalize($level);

        for ($attempt = 0; $attempt < 2; $attempt++) {
            $candidates = $this->candidates($query, $level);
            if ($candidates->isEmpty()) {
                return [];
            }

            $result = Validator::make($this->client->complete('exambank', [
                'query' => $query, 'level' => $level, 'mastery' => $mastery,
                'candidates' => $candidates->values()->all(),
            ]), [
                'recommendations' => ['present', 'array', 'max:5'],
                'recommendations.*' => ['array:id,reason'],
                'recommendations.*.id' => ['required', 'integer', 'distinct'],
                'recommendations.*.reason' => ['required', 'string', 'max:500'],
                'retry_query' => ['present', 'string', 'max:300'],
            ])->validate();

            $ranked = [];
            foreach ($result['recommendations'] as $item) {
                if ($candidates->has($item['id'])) {
                    $candidate = $candidates->get($item['id']);
                    $ranked[] = (array) $candidate + [
                        'kind' => $candidate->page === null ? 'catalogue' : 'extract',
                        'reason' => $item['reason'],
                    ];
                }
            }
            if ($ranked !== [] || trim($result['retry_query']) === '') {
                return $ranked;
            }
            $query = $result['retry_query'];
        }

        return [];
    }

    public function coversLevel(string $level): bool
    {
        return DB::table('cap_exam_entries')->where('level', ExamLevel::normalize($level))->exists();
    }

    /** @return Collection<int, object> */
    private function candidates(string $query, string $level): Collection
    {
        $words = preg_split('/[^\p{L}\p{N}]+/u', mb_strtolower($query), -1, PREG_SPLIT_NO_EMPTY);
        $words = array_slice(array_unique(array_filter($words ?: [], fn (string $word): bool => mb_strlen($word) >= 4)), 0, 8);
        $rows = DB::table('cap_exam_entries')->where('level', $level);
        if ($words !== []) {
            $score = implode(' + ', array_fill(0, count($words), 'CASE WHEN LOWER(search_text) LIKE ? THEN 1 ELSE 0 END'));
            $rows->orderByRaw('('.$score.') DESC', array_map(fn (string $word): string => '%'.$word.'%', $words));
        }

        return $rows->orderByRaw('CASE WHEN page IS NULL THEN 1 ELSE 0 END')->orderBy('id')->limit(18)->get([
            'id', 'title', 'level', 'source_url', 'subject_url', 'answer_url', 'topics', 'stream', 'language', 'exam_kind', 'page', 'excerpt', 'excerpt_format',
        ])->keyBy('id');
    }
}
