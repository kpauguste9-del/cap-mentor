---
name: realtime-livekit
description: Utiliser quand la tâche touche un appel audio/vidéo, une room de meet, la présence en ligne, un token LiveKit, un webhook de room, un enregistrement (egress), le partage d'écran, la reconnexion ou la qualité sur réseau dégradé.
---

# Rooms temps réel avec LiveKit (meet entre profs)

## Quand m'utiliser

Meet, appel vidéo, office hours, study group, enregistrement, présence LiveKit,
egress, token de room. Pour la diffusion forum/notifications → Reverb
(→ `forum-moderation`). Pour un entretien vocal avec un agent → `voice-agent`.

## Le modèle mental

```
Laravel = autorité.            LiveKit = transport média.
  - crée la room logique         - route l'audio/vidéo
  - délivre le JWT               - gère simulcast, dynacast, codecs
  - reçoit les webhooks          - produit les egress (enregistrements)
  - décide qui peut publier      - ne sait rien du produit
```

Le front ne parle jamais à LiveKit avec un secret. Un seul token, court, délivré
par une route authentifiée.

## Procédure

### 1. Modèle `rooms`

Voir `docs/DATA-MODEL.md §7`. `livekit_room_name` est **la seule** valeur qui
circule dans le monde LiveKit (`cap-room-{public_id}`), jamais l'ID interne.

### 2. Création idempotente

```php
final class EnsureLiveKitRoomJob implements ShouldQueue
{
    public function handle(LiveKitRooms $rooms): void
    {
        $rooms->createIfMissing($this->roomName, [
            'emptyTimeout'    => 300,           // 5 min sans personne → fermeture
            'maxParticipants' => $this->maxParticipants,
        ]);
    }
}
```

`createIfMissing` doit être sûr à rejouer : la création LiveKit échoue si la room
existe déjà, c'est un cas nominal, pas une erreur.

### 3. Token — 60 secondes, jamais plus

```php
$token = $accessToken
    ->setIdentity("u{$user->id}-{$user->public_pseudo}")
    ->setName($user->display_name)
    ->setTtl(60)
    ->setGrants(new RoomJoin(true, $roomName, [
        'roomJoin'       => true,
        'canPublish'     => $canPublish,
        'canSubscribe'   => true,
        'canPublishData' => true,
        'roomAdmin'      => $isHost,
        'roomRecord'     => false,   // l'egress est décidé serveur
    ]));
```

- **Rafraîchir** côté client via `POST /meet/{room}/token/refresh` (auth requise).
- **Ne jamais** mettre le token dans un log, une URL partagée, un HTML en cache.
- Nom de participant : pas de donnée sensible (le display name suffit).

### 4. Webhooks

Route dédiée, **hors session web**, signature vérifiée (`Authorization` du
webhook LiveKit), idempotente :

| Événement | Effet |
|---|---|
| `room_started` | `status = live`, `started_at` |
| `participant_joined` | `room_participants`, diffuse sur Reverb `room.{id}.presence` |
| `participant_left` | clôture de la ligne, calcul de durée |
| `track_published` | (option) compteur de qualité |
| `room_finished` | `status = ended`, facturation, cleanup, déclenche le résumé |
| `egress_ended` | `recordings.status = complete`, `retention_until` |

Tout webhook écrit une ligne d'audit (reçu, vérifié, traité) : c'est le seul
moyen de déboguer un état incohérent.

### 5. Enregistrement (egress)

```php
$egress = $livekit->startTrackCompositeEgress($roomName, [
    'audio'    => ['filepath' => "recordings/{$room->public_id}.ogg"],
    'presences' => ['kind' => 'audio'],   // ou RoomComposite pour la grille
]);
```

- **Consentement obligatoire** : `consent_recording_at` par participant. Un refus
  bloque le démarrage, pas un simple avertissement.
- Sortie vers S3/R2, **jamais** le disque applicatif (pas de backup local d'un
  fichier contenant des voix de mineurs).
- Lecture par **URL signée expirante**, rôle vérifié.
- `retention_until` renseigné dès la création, purge automatique testée.

### 6. Client (île JS)

```js
const room = new Room({
  adaptiveStream: true,
  dynacast: true,
  videoCaptureDefaults: { resolution: VideoPresets.h720.resolution },
});
await room.connect(wsUrl, token);
```

- Écouter `RoomEvent.Reconnecting`, `Reconnected`, `Disconnected` et **afficher
  un état explicite**. Jamais d'écran figé sans indication.
- Grille > 4 participants : ne monter que les pistes visibles (`adaptiveStream`),
  vignettes audio-only pour les autres.
- Un participant qui parle fort mais n'est pas visible doit rester audible
  (routeur audio indépendant de la grille visuelle).

### 7. Qualité et réseau marocain

- Cible : 8 profs, 4G, salle de classe → audio impeccable avant tout.
- Tester systématiquement en DevTools throttling (Regular 3G) et en coupure
  réseau simulée (`Offline` puis retour).
- `leaveOnDisconnect`, `reconnectPolicy` explicite (backoff).
- Mode `audioOnly` automatique si la bande passante chute, avec un bandeau qui
  l'annonce.

## Pièges connus

1. **Token longue durée pour « simplifier ».** Un token de 24 h fuité = accès
   permanent à une room. 60 s + refresh.
2. **Utiliser l'ID auto-incrémenté comme nom de room.** Fuite d'information et
   collision si migration. Utiliser `public_id`.
3. **Créer la room LiveKit à la réservation.** Les rooms inutilisées consomment
   et se ferment ; créer au premier join (ou par job planifié proche de l'heure).
4. **Webhook traité dans le middleware web.** LiveKit n'a pas de CSRF ni de
   session : route API dédiée, signature, idempotence.
5. **Enregistrer sans consentement tracé.** Risque juridique direct (mineurs,
   loi 09-08).
6. **Afficher 12 vidéos en 720p.** Le CPU du prof explose et le réseau sature.
7. **Oublier `emptyTimeout`.** Rooms fantômes, compteurs de participants faux.
8. **Confondre présence Reverb et présence LiveKit.** Une seule source de vérité
   pour l'UI : LiveKit pour la room, Reverb pour le reste du site.

## Checklist avant de rendre

- [ ] Token TTL ≤ 60 s + route de refresh avec policy.
- [ ] `public_id` partout, jamais l'ID interne.
- [ ] Webhooks signés, idempotents, audités, testés (rejeu).
- [ ] Consentement d'enregistrement bloquant, `retention_until` renseigné.
- [ ] États UI : connecting / live / reconnecting / error / ended.
- [ ] Test Playwright : 2 contextes navigateur rejoignent, s'entendent, quittent.
- [ ] Test réseau dégradé documenté dans la PR.
- [ ] Aucune métrique manquante : join rate, temps de connexion, durée.
