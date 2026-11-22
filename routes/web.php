<?php

use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;

Route::redirect('/', '/vue-ensemble');

Route::get('/vue-ensemble', function (Request $request) {
    if ($request->session()->get('demo_signed_out', false)) {
        return redirect()->route('demo.login');
    }

    return response()->view('overview')->header('Cache-Control', 'no-store, private');
})->name('overview');

Route::view('/connexion', 'login')->name('demo.login');

Route::post('/connexion', function (Request $request) {
    $request->session()->forget('demo_signed_out');
    $request->session()->regenerate(true);

    return redirect()->route('overview');
})->name('demo.signin');

Route::post('/deconnexion', function (Request $request) {
    $request->session()->invalidate();
    $request->session()->regenerateToken();
    $request->session()->put('demo_signed_out', true);

    return redirect()->route('demo.login');
})->name('demo.logout');
