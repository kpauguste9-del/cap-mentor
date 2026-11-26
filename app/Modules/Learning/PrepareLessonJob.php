<?php

declare(strict_types=1);

namespace App\Modules\Learning;

use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;
use Illuminate\Http\Client\ConnectionException;
use Illuminate\Http\Client\RequestException;
use Illuminate\Support\Facades\DB;
use Throwable;

final class PrepareLessonJob implements ShouldQueue
{
    use Queueable;

    public int $tries = 1;

    public int $timeout = 85;

    public function __construct(public readonly string $lessonId) {}

    public function handle(PrepareLesson $prepare, VerifiedObservations $observations): void
    {
        $requests = DB::table('cap_lesson_requests');
        if ($requests->where('id', $this->lessonId)->where('status', 'queued')->update([
            'status' => 'running', 'updated_at' => now(),
        ]) !== 1) {
            return;
        }

        $request = DB::table('cap_lesson_requests')->where('id', $this->lessonId)->firstOrFail();
        $context = json_decode($request->context, true, flags: JSON_THROW_ON_ERROR);
        $credential = config('cap-mentor.observer_credential');
        $path = config('cap-mentor.observation_export');
        if (is_string($credential) && $credential !== '' && is_string($path) && $path !== '') {
            $context['observations'] = $observations->load($path, (string) $request->user_id, $credential);
        }

        DB::table('cap_lesson_requests')->where('id', $this->lessonId)->update([
            'result' => json_encode($prepare($context), JSON_THROW_ON_ERROR),
            'status' => 'ready', 'updated_at' => now(),
        ]);
    }

    public function failed(?Throwable $error): void
    {
        $unavailable = $error instanceof ConnectionException
            || ($error instanceof RequestException && in_array($error->response->status(), [429, 502, 503, 504], true));

        DB::table('cap_lesson_requests')->where('id', $this->lessonId)
            ->whereIn('status', ['queued', 'running'])->update([
                'status' => 'failed', 'updated_at' => now(),
                'result' => json_encode(['error_code' => $unavailable ? 'provider_unavailable' : 'generation_failed'], JSON_THROW_ON_ERROR),
            ]);
    }
}
