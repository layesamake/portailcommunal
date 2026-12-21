# Administration municipale du portail .sn

Service indépendant du CMS WordPress .com. Il fournit une administration Django, un espace citoyen et un flux public de publications. Les six sections sont disponibles. Les villages, quartiers et paiements sont exclus.

## Super administration

La console centrale se trouve sous `/plateforme/` sur le domaine d’administration. Elle exige un super administrateur avec TOTP. Elle gère les communes, leurs domaines, les utilisateurs, les groupes de permissions et leurs paramètres visuels, ainsi que le journal.

Sur un terminal privé du serveur, réserver un compte sans accès avec `python manage.py enroll_platform_admin LOGIN EMAIL --reserve`, puis l’activer avec la même commande et `--activate-reserved`. L’activation demande un mot de passe et affiche le secret TOTP à importer dans une application d’authentification. Garder ce secret hors des journaux.

Pour ajouter un domaine public, créer son entrée, publier la preuve TXT affichée, lancer l’action de vérification puis activer le domaine. Le DNS A et la route HTTPS du proxy doivent être configurés par l’exploitant. Les domaines inconnus ou non vérifiés sont refusés par l’application. Les comptes agents sont créés par la commande `enroll_staff`.

## Développement local

Depuis ce dossier, avec Python 3.13 ou supérieur

```sh
python -m venv .venv
# Activer le venv selon votre système
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py enroll_staff redaction --role Rédacteur
python manage.py enroll_staff validation --role Validateur
python manage.py runserver
```

Ouvrir `http://127.0.0.1:8000/admin/`. L’outil de création demande le mot de passe et affiche une URI TOTP à importer dans une application d’authentification. Cette URI est secrète. Utiliser un terminal privé et ne pas la copier dans les journaux ou les tickets. Créer aussi les rôles `Agent de dossiers` et `Auditeur` selon les besoins.

Le rédacteur crée un brouillon. Un agent ayant le droit de publication peut le publier directement, y compris en masse et s’il en est l’auteur. L’état « En relecture » reste disponible, mais il est facultatif. Une nouvelle version permet de modifier un contenu publié. Les agents voient les données de leur commune. Les citoyens confirment leur adresse et choisissent leur mot de passe à l’activation. En développement, les courriels apparaissent dans le terminal.

Dans les champs de texte enrichi, le bouton Image ouvre la médiathèque de la commune. Les agents peuvent ajouter des fichiers JPEG, PNG ou WebP de 5 Mo maximum. Le serveur les vérifie, retire les métadonnées et les convertit en WebP. Une image de brouillon est accessible aux agents autorisés ; elle devient publique lorsqu’un contenu publié de la même commune la référence. Les vidéos restent insérées par lien YouTube ou Vimeo. Le volume Docker `mediafiles` doit être sauvegardé avec la base de données.

Les contenus publiés apparaissent immédiatement dans `/publications/`. Le registre public affiche les six rubriques, permet de rechercher sans tenir compte des accents dans les titres, résumés et textes, et répartit les résultats sur plusieurs pages. Chaque fiche possède sa page détaillée. Les résultats restent limités à la commune du domaine visité.

La double authentification est obligatoire pour le super administrateur et le groupe `Administrateur communal`. Les agents ordinaires utilisent leur mot de passe et restent limités par leurs permissions. Créez un administrateur communal avec `enroll_staff --role "Administrateur communal"` afin de générer son secret TOTP dans un terminal privé.

La rubrique **Navigation** de `/admin/` permet de modifier le menu public de chaque commune : libellé, chemin interne, ordre, visibilité et présentation en bouton. Les changements sont journalisés. Les comptes habilités peuvent utiliser le rôle `Gestionnaire de navigation` ; le super administrateur y accède également. Le portail charge les liens visibles depuis `/publications/navigation/` et conserve son menu initial si le service est indisponible. Les destinations externes et les chemins vers l’administration sont refusés.

## Publication du portail

Le flux public `/api/publications/` contient uniquement les versions publiées de la commune configurée. Depuis la racine du portail Astro, définir `MUNICIPAL_FEED_URL` sur l’URL HTTPS de ce flux, puis exécuter

```sh
node scripts/sync-municipal-publications.mjs
```

Construire ensuite avec `npm run build:municipal`. La sortie se trouve dans `output/municipal-release`. Ce traitement retire le module villages du résultat, ajoute une politique CSP avec empreintes des scripts intégrés et génère les pages de publications. Le déploiement de cette sortie et le déclenchement automatique après validation restent à raccorder à une chaîne de publication contrôlée.

Les pages historiques du portail utilisent encore le CMS .com pendant la compilation. Elles ne sont pas administrables depuis ce service. Leur reprise dans la nouvelle base et le remplacement de cette dépendance restent à réaliser. Aucune écriture sur le .com n’est effectuée.

