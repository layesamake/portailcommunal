# Cahier des charges fonctionnel et technique
Plateforme municipale pour les communes du Sénégal

Version 1.0 proposée pour validation – 20 décembre 2026

## 01. Mandat et périmètre de la plateforme
Une mairie doit pouvoir publier des informations fiables, traiter les sollicitations de ses habitants et rendre compte de son action. Le produit commun doit permettre d’ouvrir un second portail à partir d’une configuration, avec des données, des accès et une identité propres à chaque collectivité.

### Décisions de périmètre

| Interface | Résultat attendu |
| --- | --- |
| Portail public | Chacun trouve une démarche, un service, une décision ou un projet depuis un téléphone, sans créer de compte. |
| Espace citoyen | L’usager dépose et suit ses demandes, échange avec l’agent compétent et participe à la vie communale. |
| Back-office municipal | Les agents instruisent les dossiers, publient après validation et suivent les échéances de leur service. |
| Super administration | L’équipe technique installe, configure, met à jour et supervise les portails avec des accès distincts par commune. |

### Deux exclusions applicables à toutes les phases
Le module « Villages et quartiers », y compris « Mon village / Mon quartier », relève d’un autre projet. Cette décision vaut aussi pour Kafountine. Une adresse ou un point sur une carte suffit à localiser un projet, un signalement ou un équipement.

Les paiements et transactions financières sont exclus de toutes les interfaces, des données métier et des intégrations. La commune peut indiquer un tarif à titre informatif, publier ses budgets et marchés et organiser un budget participatif. Ces usages relèvent de l’information et de la concertation.

### Condition d’ouverture
Chaque mise en service exige une preuve d’isolement des données, une restauration réussie et la clôture des défauts critiques ou élevés. La mairie prononce la recette métier. Le responsable sécurité consigne son avis et l’exploitant confirme la capacité de reprise.

## 02. Gouvernance et arbitrages de lancement
Kafountine sert de référence et de pilote proposé. Le responsable produit maintient un périmètre commun aux mairies. Chaque commune valide ses contenus, ses prestations et les pouvoirs délégués à ses agents.

### Responsabilités de la mise en service

| Acteur à désigner | Décision et preuve attendue |
| --- | --- |
| Autorité municipale | Approuve le périmètre, les engagements de service et l’ouverture. Signe le procès-verbal de recette. |
| Secrétaire municipal | Désigne les responsables de chaque service, les remplaçants et les valideurs. Tient la matrice des délégations. |
| Services municipaux | Confirment les pièces, tarifs affichés, délais, motifs de décision, modèles de documents et modalités de retrait. |
| Référent données | Instruit la qualification des traitements avec le conseil juridique. Vérifie les formalités, contrats, durées et droits. |
| Responsable sécurité | Pilote les risques, examine les preuves, suit les corrections et coordonne la réponse aux incidents. |
| Équipe technique | Conçoit et maintient le logiciel. Livre schémas, tests, mises à jour, procédures de déploiement et de retour arrière. |
| Exploitant | Supervise les services, les sauvegardes et les alertes. Tient le registre des incidents et des restaurations. |

### Choix à confirmer avant engagement
L’architecture cible, les durées de conservation, les seuils de disponibilité et les délais de correction sont des propositions de travail. Le porteur du projet les chiffre et les soumet à validation avant contractualisation. Les quatre phases fixent un ordre de livraison. Le calendrier dépend des effectifs, du volume de reprise et des prestataires retenus.

Avant le premier développement, valider un jeu de données fictives, une seconde commune de test et trois parcours témoins. Ils couvrent la publication d’un acte, le traitement d’un signalement et la délivrance d’une attestation.

## 03. Sécurité dès la conception
Le responsable sécurité tient un registre des risques par version. Chaque risque comporte un scénario, les données exposées, le contrôle préventif, la preuve de détection, le responsable et la date de réexamen. Le contrôle porte sur les quatre interfaces et les traitements automatiques.

### Menaces prioritaires et conditions de refus

| Scénario redouté | Contrôle à démontrer en préproduction |
| --- | --- |
| S01. Compte d’agent usurpé | Un mot de passe seul ne donne pas accès à l’administration. L’astreinte peut fermer toutes les sessions compromises. |
| S02. Dossier communiqué au mauvais usager | L’API, le stockage, les caches, la recherche et les exports vérifient la commune, le titulaire et le mandat. Le refus est tracé. |
| S03. Fausse publication | La version approuvée est identifiable. Toute modification sensible impose une nouvelle validation. La mairie peut retirer puis rétablir un acte. |
| S04. Pièce jointe dangereuse | Chaque fichier reste inaccessible pendant l’analyse. Un échec le maintient en quarantaine et prévient l’agent. |
| S05. Indisponibilité ou rançongiciel | Une copie isolée permet de rétablir les services dans les objectifs convenus. Les accès d’administration courante ne peuvent effacer cette copie. |
| S06. Mise à jour compromise | Seules les versions identifiées, revues, testées et approuvées sont déployées. Le retour à la version sûre est répété. |
| S07. Abus d’un accès technique | Une intervention exige un ticket, un périmètre, une durée et un contrôle indépendant des traces. |

### Référentiel de vérification
Le projet propose le niveau 2 de l’OWASP ASVS 5.0.0 pour les exigences applicables [R1]. Pour chaque exigence, le prestataire renseigne le composant, la méthode de vérification, le résultat et la preuve. Toute exclusion technique est motivée et revue. Une revue indépendante précède chaque première ouverture et tout changement majeur de frontière d’accès.

## 04. Identités, sessions et privilèges
Chaque agent utilise un compte nominatif. Un agent également citoyen choisit explicitement son espace. Un droit professionnel ne se propage jamais à une session citoyenne. La mairie vérifie le départ des agents et la fin des mandats [R2, R3].

