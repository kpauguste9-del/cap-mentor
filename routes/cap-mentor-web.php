<?php

declare(strict_types=1);

use App\Modules\Learning\Http\AuthenticatePilot;
use App\Modules\Learning\Http\LessonController;
use App\Modules\Learning\Http\LessonSheetController;
use App\Modules\Learning\Http\PilotSessionController;
use Illuminate\Support\Facades\Route;

Route::get('/cap-mentor', [PilotSessionController::class, 'show'])->name('cap-mentor.pilot');
Route::post('/cap-mentor/connexion', [PilotSessionController::class, 'store'])->middleware('throttle:5,1');

Route::prefix('cap-mentor')->middleware(AuthenticatePilot::class)->group(function (): void {
    Route::post('/seances', [LessonController::class, 'store'])->middleware('throttle:4,1');
    Route::get('/seances/{lesson}', [LessonController::class, 'show'])->whereUuid('lesson')->middleware('throttle:60,1');
    Route::post('/seances/{lesson}/fiche', LessonSheetController::class)->whereUuid('lesson')->middleware('throttle:10,1');
});
