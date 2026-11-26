<?php

declare(strict_types=1);

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::table('cap_exam_entries', function (Blueprint $table): void {
            $table->string('excerpt_format')->default('text');
        });
    }

    public function down(): void
    {
        Schema::table('cap_exam_entries', function (Blueprint $table): void {
            $table->dropColumn('excerpt_format');
        });
    }
};