### Contrôles obligatoires

| Réf. | Exigence |
| --- | --- |
| S08 | Imposer l’authentification multifacteur à tous les agents et opérateurs. Exiger une clé de sécurité ou une clé d’accès WebAuthn avec vérification de l’utilisateur pour les comptes privilégiés. Prévoir un second moyen de secours de même niveau. |
| S09 | Pour les citoyens, confirmer le téléphone ou le courriel. Exiger une preuve supplémentaire pour un changement de coordonnées sensibles, un export personnel ou une démarche à identité vérifiée. |
| S10 | Utiliser un service d’identité éprouvé. Protéger les mots de passe par hachage adaptatif salé, filtrer les mots de passe compromis et limiter les tentatives par compte et origine. Les réponses de récupération restent génériques. |
| S11 | Les liens de récupération sont temporaires et à usage unique. Révoquer les sessions après récupération, prévenir l’ancien canal et enregistrer l’opération. La perte d’un facteur privilégié exige un contrôle humain indépendant. |
| S12 | Sessions web par cookies Secure, HttpOnly et SameSite adaptés au parcours. Renouveler l’identifiant à la connexion et au changement de privilège. Expiration proposée pour les agents après 15 minutes d’inactivité ou 8 heures cumulées. |
| S13 | Refuser tout accès non explicitement accordé. Le serveur contrôle les champs lus et écrits, la ressource, le service, la commune, le mandat et la durée de délégation à chaque opération. |

### Contrôle du cycle de vie
Désactiver immédiatement les comptes sortants et invalider les sessions à chaque retrait de privilège. Le secrétaire municipal examine les droits chaque trimestre et à chaque changement de mandature. Tester le retrait sur un navigateur déjà connecté, un export en attente et un accès mobile.

## 05. Protection du site, des API et des fichiers
Le filtrage réseau protège l’entrée publique. L’application contrôle les droits et la validité de chaque opération, y compris les appels internes du CMS, les aperçus et les tâches en arrière-plan [R1, R2, R4].

### Défenses applicatives

| Réf. | Exigence et comportement attendu |
| --- | --- |
| S14 | Imposer HTTPS, renouveler et surveiller les certificats, activer HSTS après vérification des domaines. Chiffrer les flux internes sensibles, bases, fichiers et sauvegardes. Restreindre les clés à leur environnement. |
| S15 | Valider schémas et tailles côté serveur. Employer des requêtes paramétrées, encoder les sorties, assainir le texte riche et imposer une politique de sécurité du contenu. Interdire l’exécution des formules issues d’un export CSV. |
| S16 | Contrôler origine et jetons anti-CSRF pour les écritures par cookie, limiter CORS aux origines nécessaires et interdire l’intégration de l’administration dans un cadre tiers. Limiter les appels sortants aux services approuvés. |
| S17 | Limiter débit, taille, pagination, coût des requêtes et fréquence des messages par opération. Prévoir une protection contre les saturations, une limitation progressive et un recours accessible pour l’usager bloqué. |
| S18 | Autoriser les formats utiles par démarche. Vérifier extension, type réel, taille et contenu. Renommer les fichiers, isoler l’analyse antivirus et supprimer les métadonnées sensibles des photos publiées. |
| S19 | Séparer médias publics et stockage privé. Autoriser chaque lecture avant diffusion, avec accès temporaire et révocable. Interdire l’indexation, le cache partagé et le stockage hors ligne des documents privés. |

### Preuves de recette
Un fichier de test inoffensif refusé reste en quarantaine. Un lien expiré ou révoqué ne livre aucun contenu. Une version privée ne produit ni miniature publique ni extrait dans la recherche. Le service public continue à répondre durant un test de charge convenu.

## 06. Développement, hébergement et mises à jour
L’équipe technique applique ces contrôles dès la première version publique. Les droits sur le code, l’hébergement, le domaine et la diffusion des versions font partie du périmètre [R5].

### Chaîne de livraison

| Réf. | Mesure exigée | Preuve à fournir |
| --- | --- | --- |
| S20 | Séparer développement, recette et production. Employer des données fictives en recette et des identités techniques propres à chaque environnement. | Inventaire des environnements et test de séparation. |
| S21 | Protéger les branches de livraison et exiger une revue par un second intervenant. Verrouiller les dépendances, inventorier les composants et contrôler les secrets, le code et les dépendances à chaque livraison. | Historique de revue, rapports de contrôle et inventaire versionné. |
| S22 | Conserver les secrets dans un coffre. Limiter leur durée et leur portée, tester leur rotation et leur révocation. Authentification forte pour le domaine, le DNS et l’hébergement. | Registre des détenteurs et exercice de révocation. |
| S23 | Réserver bases, consoles, files de tâches et sauvegardes au réseau privé. Restreindre les accès techniques par une passerelle contrôlée. Interdire comptes par défaut, mode débogage et secrets dans le navigateur. | Revue de configuration et liste des interfaces exposées. |
| S24 | Identifier l’origine et l’intégrité des versions. Déployer progressivement, surveiller les erreurs et préparer une restauration compatible avec le schéma de données. | Version, empreinte, journal de livraison et essai de retour arrière. |

### Délais proposés de correction
Le responsable sécurité apprécie la gravité selon l’exposition, la facilité d’exploitation et les conséquences pour les usagers. En production, isoler immédiatement une fonction activement compromise. Pour une vulnérabilité critique, viser une mesure compensatoire sous 24 h et une correction vérifiée sous 72 h. Pour une gravité élevée, viser 7 jours, pour une gravité moyenne 30 jours. Le délai court dès qualification. Tout dépassement déclenche une décision documentée de maintien restreint ou de suspension.

