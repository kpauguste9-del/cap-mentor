<?php

declare(strict_types=1);

namespace Tests\Feature;

use App\Modules\ExamBank\IndexExamPdf;
use App\Modules\ExamBank\Latex\LessonSheet;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Storage;
use Tests\TestCase;
use ZipArchive;

final class MineruExamTest extends TestCase
{
    use RefreshDatabase;

    public function test_mineru_formulas_are_preserved_in_the_worksheet(): void
    {
        Storage::fake('local');
        DB::table('cap_exam_entries')->insert([
            'external_id' => 'test-arithmetique', 'title' => 'Arithmétique', 'level' => 'TC',
            'topics' => 'divisibilité', 'source_url' => 'https://example.org/source',
            'search_text' => 'divisibilité',
        ]);
        $file = tempnam(sys_get_temp_dir(), 'mineru');
        try {
            $zip = new ZipArchive;
            $this->assertTrue($zip->open($file, ZipArchive::OVERWRITE));
            $zip->addFromString('middle_json.json', json_encode([
                'schema' => 'docvortex.middle',
                'pages' => [[
                    'page_idx' => 1,
                    'blocks' => [
                        ['type' => 'text', 'content' => 'Exercice 01 :'],
                        ['type' => 'text', 'content' => [
                            ['type' => 'text', 'content' => 'Simplifier '],
                            ['type' => 'inline_equation', 'content' => '\\sqrt{240 \\times 2022}'],
                        ]],
                        ['type' => 'text', 'content' => 'Exercice 02 :'],
                        ['type' => 'text', 'content' => 'Résoudre $x^{2} - y^{2} = 51$.'],
                    ],
                ]],
            ], JSON_THROW_ON_ERROR));
            $zip->addFromString('document.tex', 'Source MinerU');
            $zip->addFromString('images/figure.png', 'fixture');
            $zip->close();

            config(['cap-mentor.mineru_url' => 'http://mineru.test']);
            Http::preventStrayRequests();
            Http::fake(['http://mineru.test/v1/file_parse' => Http::response(file_get_contents($file))]);
            $this->assertSame(2, app(IndexExamPdf::class)->index('test-arithmetique', $file));
            $this->assertSame(2, app(IndexExamPdf::class)->index('test-arithmetique', $file));
            Http::assertSentCount(1);
            $archives = array_values(array_filter(Storage::disk('local')->files('mineru'), fn (string $name): bool => str_ends_with($name, '.zip')));
            $this->assertCount(1, $archives);
            $this->assertSame(file_get_contents($file), Storage::disk('local')->get($archives[0]));

            $entries = DB::table('cap_exam_entries')->where('page', 2)->orderBy('id')->get()->map(fn ($entry) => (array) $entry)->all();
            $this->assertCount(2, $entries);
            $tex = app(LessonSheet::class)->render('Nombres premiers', $entries, 'lycee');
            $this->assertStringContainsString('\\(\\sqrt{240 \\times 2022}\\)', $tex);
            $this->assertStringContainsString('\\(x^{2} - y^{2} = 51\\)', $tex);
        } finally {
            unlink($file);
        }
    }

    public function test_unsafe_formula_is_replaced_with_a_review_message(): void
    {
        $tex = app(LessonSheet::class)->render('Titre', [[
            'title' => 'Exercice', 'excerpt_format' => 'mineru',
            'excerpt' => 'Calculer $\\input{test}$.', 'page' => 2,
            'source_url' => 'https://example.org/source',
        ]], 'lycee');
        $this->assertStringContainsString('Formule à vérifier dans la source', $tex);
        $this->assertStringNotContainsString('\\input{test}', $tex);
    }
}
