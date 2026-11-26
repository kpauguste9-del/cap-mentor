<?php

declare(strict_types=1);

namespace App\Modules\Learning\Http;

use App\Modules\Learning\PrepareLessonJob;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Str;
use Throwable;

final class LessonController
{
    public function store(StoreLessonRequest $request): JsonResponse
    {
        $userId = $request->user()->getAuthIdentifier();
        $context = $request->safe()->except(['previous_id']);
        $previousId = $request->validated('previous_id');
        if ($previousId !== null) {
            $previous = DB::table('cap_lesson_requests')->where('id', $previousId)
                ->where('user_id', $userId)->where('status', 'ready')->first();
            abort_if($previous === null, 404);
            $context['previous_lesson'] = json_decode($previous->result, true, flags: JSON_THROW_ON_ERROR)['lesson'];
        }
        $id = (string) Str::uuid();
        DB::table('cap_lesson_requests')->insert([
            'id' => $id, 'user_id' => $userId, 'context' => json_encode($context, JSON_THROW_ON_ERROR),
            'status' => 'queued', 'created_at' => now(), 'updated_at' => now(),
        ]);
        try {
            PrepareLessonJob::dispatch($id);
        } catch (Throwable $error) {
            (new PrepareLessonJob($id))->failed($error);
            report($error);
        }

        return response()->json(['id' => $id], 202);
    }

    public function show(Request $request, string $lesson): JsonResponse
    {
        $entry = DB::table('cap_lesson_requests')->where('id', $lesson)
            ->where('user_id', $request->user()->getAuthIdentifier())->first();
        abort_if($entry === null, 404);

        return response()->json([
            'status' => $entry->status,
            'result' => $entry->result === null ? null : json_decode($entry->result, true, flags: JSON_THROW_ON_ERROR),
        ]);
    }
}