## 07. Données personnelles et confidentialité
La mairie et ses prestataires documentent, avant toute collecte réelle, les finalités, catégories de données, destinataires, durées, lieux d’hébergement, transferts, sous-traitants et responsabilités. Le premier formulaire de contact entre dans ce périmètre.

### Cadre sénégalais
Le référent juridique qualifie chaque traitement au regard de la loi sénégalaise n° 2008-12 du 25 janvier 2008 et des textes applicables [R6]. L’article 20 vise notamment certaines interconnexions et l’usage d’un identifiant national. L’article 21 prévoit, pour les catégories qu’il énumère, une procédure particulière concernant notamment les collectivités locales. Examiner en priorité les données de filiation et de santé.

Avant activation, consigner la formalité applicable auprès de la Commission de protection des données personnelles, sa justification et la preuve de son accomplissement. Le responsable municipal valide également les conditions de communication des actes et la valeur des documents délivrés en ligne.

### Politique par catégorie

| Données | Accès, conservation et fin d’usage |
| --- | --- |
| Publiques | Vérifier la communicabilité, les droits sur les médias, les coordonnées et les métadonnées. Publier une copie expurgée si nécessaire. |
| Interne | Restreindre les brouillons, notes et arbitrages aux agents concernés. Distinguer les commentaires internes des réponses aux usagers. |
| Personnelles | Limiter les champs obligatoires. Afficher la finalité et les modalités d’exercice des droits. Vérifier l’identité avant remise d’une copie. |
| À accès restreint | Journaliser la consultation des justificatifs et exports sensibles. Fixer les durées, les obligations d’archivage, les suspensions de purge et le sort des sauvegardes. |

### Droits et contrôle
L’usager suit ses demandes d’accès, de rectification et de fermeture. Le référent motive la réponse, consigne les actions réalisées et applique les règles de conservation validées. La commune teste la purge sur données fictives et vérifie qu’une restauration réapplique les décisions de suppression.

## 08. Détection, réponse aux incidents et continuité
L’exploitant surveille les accès, la disponibilité, les anomalies de publication et les sauvegardes. La mairie tient une liste de contacts joignables hors du portail ainsi qu’une procédure de continuité au guichet [R7, R8].

### Journalisation et alertes
S25. Centraliser les traces horodatées dans un espace protégé en écriture et distinct du compte applicatif. Conserver acteur, commune, action, objet, résultat et identifiant de corrélation. Exclure secrets, justificatifs, messages privés et contenu des bulletins de vote.

S26. Alerter sur les créations de privilèges, consultations massives, exports inhabituels, échecs de connexion répétés, retraits de documents, changements DNS et interruptions de sauvegarde. Tester l’acheminement jusqu’à l’astreinte, y compris en cas de panne du portail.

### Conduite en cas de compromission

| Moment | Responsable et action |
| --- | --- |
| Détection | L’astreinte ouvre un incident, évalue les communes touchées et préserve les preuves. Pour une compromission majeure, cible proposée de prise en charge sous 30 minutes, avec astreinte financée. |
| Confinement | L’exploitant isole le composant, suspend les accès touchés, révoque les secrets exposés et active le canal de secours. La mairie informe les usagers des démarches alternatives. |
| Reprise | Restaurer un état sain, vérifier les droits et l’intégrité des dossiers, rapprocher les dépôts récents, puis rouvrir progressivement après décision conjointe. |
| Suivi | Le référent qualifie les notifications requises. Le responsable sécurité produit la chronologie, les conséquences, les corrections, leurs responsables et les dates de contrôle. |

### Sauvegarde et restauration
S27. Conserver des copies chiffrées et une copie déconnectée ou immuable sous identité distincte. Sauvegarder bases, objets, configurations et moyens de récupération des clés. Tester une restauration isolée avant ouverture, puis chaque trimestre et après modification majeure. Consigner durée, point restauré, écarts et résultat des contrôles.

## 09. Portail public et six rubriques communes
L’accueil donne accès à la recherche, aux démarches fréquentes, aux alertes et aux coordonnées. L’administrateur choisit les accès rapides et ordonne les sections. L’accueil présente le mot du maire, les chiffres clés, les dernières publications, les projets, l’agenda et les partenaires. Le pied de page donne accès aux mentions légales, à la confidentialité, à l’accessibilité et au plan du site. Chaque contenu dispose d’une source unique, réutilisable dans les listes et pages thématiques.

| Rubrique | Périmètre de publication |
| --- | --- |
| F01. La mairie | Histoire, géographie, population datée, chiffres clés et carte. Maire, biographies, mandatures, élus, commissions, séances, organigramme, annuaire des services, stratégie, plan de développement communal, coopération et contacts. |
| F02. Démarches et services | État civil, documents administratifs, urbanisme et foncier, fiscalité informative, action sociale, économie, environnement et associations. Fiches, formulaires, FAQ et accès aux services activés. |
| F03. Projets et réalisations | Liste et carte filtrées par secteur, année et statut. Programmes, objectifs, bénéficiaires, partenaires, coûts publiables, calendrier, photos, avancement daté, bilans et propositions de partenariat. |
| F04. Transparence | Budgets et indicateurs, actes, délibérations, ordres du jour, procès-verbaux, marchés publics, rapports, données ouvertes, archives et demandes d’information. |
| F05. Vie communale | Actualités, alertes, agenda, éducation, santé, économie, emploi, jeunesse, sport, culture, tourisme, environnement, associations, équipements, numéros utiles et médiathèque. |
| F06. Participation citoyenne | Signalements, réclamations, dialogue avec les élus, consultations, idées, initiatives, bénévolat, diaspora, enquêtes et budget participatif selon les modules ouverts. |