## Production

Le fichier `compose.yml` prévoit PostgreSQL, une application Gunicorn et une entrée Nginx avec limites de débit et de taille. Aucun port de base de données ou d’application n’est exposé sur l’hôte. L’entrée rejoint le réseau privé du reverse proxy existant.

1. Créer un enregistrement DNS A pour `admin.communekafountine.sn` vers le VPS après validation de son utilisation.
2. Copier `.env.example` vers un fichier `.env` privé. Générer des secrets aléatoires distincts pour Django et PostgreSQL. Les inscriptions citoyennes sont désactivées par défaut. Pour les ouvrir, renseigner le SMTP de la mairie et définir `MUNICIPAL_CITIZEN_REGISTRATION_ENABLED=true`. Ne jamais versionner ces secrets.
3. Renseigner `EDGE_NETWORK` avec le réseau du proxy, `EDGE_CIDR` avec l’adresse privée du proxy ou un réseau strictement maîtrisé et `APP_PROXY_CIDR` avec le réseau privé de l’entrée Nginx vers l’application. Vérifier les adresses réelles avant démarrage. Les en-têtes d’adresse client sont fiables uniquement depuis ces proxys.
4. Exécuter `docker compose build`, `docker compose up -d db`, puis `docker compose run --rm app python manage.py migrate` et `docker compose run --rm app python manage.py collectstatic --noinput`.
5. Créer les comptes avec `docker compose run --rm app python manage.py enroll_staff NOM --role Rédacteur`. Répéter pour un validateur distinct et les agents de dossiers.
6. Démarrer `docker compose up -d`. Ajouter au Caddy existant les routes décrites dans `deploy/Caddyfile.example`, après sauvegarde et validation de sa configuration. Conserver les autres routes du VPS.
7. Tester la connexion TOTP, la séparation des rôles, les courriels, les refus d’accès aux dossiers d’autrui et la publication avant ouverture.

## Sécurité et exploitation

- ORM paramétré, échappement des modèles, assainissement HTML des contenus historiques, protection CSRF, cookies sécurisés et CSP.
- Deuxième facteur obligatoire dans l’administration. Comptes agents nominatifs et validation par une personne distincte.
- Limites Nginx par adresse et globales, limites applicatives des connexions, taille maximale de 64 Ko et délais d’attente. Les seuils sont à ajuster après essais de charge.
- Les limites locales ne protègent pas contre une saturation du lien réseau. Activer la protection DDoS du fournisseur et, selon le risque, un service de filtrage en amont. Contrôler les accès directs au VPS et la chaîne de confiance des proxys.
- Les fichiers téléversés sont désactivés. Leur ajout nécessitera une quarantaine, une analyse antivirus, des limites de format et de taille et un stockage isolé.
- Sauvegarder PostgreSQL hors du VPS, chiffrer les copies et tester régulièrement une restauration. Restreindre l’accès à la base, qui contient les secrets TOTP et les dossiers citoyens.
- Planifier `python manage.py prune_limits` et la suppression des sessions expirées avec `python manage.py clearsessions`. Organiser la révocation des comptes, la surveillance et la réponse aux incidents.
- Les liens d’activation sont valables 24 heures. Éviter de journaliser les paramètres d’URL sur le proxy externe. Définir les durées de conservation et les formalités de protection des données avec la mairie avant ouverture.

## Fiches métier et reprise de Kafountine

Les fiches spécialisées sont accessibles depuis « Fiches métier » dans chaque rubrique du tableau de bord. Les démarches contiennent les pièces, le mode de dépôt, le coût, le délai et le service responsable. Les relations vers les services sont limitées à la même commune.

Le fichier `portal/data/kafountine_reference.json` est un instantané des fiches publiques exposées par le CMS WordPress de référence. Les données des villages et quartiers sont exclues. Les documents liés restent hébergés à leur source.

Pour vérifier puis importer sur la commune de Kafountine, depuis le conteneur applicatif

```bash
python manage.py import_kafountine_reference IDENTIFIANT_SUPERADMIN
python manage.py import_kafountine_reference IDENTIFIANT_SUPERADMIN --apply
```

L’import crée des brouillons et conserve les références source. Une seconde exécution ignore les fiches déjà importées. La validation et la publication suivent le circuit éditorial habituel.

## Vérifications

`python manage.py test portal` vérifie notamment le second facteur, l’isolement des communes et des dossiers, la validation des publications, la protection CSRF et les limites de requêtes. Exécuter aussi `python manage.py check --deploy` avec la configuration de production, les tests du proxy et une revue de sécurité indépendante avant ouverture.
