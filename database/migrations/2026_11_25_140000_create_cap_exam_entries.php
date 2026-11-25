<?php

declare(strict_types=1);

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('cap_exam_entries', function (Blueprint $table): void {
            $table->id();
            $table->string('external_id')->unique();
            $table->text('title');
            $table->string('level')->index();
            $table->text('topics');
            $table->text('stream')->nullable();
            $table->string('language')->nullable();
            $table->string('exam_kind')->nullable();
            $table->text('source_url');
            $table->text('subject_url')->nullable();
            $table->text('answer_url')->nullable();
            $table->foreignId('parent_id')->nullable()->constrained('cap_exam_entries')->cascadeOnDelete();
            $table->index('parent_id');
            $table->unsignedInteger('page')->nullable();
            $table->text('excerpt')->nullable();
            $table->text('search_text');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('cap_exam_entries');
    }
};