### Navigation et recherche
Les six entrées restent stables. Sur mobile, les sous-rubriques se déplient au clavier ou au toucher. La recherche couvre textes, catégories, démarches, équipements et documents publics, avec filtres, suggestion de synonymes et solution de contact si aucun résultat ne convient. Tout retrait purge également les caches et l’index.

## 10. Publication, transparence et projets
La mairie nomme un responsable et un valideur pour chaque famille de contenus. L’éditeur propose des blocs de texte, images, tableaux, chiffres clés, listes liées, cartes et formulaires accessibles.

### Exigences fonctionnelles

| Réf. | Comportement attendu |
| --- | --- |
| F07. Publication | Brouillon, aperçu authentifié, soumission, retour motivé, validation, programmation, mise en ligne et archivage. Une version de travail laisse la version publique disponible. Les alertes expirent automatiquement. |
| F08. Institution | Rattacher chaque fonction élective à une mandature et à des dates. Conserver les anciens élus et sessions. Empêcher le chevauchement des mandats de maire et les boucles hiérarchiques. |
| F09. Projets | Enregistrer secteurs, jalons, dates prévues et réelles, intervenants, indicateurs et résultats. La page, la carte et les abonnements utilisent la dernière progression approuvée, entre 0 et 100 %. Distinguer achèvement et réception. |
| F10. Transparence | Importer des états agrégés validés par exercice, période et source. Prévisualiser les erreurs, empêcher un doublon, conserver les versions et afficher les taux avec période et dénominateur. Indiquer une donnée indisponible si la base manque. |
| F11. Documents | Classer actes, marchés, rapports et jeux de données par année, catégorie et référence. Proposer les formats accessibles et les exports autorisés. Lier la version communicable à l’original interne. |
| F12. Vie locale | Réutiliser les fiches d’établissement sur les cartes et les pages thématiques. Contrôler les suggestions publiques. Gérer lieux, organisateurs, inscriptions, capacités et annulations des événements. |

### Recette métier
Une seconde personne approuve un acte. Le rédacteur prépare une correction. Le public continue de voir la version approuvée. Après retrait, son ancien lien ne livre plus le document. Le journal conserve auteur, décisions et versions, avec la possibilité de republier une version vérifiée.

## 11. Espace citoyen et relation avec les services
Le tableau de bord priorise les actions attendues, puis les dossiers, rendez-vous, réponses et abonnements. Les fonctionnalités disponibles dépendent de la commune et du profil actif. Une action doit conserver le contexte du dossier sur mobile.

| Parcours | Interaction avec le back-office et résultat |
| --- | --- |
| F13. Inscription | Confirmer un téléphone ou un courriel, compléter le profil au besoin. Le service habilité examine la preuve d’identité lorsque la prestation l’exige. La décision et son motif sont consultables. |
| F14. Organisation | L’usager choisit son identité personnelle ou un mandat pour une association, un GIE, une coopérative ou une entreprise. L’agent vérifie le pouvoir et sa durée. Chaque action conserve auteur et bénéficiaire. |
| F15. Rendez-vous | Le service définit lieux, agents, capacités, congés et créneaux. Réservation, audience motivée, confirmation, report, rappel, annulation et présence alimentent un calendrier commun. |
| F16. Signalement | L’usager décrit le problème, situe l’adresse et joint une photo facultative. Le service qualifie, affecte, programme, intervient et répond. L’usager confirme ou demande un réexamen. |
| F17. Réclamation | Associer une doléance, une suggestion ou un recours à un dossier. Le responsable attribue une priorité, répond et suit le réexamen. Une demande d’information peut recevoir une copie communicable ou une décision motivée. |
| F18. Communication | Conversations par dossier, fichiers protégés, modèles de réponse, accusés de lecture, assistance et historique. Les notifications externes invitent à se connecter pour lire le détail. |
| F19. Personnalisation | Favoris, projets suivis, fil local, langue, accessibilité, abonnements, canaux, appareils et demandes relatives aux données. Le désabonnement s’applique avant le prochain envoi facultatif. |

### Cas limite
Si deux personnes demandent la dernière place au même moment, une seule reçoit la confirmation. La seconde voit les créneaux encore disponibles. Une annulation rend la place à nouveau accessible.

## 12. Guichet numérique et dossiers administratifs
Chaque service choisit les démarches ouvertes en ligne. Pour chaque prestation, il valide les bénéficiaires, justificatifs, conditions, tarif indicatif, délais, lieu, niveau d’identité et modalités de délivrance. Une fiche peut orienter vers le guichet physique.

### F20 à F24. Du dépôt à la clôture

| Étape | Travail de l’usager et du service |
| --- | --- |
| F20. Préparation | L’usager choisit le bénéficiaire, complète les champs conditionnels, photographie ou sélectionne les pièces puis vérifie le récapitulatif. Un brouillon privé permet de reprendre après interruption. |
| F21. Dépôt | Figer formulaire, circuit, instructions et pièces à la date de dépôt. Réserver une référence unique, créer l’historique et confirmer la réception. Un nouvel envoi de la même opération retrouve le dossier initial. |
| F22. Instruction | Affecter selon le service et l’échéance. L’agent contrôle chaque pièce. Il demande un complément précis, explique le motif et le délai, puis conserve les versions successives lors de la reprise. |
| F23. Décision | Un responsable habilité approuve ou motive le refus. Seules les transitions prévues sont possibles. L’usager peut solliciter une correction, une annulation ou un réexamen selon la procédure. |
| F24. Délivrance | Produire la version approuvée, informer l’usager, permettre le téléchargement autorisé ou le retrait en mairie. Tracer la remise et le destinataire. Clôturer puis proposer une évaluation. |

