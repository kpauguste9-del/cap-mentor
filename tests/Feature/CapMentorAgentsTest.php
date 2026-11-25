<?php

declare(strict_types=1);

namespace Tests\Feature;

use App\Models\User;
use App\Modules\ExamBank\ImportCatalogue;
use App\Modules\Learning\PrepareLessonJob;
use App\Modules\Learning\VerifiedObservations;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Queue;
use Tests\TestCase;

final class CapMentorAgentsTest extends TestCase
{
    use RefreshDatabase;

    public function test_catalogue_import_is_repeatable_and_rejects_invented_recommendations(): void
    {
        $file = tempnam(sys_get_temp_dir(), 'exam');
        try {
            file_put_contents($file, "id,titre,niveau,themes,url,lien_sujet,lien_corrige\nMA-1,Épreuve fractions,1AC,fractions,https://example.org/catalogue,https://example.org/sujet.pdf,\n");
            $import = app(ImportCatalogue::class);
            $this->assertSame(1, $import->import($file));
            $this->assertSame(1, $import->import($file));
            $this->assertDatabaseCount('cap_exam_entries', 1);
        } finally {
            unlink($file);
        }

        $id = DB::table('cap_exam_entries')->value('id');
        config(['cap-mentor.api_key' => 'test-key']);
        Http::preventStrayRequests();
        Http::fakeSequence('https://api.openai.com/*')
            ->push($this->completion([
                'reply' => 'Séance sur les fractions.', 'objective' => 'Comparer',
                'search_query' => 'fractions', 'steps' => ['Diagnostic'],
            ]))
            ->push($this->completion([
                'recommendations' => [
                    ['id' => $id + 100, 'reason' => 'Source inventée'],
                    ['id' => $id, 'reason' => 'Correspond au thème'],
                ],
                'retry_query' => '',
            ]));

        $this->artisan('cap-mentor:seance', [
            'message' => 'Comparer des fractions', 'niveau' => '1AC', 'maitrise' => 'consolidation',
        ])->expectsOutputToContain('https://example.org/sujet.pdf')
            ->doesntExpectOutputToContain('Source inventée')->assertSuccessful();
        Http::assertSentCount(2);
    }

    public function test_only_observations_with_a_valid_verified_certificate_are_used(): void
    {
        $observation = [
            'id' => 'accepted', 'teacher' => 'T-1', 'status' => 'approved',
            'observed_at' => '2025-01-15', 'rubric_version' => 'example-v1',
            'certificate' => [
                'credential' => 'verified-example', 'status' => 'verified',
                'valid_from' => '2025-01-01', 'valid_through' => '2025-12-31',
            ],
            'criteria' => [['label' => 'Vérifier les acquis', 'score' => 2, 'max_score' => 5]],
        ];
        $wrongTeacher = array_replace($observation, ['id' => 'other', 'teacher' => 'T-2']);
        $expired = array_replace_recursive($observation, ['id' => 'expired', 'certificate' => ['valid_through' => '2025-01-14']]);
        $pending = array_replace_recursive($observation, ['id' => 'pending', 'certificate' => ['status' => 'pending']]);
        $file = tempnam(sys_get_temp_dir(), 'obs');

        try {
            file_put_contents($file, json_encode([$observation, $wrongTeacher, $expired, $pending], JSON_THROW_ON_ERROR));
            $eligible = app(VerifiedObservations::class)->load($file, 'T-1', 'verified-example');
            $this->assertSame(['accepted'], array_column($eligible, 'id'));
            $this->assertArrayNotHasKey('certificate', $eligible[0]);
        } finally {
            unlink($file);
        }
    }

    public function test_lesson_requests_are_queued_and_private(): void
    {
        Queue::fake();
        $context = [
            'message' => 'Comparer les fractions', 'level' => '1AC',
            'mastery' => 'consolidation', 'duration_minutes' => 45,
        ];
        $this->postJson('/cap-mentor/seances', $context)->assertUnauthorized();

        $teacher = User::factory()->create();
        $id = $this->actingAs($teacher)->postJson('/cap-mentor/seances', $context)
            ->assertAccepted()->json('id');
        Queue::assertPushed(PrepareLessonJob::class, static fn (PrepareLessonJob $job): bool => $job->lessonId === $id);
        $this->getJson('/cap-mentor/seances/'.$id)->assertOk()->assertJsonPath('status', 'queued');
        $this->actingAs(User::factory()->create())
            ->getJson('/cap-mentor/seances/'.$id)->assertNotFound();
    }

    public function test_authenticated_teacher_can_download_only_recommended_exercises(): void
    {
        $teacher = User::factory()->create();
        $id = 'a04a397b-abb2-45f3-a6e8-f699e9aef08d';
        DB::table('cap_lesson_requests')->insert([
            'id' => $id,
            'user_id' => $teacher->id,
            'context' => '{}',
            'status' => 'ready',
            'result' => json_encode([
                'lesson' => ['objective' => 'Équations & preuves'],
                'exercises' => [[
                    'id' => 12, 'title' => 'Exercice #1', 'excerpt' => '\\input{test}',
                    'source_url' => 'https://example.org/epreuve', 'subject_url' => null, 'page' => 2,
                ]],
            ], JSON_THROW_ON_ERROR),
        ]);
        $url = '/cap-mentor/seances/'.$id.'/fiche';
        $payload = ['profile' => 'college', 'exercises' => [12]];
        $this->postJson($url, $payload)->assertUnauthorized();
        $this->actingAs(User::factory()->create())->postJson($url, $payload)->assertNotFound();
        $this->actingAs($teacher)->get('/cap-mentor')->assertOk()->assertSee('Préparer une séance');
        $this->postJson($url, ['profile' => 'college', 'exercises' => [99]])->assertUnprocessable();
        $this->postJson($url, $payload)->assertOk()
            ->assertSee('\\usepackage{ProfCollege}', false)
            ->assertSee('\\textbackslash{}input', false);
    }

    /** @param array<string, mixed> $content
     * @return array<string, mixed>
     */
    private function completion(array $content): array
    {
        return ['choices' => [['message' => ['content' => json_encode($content, JSON_THROW_ON_ERROR)]]]];
    }
}
