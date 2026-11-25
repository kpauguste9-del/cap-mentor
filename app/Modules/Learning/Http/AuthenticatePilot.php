<?php

declare(strict_types=1);

namespace App\Modules\Learning\Http;

use Illuminate\Auth\Middleware\Authenticate;
use Illuminate\Http\Request;

final class AuthenticatePilot extends Authenticate
{
    protected function redirectTo(Request $request): ?string
    {
        return route('cap-mentor.pilot');
    }
}