### États communiqués à l’usager
Le suivi distingue brouillon, reçu, en instruction, à compléter, en validation, disponible, à retirer, refusé, annulé et terminé. Les changements d’agent et notes internes restent dans le dossier administratif.

### Vérification d’un document
Le porte-documents réunit justificatifs, convocations, accusés et documents délivrés. Un QR code facultatif porte un identifiant opaque révocable. La vérification communique l’état de validité et les seules mentions autorisées. Une référence séquentielle ne permet aucun téléchargement.

## 13. Participation, diaspora et concertation
La mairie publie le règlement, l’éligibilité, le calendrier, les critères de sélection et les modalités de restitution avant l’ouverture de chaque dispositif. Le responsable désigné peut suspendre une opération et documenter sa décision.

| Dispositif | Parcours et règles |
| --- | --- |
| F25. Consultation | Le citoyen consulte les pièces et répond au questionnaire versionné. Les contributions publiques sont modérées. La mairie publie synthèse, résultats agrégés, décisions et suites données. |
| F26. Boîte à idées | Proposition, modération motivée, soutien unique par compte et par idée, étude et réponse. La conversion d’une idée retenue en projet conserve le lien d’origine. |
| F27. Initiatives | Proposer une action, déclarer des compétences, s’inscrire, annuler ou recevoir une attestation. L’organisateur gère capacité, présences et communications. |
| F28. Diaspora | Déclarer volontairement lieu de résidence, expertise et disponibilités. Adresser un projet ou une offre de partenariat. Le service de coopération instruit et répond dans la messagerie. |
| F29. Budget participatif | Par édition, afficher l’enveloppe indicative, recevoir les projets, vérifier recevabilité et faisabilité, recueillir les votes, publier le classement et suivre les projets retenus. |
| F30. Satisfaction | Lier une évaluation à un service terminé, éviter les doublons, agréger les résultats par période et indiquer les plans d’amélioration. Écarter les groupes trop restreints pour une restitution confidentielle. |

### Condition spécifique au vote
Le règlement fixe l’unité de participation et le mode de décompte. Contrôler l’éligibilité, l’unicité et les dates sur le serveur. Pour un scrutin secret, séparer émargement et bulletins, éviter les corrélations dans les journaux et faire examiner le dispositif avant ouverture. Si la confidentialité requise reste indémontrée, maintenir la consultation informative et suspendre le vote.

## 14. Back-office municipal et super administration
L’agent retrouve les six rubriques du portail dans la navigation éditoriale. La file de travail transversale groupe les sollicitations par référence, service, priorité, échéance et état. Les compteurs et résultats sont limités aux dossiers autorisés.

### Administration de la commune

| Fonction | Capacités attendues |
| --- | --- |
| F31. Pilotage | Tableau de bord adapté au rôle, tâches, agenda, alertes de retard, validations et actions rapides. Vues enregistrées et filtres. Confirmer les actions groupées et rendre compte des erreurs par dossier. |
| F32. Services | Configurer formulaires, pièces, étapes, délais ouvrés, motifs de décision, transitions, délégations et modèles. Tester une version avec données fictives avant activation. |
| F33. Communication | Bibliothèque de médias, traductions, modèles de réponse, campagnes, abonnements et historique des envois. Respecter les préférences et distinguer les communications de service. |
| F34. Personnalisation | Logo, couleurs, typographies, en-tête, menus, accueil, pied de page, langues, domaines, référencement, redirections et aperçu mobile. Bloquer une combinaison de couleurs insuffisamment contrastée. |
| F35. Rapports | Suivre volumes, ancienneté, délais, résolution, participation, avancement et satisfaction par période. Définir la formule, la source et le dénominateur. Tracer les exports PDF et CSV. |

### F36. Exploitation de plusieurs communes
L’opérateur gère modèles, domaines, certificats, modules, dépendances, versions, incidents, tickets d’assistance et calendrier des mises à jour. Les offres Essentiel, Avancé et Intégral restent des profils de configuration proposés. Essentiel regroupe les publications et le contact. Avancé ajoute les comptes, la relation citoyenne et la concertation. Intégral ajoute le guichet, la délivrance et le vote. Les contrôles de sécurité s’appliquent à toutes les offres.

La désactivation d’un module bloque les nouvelles entrées et les appels correspondants. Avant désactivation, traiter ou transférer les dossiers encore ouverts et conserver les archives selon les droits applicables. Tester la réactivation et l’intégrité des liens.

## 15. Matrice des habilitations
Le rôle donne une capacité. Le rattachement à une commune, un service, un dossier et une période en limite l’exercice. Les règles ci-dessous s’appliquent aussi aux exports, aux aperçus, aux documents et aux appels directs [R2].

| Profil | Actions autorisées par défaut | Limite ou validation |
| --- | --- | --- |
| Visiteur | Lire et rechercher les contenus publiés. Utiliser les formulaires ouverts. | Aucune lecture des dossiers. |
| Citoyen | Gérer ses coordonnées, brouillons, démarches et échanges. | Seules ses données et les actions permises par l’état du dossier. |
| Représentant | Agir pour une organisation sélectionnée. | Mandat valide, contrôlé à chaque action. |
| Rédacteur et traducteur | Préparer les contenus ou traductions confiés et les soumettre. | Publication réservée au valideur habilité. |
| Communication et modération | Publier les versions approuvées, modérer et administrer les campagnes confiées. | Accès limité aux contributions et contenus concernés. |
| Agent instructeur | Traiter les dossiers affectés, demander une pièce et préparer une décision. | Aucune extension autonome de ses droits. |
| Responsable de service | Affecter, superviser et statuer selon sa délégation. | Périmètre du service et double contrôle prévu. |
| Projets, budgets et marchés | Renseigner les données de publication de son domaine. | Validation distincte des données sensibles. |
| Maire et secrétariat | Piloter les indicateurs, traiter les audiences et approuver selon les délégations. | Accès individuel motivé et habilité. |
| Administrateur municipal | Paramétrer le portail, inviter, suspendre et gérer les rôles autorisés. | Aucun accès automatique aux pièces privées. |
| Auditeur et support | Lire les traces autorisées ou intervenir sur ticket approuvé. | Périmètre et durée explicites. |
| Opérateur de plateforme | Déployer, superviser, sauvegarder et restaurer. | Accès métier exceptionnel, justifié et tracé. |

