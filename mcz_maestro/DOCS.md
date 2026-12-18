# MCZ Maestro HA

Passerelle MQTT entre un poêle **MCZ Maestro « classique »** (pas Maestro+) et Home Assistant,
avec **choix du mode de connexion : `local` ou `cloud`**, et **découverte MQTT automatique**
(les entités apparaissent seules dans HA, regroupées sous un appareil « Poêle MCZ »).

Projet indépendant de l'ancien add-on *Maestro Gateway MC* : slug, topics MQTT et identifiants d'entités différents, les deux peuvent coexister.

> Le Maestro+ (M1+, app « MCZ Maestro+ ») utilise une API différente et n'est pas concerné.

## Modes de connexion

| Mode | Principe | Prérequis |
|---|---|---|
| `local` | Websocket direct sur le module Maestro (`ws://<ip>:81`) — aucune dépendance internet | HA doit joindre le poêle : soit via son point d'accès Wi-Fi (`192.168.120.1`), soit via son IP sur votre réseau s'il y est connecté |
| `cloud` | Serveur socket.io MCZ (`http://app.mcz.it:9000`), comme l'app Maestro | Poêle connecté à internet + n° de série et MAC (app Maestro › Réglages › Info) |

Changer de mode = modifier l'option `connection_mode` puis redémarrer l'add-on. Les entités HA restent
identiques (mêmes `unique_id`), seuls les capteurs de diagnostic indiquent le mode actif.

## Configuration minimale

**Local :**
```yaml
connection_mode: local
local_host: 192.168.120.1
local_port: 81
```

**Cloud :**
```yaml
connection_mode: cloud
cloud_serial: "1234567890123"
cloud_mac: "AABBCCDDEEFF"
```

Le broker MQTT est récupéré automatiquement depuis l'add-on Mosquitto : laissez `mqtt_host` vide.

L'app se connecte au broker en **MQTT 5** (option `mqtt_protocol`, valeur par défaut `5`), la version exigée par
Home Assistant. Mettez `3.1.1` uniquement si vous utilisez un ancien broker externe qui ne gère pas MQTT 5.

## Entités créées

- `climate` : marche/arrêt, consigne (pas de 0,5 °C), température ambiante, ventilation ambiance
- `switch` : marche, Eco, Silence, Chronothermostat, Active, effets sonores, mode été, antigel
- `select` : puissance 1–5, régulation auto/manuel (= Dynamic / Manual de l'app MCZ), ventilation ambiance
  (+ canalisées selon `ducted_fans`)
- `number` : consigne, **minuterie sleep** (0–490 min, pas de 10 min), **températures chrono T1 / T2 / T3**
- `button` : acquitter l'alarme, **réinitialiser Active**, **mettre le poêle à l'heure**, rafraîchir
- `sensor` : état, températures (ambiante, fumées, carte mère, Active), heures de fonctionnement,
  heures avant entretien, nb d'allumages, RPM extracteur / vis sans fin, horloge du poêle, **firmware**,
  **dernière alarme** (+ historique horodaté en attributs), **programme chrono du jour** (+ semaine en attributs),
  sondes WiFi 1–3 (désactivées par défaut)
- avec `adaptive: true` uniquement : `select` **profil de chauffe** (manual / dynamic / overnight / comfort / power),
  `switch` **mode adaptatif** et capteur **profil**. N'activez cette option que si l'app MCZ affiche les modes
  Comfort / Overnight / Power ; sinon votre poêle ne connaît que Manual / Dynamic (select « Régulation »).
- `binary_sensor` : en chauffe, alarme, pellets bas, bougie, connexion poêle

Réglages de combustion (`select`, catégorie configuration) : **Recette air** (-2 à +2) et **Recette granulés** (-3 à +3).
Ils sont écrits dans la mémoire du poêle : à modifier à la main, pas depuis une automatisation répétitive.

Avec `hydro: true` : températures chaudière / puffer / retour et consigne chaudière.

Changer la **puissance** passe toujours le poêle en régulation **manuelle** (sinon la puissance est ignorée).
`auto_regulation: true` repasse en régulation **auto** quand on change la consigne.

## Topics MQTT

| Topic | Sens | Contenu |
|---|---|---|
| `mcz_maestro/state` | publié | JSON complet (retenu) |
| `mcz_maestro/bridge/status` / `mcz_maestro/stove/status` | publié | `online` / `offline` |
| `mcz_maestro/set/<commande>` | commande | `power`, `setpoint`, `power_level`, `fan_ambient`, `fan_ducted1`, `fan_ducted2`, `regulation`, `profile` (manual…power), `eco`, `silent`, `active`, `chrono`, `chrono_t1`/`t2`/`t3` (°C), `chrono_day` (`lundi|<24 hex>`), `sound`, `sleep` (minutes, 0 = off), `summer`, `antifreeze`, `adaptive`, `pellet_sensor`, `boiler_setpoint`, `air_recipe` (-2…+2), `pellet_recipe` (-3…+3), `reset_alarm`, `reset_active`, `sync_clock`, `refresh` |
| `mcz_maestro/raw_command` | commande | brut `id,valeur` ou multiple `id,valeur;id,valeur` |

### Compatibilité avec l'ancien add-on (`legacy_enabled`, **désactivé par défaut**)

- publication du **JSON historique** (clés françaises : `Etat du poele`, `TEMP - Consigne`…) sur `Maestro/State` ;
- commandes **multiples** acceptées sur `Maestro/Command` : `34,1;42,21` (la consigne 42 reste en °C).

⚠️ N'activez cette option **qu'après avoir arrêté l'ancien add-on**, sinon chaque commande `Maestro/Command` serait envoyée deux fois au poêle.

## Paramètres utiles (`raw_command`)

| id | Rôle | Valeurs |
|---|---|---|
| 34 | Marche / arrêt | 1 / 40 |
| 36 | Puissance | 1–5 |
| 37 / 38 / 39 | Ventilateur ambiance / canalisé 1 / 2 | 0 = off, 1–5, 6 = auto |
| 40 | Régulation | 1 = auto (thermostat), 0 = manuel |
| 41 / 45 / 35 | Eco / Silence / Active | 0 / 1 |
| 42 | Consigne | °C (×2 appliqué automatiquement) |
| 1111 | Chronothermostat | 0 / 1 |
| 1108 / 1109 / 1110 | Températures chrono T1 / T2 / T3 | °C entiers, T1 < T2 < T3 |
| 149 | Profil | 0 manuel, 1 dynamic, 2 overnight, 3 comfort, 4 power (+10 = adaptatif) |
| 57 | Sleep | pas de 10 min (1–49), 0 = désactivé |
| 50 / 58 / 154 / 148 | Effets sonores / été / antigel / sonde pellet | 0 / 1 |
| 1 | Acquittement alarme | 255 |
| 2 | Réinitialisation Active | 255 |

⚠️ Les cellules techniques (0, 46, 47, 48, 55 : boot, reset usine, menu technique) ne sont volontairement pas exposées.

## Coexistence avec l'ancien add-on

- **Cloud** : les deux peuvent tourner en même temps (comme l'app sur le téléphone).
- **Local** : le module Maestro accepte peu de connexions websocket simultanées ; si l'ancien add-on est aussi en local, arrêtez-le pendant les tests ou testez le nouveau en cloud.

## Crédits

Anthony-55 (script d'origine), Chibald (maestrogateway local), pipolaq (version cloud), SebLz (add-on).
