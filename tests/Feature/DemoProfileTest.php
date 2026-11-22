<?php

namespace Tests\Feature;

use Tests\TestCase;

class DemoProfileTest extends TestCase
{
    public function test_overview_remains_available_on_direct_access(): void
    {
        $this->get('/')->assertRedirect(route('overview'));

        $this->get(route('overview'))
            ->assertOk()
            ->assertSee('Votre plan du jour')
            ->assertSee('Menu du profil de Yassine Benali');
    }

    public function test_signing_out_redirects_to_demo_login_until_reentry(): void
    {
        $this->withSession(['example' => 'value'])
            ->post(route('demo.logout'))
            ->assertRedirect(route('demo.login'))
            ->assertSessionMissing('example')
            ->assertSessionHas('demo_signed_out', true);

        $this->get(route('overview'))->assertRedirect(route('demo.login'));
        $this->get(route('demo.login'))->assertOk()->assertSee('Connexion de démonstration');
        $this->post(route('demo.signin'))
            ->assertRedirect(route('overview'))
            ->assertSessionMissing('demo_signed_out');
        $this->get(route('overview'))->assertOk();
    }
}