## 16. Architecture technique cible
Le dépôt actuel du portail de Kafountine utilise Astro. Le futur modèle municipal pourra associer Next.js, Payload CMS et PostgreSQL si l’équipe assure la maintenance. La décision dépend d’un prototype et d’un chiffrage. Toute reprise de l’existant fera l’objet d’un périmètre approuvé séparément.

### Déploiement proposé
Une base de code commune alimente une installation dédiée à chaque mairie. Chaque installation dispose de sa base, de son stockage, de ses secrets et de ses comptes. La supervision centrale conserve les configurations techniques et les indicateurs nécessaires. Elle reçoit uniquement les métadonnées autorisées.

| Composant | Responsabilité et frontière de confiance |
| --- | --- |
| Entrée web | Associer le domaine à la commune côté serveur. Filtrer les requêtes et mettre en cache uniquement les contenus publics. Isoler les origines et sessions administratives. |
| Portail et espace citoyen | Rendre les pages publiques, formulaires et tableaux de bord. Demander les données au serveur selon le profil actif. |
| CMS et back-office | Administrer les contenus, versions, référentiels et droits. Les interfaces métier appellent les mêmes règles serveur que les API. |
| Services métier | Contrôler les transitions, réservations, références, mandats, validations et remises. Valider les écritures liées en une seule opération de base de données. |
| Base et stockage | PostgreSQL pour les relations et contraintes. Stockage objet compatible S3 proposé avec espaces publics, privés et de quarantaine distincts. |
| Traitements différés | Notifications, analyse des fichiers, publications, rappels, exports et indicateurs. Compte de service à privilèges limités par tâche. |

### Décision d’architecture
Le prototype doit démontrer la publication bilingue, le refus de lecture entre deux communes, le dépôt mobile interrompu, la restauration isolée et la mise à jour réversible. Comparer coût d’hébergement, compétences, support et charge de maintenance avant de retenir la pile technique.

## 17. Modèle de données et relations
Les noms techniques identifient les collections logiques. L’équipe livrera les tables physiques, types, contraintes et migrations versionnées de chaque phase. Les données de pilotage central et les données municipales ont des propriétaires distincts.

| Domaine | Collections et relations structurantes |
| --- | --- |
| Plateforme | municipalities possède plusieurs domains, deployments et municipalityModules. Chaque couple commune et module est unique. plans décrit les options. supportTickets trace l’assistance. |
| Identités | users rejoint une commune via memberships. roleAssignments associe rôle, service et dates. rolePermissions définit action et portée. delegations, invitations et sessions sont révocables. |
| Institution | municipalTerms regroupe mandates et commissions. electedOfficials conserve l’identité publique. services relie agents, bureaux, directions et prestations. Conserver sessions du conseil, conventions et engagements par période. |
| Édition | pages, articles, events, alerts, announcements, faqs et menus réutilisent catégories, traductions, médias et blocs. contentReviews référence la version examinée. |
| Documents | documents possède plusieurs documentVersions. privateFiles conserve les objets privés. applicationFiles associe un fichier figé à une exigence du dossier. |
| Usagers | Une adhésion possède au plus un profil citizens. organizations et representationMandates lient organisations et représentants. Conserver vérifications, consentements et demandes de droits. |
| Guichet | procedures possède plusieurs procedureVersions. Chaque version référence formVersions, workflowVersions et requiredDocuments. applications fixe la version, le bénéficiaire et la réponse soumise. |
| Traitement | Une demande possède plusieurs affectations, demandes de complément, notes, décisions et événements. issuedDocuments et deliveries assurent la traçabilité des versions et remises. |

### Champs communs
Identifiant UUID, commune, dates de création et modification, auteurs, numéro de version et archivage. Utiliser des clés étrangères et des contraintes de rattachement. L’API refuse toute relation hors commune. Les événements d’audit sont ajoutés sans réécriture ordinaire.

## 18. Dictionnaire métier et intégrité
La couche métier applique les mêmes règles aux écrans, imports, API et traitements en arrière-plan. Chaque modification vérifie la version lue. En cas de conflit, l’agent recharge et compare avant de confirmer.

| Collection ou famille | Champs déterminants et contraintes |
| --- | --- |
| applications | reference, procedureVersion, applicant, organization, mandate, submission, service, assignedAgent, currentStep, status, dueAt, decisionReason. Référence unique par commune, type et année. |
| appointments | citizen, slot, subject, status, confirmedAt. Capacité contrôlée à la réservation. Conserver règles de disponibilité, exceptions et historique des reports. |
| reports et interventions | reporter, category, coordinates, publicLocation, photos, service, priority, status, duplicateOf. La position publique est validée indépendamment de la position précise. |
| complaints et messages | citizen, relatedResource, subject, status. Conversations, participants, pièces et lectures suivent les autorisations du dossier lié. |
| projects | sector, program, milestones, locations, plannedDates, approvedBudget, currency, progress, status. L’historique des mises à jour commande la vue publique. |
| Transparence | fiscalYears, budgets, budgetReports, deliberations, municipalActs, procurements, datasets. Exercice, version, période, montant agrégé, source et date d’approbation. |
| Vie communale | directoryEntries, categories, eventRegistrations, equipmentReservations, jobOffers, scholarships. Une fiche peut alimenter annuaire, carte et actualités. |
| Participation | consultations, ideas, ideaSupports, initiatives, diasporaProfiles, participatoryEditions, proposals, ballots, serviceRatings. Un soutien par citoyen et idée. Respecter les règles du scrutin. |
| Exploitation | tasks, approvalRequests, auditLogs, accessLogs, notifications, outboxEvents, exportJobs, metricSnapshots. Chaque événement à traiter possède un identifiant unique. |

