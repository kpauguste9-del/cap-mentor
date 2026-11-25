<?php

declare(strict_types=1);

namespace App\Modules\Learning\Http;

use App\Modules\ExamBank\Latex\LessonSheet;
use Illuminate\Http\Request;
use Illuminate\Http\Response;
use Illuminate\Support\Facades\DB;

final class LessonSheetController
{
    public function __invoke(Request $request, string $lesson, LessonSheet $sheet): Response
    {
        $selection = $request->validate([
            'profile' => ['required', 'in:college,lycee'],
            'exercises' => ['required', 'array', 'list', 'min:1', 'max:5'],
            'exercises.*' => ['required', 'integer', 'distinct'],
        ]);
        $entry = DB::table('cap_lesson_requests')->where('id', $lesson)
            ->where('user_id', $request->user()->getAuthIdentifier())->where('status', 'ready')->first();
        abort_if($entry === null, 404);
        $result = json_decode($entry->result, true, flags: JSON_THROW_ON_ERROR);
        $available = array_column($result['exercises'], null, 'id');
        $selected = [];
        foreach ($selection['exercises'] as $id) {
            abort_unless(isset($available[$id]), 422);
            $selected[] = $available[$id];
        }

        return response($sheet->render($result['lesson']['objective'], $selected, $selection['profile']), 200, [
            'Content-Type' => 'application/x-tex; charset=UTF-8',
            'Content-Disposition' => 'attachment; filename="fiche.tex"',
        ]);
    }
}