Indexer par commune, état, service, échéance et date selon les requêtes mesurées. Stocker les instants en UTC, les afficher dans le fuseau de la mairie et conserver les dates civiles sans décalage. Les montants informatifs en FCFA sont des entiers avec source et période.

## 19. API, intégrations et qualité de service
Versionner les interfaces et publier leur contrat OpenAPI avec droits requis, exemples fictifs, formats, pagination, erreurs, limites et règles de reprise. Les chemins ci-dessous illustrent la convention proposée.

| Opération | Comportement vérifiable |
| --- | --- |
| GET /v1/procedures | La réponse publique contient uniquement les fiches publiées et les modes de service ouverts de la commune. |
| POST /v1/applications | Contrôler l’identité, la version et les pièces. Une clé d’idempotence liée au demandeur restitue le même dossier pour un envoi identique et refuse un contenu divergent. |
| POST /v1/applications/{id}/decisions | Vérifier pouvoir, étape et version. Enregistrer décision, historique et événement ensemble. Une décision concurrente obsolète reçoit une erreur de conflit. |
| POST /v1/appointments | Confirmer ou signaler l’indisponibilité. Retourner une référence unique. |
| GET /v1/documents/{id} | Vérifier le droit au moment de l’accès. Un refus ne révèle aucune donnée personnelle ni l’existence d’un dossier tiers. |

### Connecteurs et fiabilité
Activer courriel, SMS, WhatsApp, cartographie ou connecteurs administratifs par configuration validée. Vérifier l’origine et la fraîcheur des messages entrants. Dédupliquer les événements, limiter les reprises et mettre les échecs persistants en attente d’examen. Un échec d’envoi laisse le dossier disponible dans l’espace citoyen.

### Accessibilité et performance proposées
Viser WCAG 2.2 AA [R9]. Tester clavier, lecteur d’écran, focus, agrandissement, erreurs explicites, langue et alternative textuelle des cartes. À 360 pixels de large, vérifier la saisie, la photographie et la reprise sur connexion instable. Le français sert de langue par défaut. Une traduction manquante affiche la version disponible avec sa langue.

Sur un profil de charge à valider, proposer 100 utilisateurs simultanés durant 30 minutes, moins de 1 % d’erreurs serveur et 95 % des lectures simples sous 800 ms. Viser l’affichage du contenu principal sous 2,5 s au 75e centile sur le profil mobile convenu. Documenter le réseau, les appareils et les volumes du test.

## 20. Plan de développement en quatre phases
La préparation appartient à la phase 1. Les protections de base, l’exploitation et la restauration s’appliquent à chaque livraison. Chaque phase étend les contrôles aux nouvelles données et interfaces. La phase suivante commence après revue des écarts et validation des dépendances.

| Phase | Travaux et livrables | Condition de sortie |
| --- | --- | --- |
| 1. Socle institutionnel | Valider l’architecture et les risques. Livrer les six rubriques, comptes agents, rôles, CMS, médias, annuaires, catalogue, formulaires de contact, projets, budgets publiés, actes, marchés, accueil et recherche. | Publier et retirer un acte, isoler deux mairies, vérifier les formulaires et restaurer une instance. Former les éditeurs. |
| 2. Portail interactif | Ouvrir comptes citoyens, organisations, rendez-vous, signalements, réclamations, assistance, messagerie, abonnements, cartes, idées, consultations, initiatives, diaspora et indicateurs. | Révoquer un mandat, contrôler la dernière place, protéger une photo, suivre un signalement jusqu’au réexamen et vérifier les alertes. |
| 3. Guichet numérique | Déployer les procédures versionnées, preuves d’identité, formulaires, dossiers, justificatifs, circuits, décisions, délivrance, vérification et budget participatif sous conditions. | Traiter un dossier complet et un refus. Vérifier confidentialité, reprises, traçabilité et faire approuver séparément le vote avant ouverture. |
| 4. Industrialisation | Automatiser création de commune, configuration des offres, déploiements progressifs, supervision centrale, sauvegardes, versions, assistance et réversibilité. | Installer une deuxième commune vierge, démontrer l’isolation et revenir en arrière sur une seule installation. |

### Méthode de chiffrage
Pour chaque lot, estimer conception, développement, intégrations, sécurité, recette, formation et exploitation. Séparer coûts initiaux et récurrents. Chiffrer l’astreinte, le volume de fichiers, les communications, la supervision et les exercices de reprise. Le calendrier doit nommer les dépendances et le valideur de chaque jalon.

## 21. Plan de recette et décision d’ouverture
La recette utilise deux communes fictives, deux citoyens distincts, deux services, un agent, un valideur et un opérateur. Chaque cas consigne prérequis, version, résultat observé, preuve, responsable et date du nouvel essai après correction.

| Cas et phase | Mise en situation | Résultat exigé |
| --- | --- | --- |
| T01 – P1 | Un agent révoqué conserve une session ouverte. Un compte privilégié perd son facteur. | Accès interrompu. Récupération contrôlée, alerte et trace. S08 à S13. |
| T02 – P1 à P4 | Deux communes ont des références similaires. Vérifier recherche, API, cache, export et fichiers. | Zéro donnée croisée. Les opérations refusées sont tracées. S02 et S13. |
| T03 – P1 | Modifier un acte approuvé puis retirer sa publication. | La modification suit une nouvelle validation. Les liens et caches publics sont purgés. F07 et F11. |
| T04 – P1 à P4 | Restaurer en environnement isolé après indisponibilité simulée. | Données et droits cohérents, écarts mesurés, alerte reçue et procédures de secours utilisables. S25 à S27. |
| T05 – P2 | Deux réservations simultanées, puis expiration du mandat d’une organisation. | Une confirmation. Toute nouvelle action pour cette organisation est refusée. F14 et F15. |
| T06 – P2 | Signaler un incident avec photo et position précise. Publier une version modérée. | Aucun détail privé dans les fichiers publics. Réouverture et résolution tracées. F16. |
| T07 – P2 | Une alerte externe échoue puis le prestataire reprend. | L’usager retrouve la réponse dans sa messagerie, sans double envoi après reprise. F18. |
| T08 – P3 | Interrompre puis reprendre un dépôt mobile. Modifier la procédure pendant l’instruction. | Un dossier, une référence et la version initiale conservée. F20 à F23. |

### Contrôles communs à chaque livraison
Le dossier de preuve couvre aussi S14 à S17 et S20 à S24. Joindre la revue des accès réseau et des paramètres web, le rapport de charge, les résultats des contrôles de code et le procès-verbal de rotation d’un secret d’essai. Un contrôle absent est marqué « à vérifier » et empêche la clôture de la recette.

## 22. Réception, exploitation et réversibilité

| Cas et phase | Mise en situation | Résultat exigé |
| --- | --- | --- |
| T09 – P3 | Refuser une pièce, demander un complément puis révoquer le document délivré. | Versions préservées, lecture réservée au titulaire, vérification publique minimale actualisée. S18, S19 et F24. |
| T10 – P3 | Clore une édition et contrôler les participations. | Unicité et échéances respectées. Confidentialité vérifiée selon le règlement. F29. |
| T11 – P4 | Mettre à jour une mairie, désactiver un module puis restaurer la version précédente. | Aucun impact sur la seconde mairie. Accès désactivés et dossiers ouverts préservés. S24 et F36. |
| T12 – Toutes | Vérifier les menus, API, formulaires, données, dépendances et permissions de la version livrée. | Les deux exclusions du périmètre sont respectées. Les modules masqués sont également protégés côté serveur. |

### Objectifs d’exploitation à valider
Proposition de disponibilité mensuelle de 99,5 % sur les parcours essentiels, mesurée par sondes externes. Documenter les interruptions et les éventuelles fenêtres de maintenance convenues. Pour le public, viser une perte de données maximale de 24 h et une reprise sous 8 h. Pour les dossiers, viser 1 h et 4 h respectivement. Dimensionner la sauvegarde continue, les copies de fichiers et l’astreinte en conséquence.

### Procès-verbal de mise en service
Joindre version, commune, modules, résultats des cas applicables, rapport indépendant, restauration chronométrée, registre des risques et décisions juridiques. Une atteinte à la confidentialité, une restauration non démontrée ou un défaut critique ou élevé ouvert bloque la mise en service. Les autres réserves ont un responsable et une échéance.

### Sortie de service
Remettre à la commune un export structuré documenté, les fichiers autorisés, les relations et un manifeste de contrôle. Vérifier une réimportation et le transfert des accès au domaine. Révoquer les comptes du prestataire puis attester le sort des copies et archives selon les durées validées.

## 23. Dossier de livraison et références
Pour chaque version, le prestataire remet un dossier reproductible. Le responsable municipal vérifie qu’un agent formé et un exploitant habilité peuvent reprendre leurs missions à partir des éléments livrés.

| Lot documentaire | Livrables attendus |
| --- | --- |
| Produit et données | Maquettes adaptatives, parcours, arborescences, dictionnaire des champs, contraintes, schéma relationnel, règles de conservation et matrice des permissions. |
| Logiciel | Code source versionné, dépendances, licences, schéma physique, migrations, configuration sans secrets, contrats API et jeux d’essai fictifs. |
| Sécurité et reprise | Schéma des flux, registre des risques, contrôles ASVS, contre-vérifications, inventaire des accès, sauvegardes, plan d’incident et plan de reprise testés. |
| Adoption | Guides par rôle, formation pratique, assistance, modèle de procès-verbal, modalités de maintenance et procédure de réversibilité. |

### Références de conception
Les références suivantes orientent les contrôles. Les délais, seuils et objectifs de service chiffrés dans ce document sont des propositions propres au projet.

- [R1. OWASP, Application Security Verification Standard 5.0.0](https://asvs.owasp.org/)
- [R2. OWASP, contrôle des autorisations](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)
- [R3. NIST SP 800-63B-4, authentification et gestion des facteurs](https://pages.nist.gov/800-63-4/sp800-63b.html)
- [R4. OWASP, sécurité des fichiers téléversés](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html)
- [R5. NIST SP 800-218, développement sécurisé](https://csrc.nist.gov/pubs/sp/800/218/final)
- [R6. Sénégal, loi n° 2008-12 sur les données personnelles, notamment articles 20 et 21](https://www.vie-publique.sn/docs/b1d86a17-d452-4546-a8a4-3fff87c1b05a/loi-protection-donnees-a-caractere-personnel.pdf)
- [R7. NIST SP 800-61 révision 3, réponse aux incidents](https://csrc.nist.gov/pubs/sp/800/61/r3/final)
- [R8. ANSSI, sauvegarde des systèmes d’information](https://messervices.cyber.gouv.fr/documents-guides/anssi_essentiels_sauvegarde-si_v1.1.pdf)
- [R9. W3C, règles pour l’accessibilité des contenus web 2.2](https://www.w3.org/TR/WCAG22/)
