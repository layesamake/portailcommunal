import sanitizeHtml from 'sanitize-html';

export interface PortalQuickAction {
  label: string;
  description: string;
  href: string;
  icon: string;
}

export interface PortalService {
  id: number;
  slug: string;
  title: { rendered: string };
  content: { rendered: string; protected: boolean };
  excerpt: { rendered: string; protected: boolean };
  link: string;
  parent: number;
  menu_order: number;
  /** Champs du formulaire Service municipal v2 (snippet « Service municipal v2 »). */
  service?: {
    utilite: string;
    documents: string[];
  };
}

/** Présentation d'un service : champ 03 du formulaire v2, sinon l'ancien extrait ou contenu. */
export function serviceUtilite(service: PortalService): string {
  const utilite = service.service?.utilite?.trim();
  if (utilite) return utilite;
  const legacy = stripHtml(service.excerpt?.rendered || '') || stripHtml(service.content?.rendered || '');
  return legacy
    .replace(/&#(\d+);/g, (_, code) => String.fromCodePoint(Number(code)))
    .replace(/&#x([0-9a-f]+);/gi, (_, code) => String.fromCodePoint(parseInt(code, 16)))
    .replace(/&nbsp;/g, ' ')
    .replace(/&rsquo;/g, '’')
    .replace(/&quot;/g, '"')
    .replace(/&amp;/g, '&');
}

export interface PortalPerson {
  id: number;
  slug: string;
  title: { rendered: string };
  excerpt: { rendered: string; protected: boolean };
  content: { rendered: string; protected: boolean };
}

export interface PortalCommission {
  id: number;
  slug: string;
  title: { rendered: string };
  content: { rendered: string; protected: boolean };
  excerpt: { rendered: string; protected: boolean };
}

export interface PortalSessionDocument {
  categorie?: 'Délibération' | 'Compte rendu' | 'Convocation' | 'Autre' | string;
  nom?: string;
  numero?: string;
  fichier?: { url?: string } | string | false | null;
}

export interface PortalSession {
  id: number;
  date: string;
  slug: string;
  title: { rendered: string };
  content: { rendered: string; protected: boolean };
  excerpt: { rendered: string; protected: boolean };
  acf?: {
    type_session?: string;
    date_session?: string;
    heure_session?: string;
    lieu_session?: string;
    ordre_du_jour?: string;
    statut_session?: string;
    documents_session?: PortalSessionDocument[] | false;
  };
}

export function sessionDate(session: PortalSession): string {
  const raw = session.acf?.date_session;
  return raw && /^\d{8}$/.test(raw) ? `${raw.slice(0, 4)}-${raw.slice(4, 6)}-${raw.slice(6, 8)}` : raw || session.date.slice(0, 10);
}

export function sessionDocuments(session: PortalSession) {
  const docs = Array.isArray(session.acf?.documents_session) ? session.acf.documents_session : [];
  return docs
    .map((doc) => ({ ...doc, url: typeof doc.fichier === 'string' ? doc.fichier : doc.fichier ? doc.fichier.url : undefined }))
    .filter((doc) => doc.url);
}

export interface PortalProject {
  id: number;
  slug: string;
  title: { rendered: string };
  content: { rendered: string; protected: boolean };
  excerpt: { rendered: string; protected: boolean };
  ck_zone?: number[];
  ck_theme?: number[];
  acf?: {
    statut_projet?: 'À faire' | 'En cours' | 'Terminé' | string;
    priorite_urgente?: boolean;
    date_demarrage?: string;
    date_fin?: string;
    financement?: string;
    budget_total?: number | string | null;
    maitre_ouvrage?: string;
    etapes_avancement?: string;
    objectifs?: string;
    document_reference?: { url?: string; title?: string; filename?: string } | string | false | null;
    reference_document?: string;
    villages?: { id: number; name: string; slug: string }[];
    thematiques?: { id: number; name: string; slug: string }[];
  } | unknown[];
}

export interface PortalProjectDetails {
  statut?: string;
  urgent: boolean;
  demarrage?: string;
  fin?: string;
  financement?: string;
  budget?: string;
  maitreOuvrage?: string;
  etapes?: string;
  objectifs?: string;
  reference?: string;
  thematiques: string[];
  document?: { url: string; label: string };
}

export function projectDetails(project: PortalProject): PortalProjectDetails {
  const acf = Array.isArray(project.acf) ? {} : project.acf ?? {};
  const budget = acf.budget_total === '' || acf.budget_total == null ? undefined : Number(acf.budget_total);
  const doc = acf.document_reference;
  const url = typeof doc === 'string' ? doc : doc ? doc.url : undefined;
  return {
    statut: acf.statut_projet || undefined,
    urgent: Boolean(acf.priorite_urgente),
    demarrage: acf.date_demarrage || undefined,
    fin: acf.date_fin || undefined,
    financement: acf.financement || undefined,
    budget: budget !== undefined && Number.isFinite(budget) ? `${new Intl.NumberFormat('fr-FR').format(budget)} FCFA` : undefined,
    maitreOuvrage: acf.maitre_ouvrage || undefined,
    etapes: acf.etapes_avancement || undefined,
    objectifs: acf.objectifs || undefined,
    reference: acf.reference_document || undefined,
    thematiques: Array.isArray(acf.thematiques) ? acf.thematiques.map((theme) => theme.name) : [],
    document: url ? { url, label: (typeof doc === 'object' && doc && (doc.title || doc.filename)) || 'Document de référence' } : undefined,
  };
}

export interface PortalMarket {
  id: number;
  date: string;
  slug: string;
  title: { rendered: string };
  content: { rendered: string; protected: boolean };
  excerpt: { rendered: string; protected: boolean };
  link: string;
  ck_zone?: number[];
  marche?: PortalMarketFields;
}

export interface PortalMarketFile {
  id: number;
  url: string;
  title: string;
  filename: string;
  filesize: number;
}

export interface PortalMarketFields {
  reference: string;
  objet: string;
  service: { id: number; title: string; slug: string } | null;
  natures: { value: string; label: string; piece: PortalMarketFile | null }[];
  autre_precision: string;
  date_limite: string;
  montant: string;
  lieu_depot: string;
  dossier: PortalMarketFile | null;
  resultat: string;
  date_publication: string;
  reference_source: string;
  precision_zone: string;
  villages: { id: number; name: string; slug: string }[];
  thematiques: { id: number; name: string; slug: string }[];
}

export interface PortalEventTerm {
  id: number;
  name: string;
  slug: string;
}

/** Champs du formulaire « Événement institutionnel » (snippet CMS « Événement institutionnel v2 », clé REST `evenement`). */
export interface PortalEventFields {
  /** Heure locale de Kafountine (UTC), format `Y-m-d H:i:s`. */
  date_debut?: string;
  date_fin?: string;
  lieu?: string;
  description?: string;
  infos_pratiques?: string;
  organisateur?: string;
  contact_public?: string;
  type?: PortalEventTerm | null;
  villages?: PortalEventTerm[];
  thematiques?: PortalEventTerm[];
  image?: { id: number; url: string; width: number; height: number; alt: string } | null;
}

export interface PortalEvent {
  id: number;
  slug: string;
  date: string;
  title: { rendered: string };
  content: { rendered: string; protected: boolean };
  excerpt: { rendered: string; protected: boolean };
  ck_zone?: number[];
  ck_categorie_evenement?: number[];
  evenement?: PortalEventFields;
}

export type AlertPriority = 'information' | 'important' | 'urgent';

export interface PortalAlertTerm {
  id: number;
  name: string;
  slug: string;
}

/** Champs du formulaire « Alerte municipale » (snippet CMS n°11, clé REST `alerte`). */
export interface PortalAlertFields {
  priorite?: AlertPriority | string;
  statut?: 'en_cours' | 'levee' | string;
  consignes?: string;
  /** Heure locale de Kafountine (UTC), format `Y-m-d H:i:s`. */
  date_debut?: string;
  date_fin?: string;
  source?: string;
  service_emetteur?: string;
  precision_zone?: string;
  villages?: PortalAlertTerm[];
  thematiques?: PortalAlertTerm[];
}

export interface PortalAlert {
  id: number;
  slug: string;
  date: string;
  title: { rendered: string };
  content: { rendered: string; protected: boolean };
  excerpt: { rendered: string; protected: boolean };
  ck_zone?: number[];
  ck_theme?: number[];
  alerte?: PortalAlertFields;
}

export interface PortalActualite {
  id: number;
  slug: string;
  date: string;
  modified?: string;
  title: { rendered: string };
  content: { rendered: string; protected: boolean };
  excerpt: { rendered: string; protected: boolean };
  link: string;
  featured_media?: number;
  acf?: {
    resume?: string;
    image_principale?: { url?: string; alt?: string } | string | number | null;
    date_actualite?: string;
    auteur_service?: string;
    lieu?: string;
    source_externe?: string;
    video_url?: string;
    galerie_images?: Array<{ url?: string; alt?: string } | string | number>;
    a_la_une?: boolean | string;
    date_expiration?: string;
  };
}

export interface PortalDemarche {
  id: number;
  slug: string;
  title: { rendered: string };
  content: { rendered: string; protected: boolean };
  excerpt: { rendered: string; protected: boolean };
  ck_famille_demarche?: number[];
  demarche?: PortalDemarcheFields;
}

export interface PortalDemarcheOption {
  value: string;
  label: string;
}

/** Champs du formulaire « Démarche administrative v2 » (objet REST `demarche`). */
export interface PortalDemarcheFields {
  prestation: { id: number; name: string; slug: string } | null;
  service: { id: number; title: string; slug: string } | null;
  beneficiaires_conditions: string;
  pieces_statut: PortalDemarcheOption | null;
  pieces: string[];
  mode_depot: PortalDemarcheOption | null;
  modalites_depot: string;
  cout_type: PortalDemarcheOption | null;
  cout_montant: number | null;
  cout_bareme: string;
  delai_type: PortalDemarcheOption | null;
  delai_valeur: string;
  delai_precision: string;
  remise: PortalDemarcheOption[];
}

export interface PortalDocument {
  id: number;
  date: string;
  slug: string;
  title: { rendered: string };
  content: { rendered: string; protected: boolean };
  excerpt: { rendered: string; protected: boolean };
  link: string;
  ck_zone?: number[];
  ck_type_document?: number[];
}

export interface PortalTerm {
  id: number;
  count: number;
  name: string;
  slug: string;
  taxonomy: string;
}


export interface PortalZone {
  id: number;
  count: number;
  name: string;
  slug: string;
  taxonomy: string;
}

export interface PortalSettings {
  denomination: string;
  presentation: string;
  region: string;
  departement: string;
  arrondissement: string;
  address: string;
  telephone: string;
  email: string;
  facebook: string;
  hours: Array<{ day: string; value: string }>;
  quickActions: PortalQuickAction[];
}

const fallbackSettings: PortalSettings = {
  denomination: 'Commune de Kafountine',
  presentation:
    'Le portail officiel de la commune : services municipaux, conseil communal, projets et informations utiles.',
  region: 'Ziguinchor',
  departement: 'Bignona',
  arrondissement: 'Diouloulou',
  address: 'Mairie de Kafountine, Sénégal',
  telephone: 'Coordonnées à confirmer',
  email: 'Adresse e-mail à confirmer',
  facebook: 'https://www.facebook.com/profile.php?id=61597129237995',
  hours: [
    { day: 'Lundi — vendredi', value: '08:00 — 17:00' },
    { day: 'Samedi — dimanche', value: 'Fermé' },
  ],
  quickActions: [
    {
      label: 'Démarches administratives',
      description: 'Trouvez les pièces, étapes et contacts utiles.',
      href: '/services/',
      icon: '01',
    },
    {
      label: 'Conseil municipal',
      description: 'Élus, commissions, sessions et décisions.',
      href: '/conseil/',
      icon: '02',
    },
    {
      label: 'Documents publics',
      description: 'Accédez aux actes et ressources publiés.',
      href: '/transparence/documents/',
      icon: '03',
    },
  ],
};

export function getCmsUrl(): string {
  return import.meta.env.CMS_URL || 'https://cms.communekafountine.com';
}

async function fetchCmsJson<T>(path: string): Promise<T | null> {
  for (let attempt = 1; attempt <= 3; attempt += 1) {
    try {
      const url = new URL(`${getCmsUrl()}${path}`);
      url.searchParams.set('_portal_fetch', `${Date.now()}-${attempt}`);
      const response = await fetch(url, {
        headers: { accept: 'application/json', 'cache-control': 'no-cache' },
        signal: AbortSignal.timeout(12_000),
      });
      if (!response.ok) return null;
      const data: unknown = await response.json();
      return sanitizeCmsData(data) as T;
    } catch {
      if (attempt === 3) return null;
    }
  }

  return null;
}

// Le contenu historique du CMS est utilisé dans plusieurs champs HTML.
function sanitizeCmsData(value: unknown): unknown {
  if (typeof value === 'string') {
    if (!value.includes('<')) return value;
    return sanitizeHtml(value, {
      allowedTags: ['p', 'br', 'strong', 'em', 'b', 'i', 'u', 's', 'ul', 'ol', 'li',
        'h2', 'h3', 'h4', 'h5', 'blockquote', 'a', 'img', 'figure', 'figcaption',
        'table', 'thead', 'tbody', 'tr', 'th', 'td', 'hr', 'span', 'div', 'pre', 'code'],
      allowedAttributes: { a: ['href', 'title'], img: ['src', 'alt', 'width', 'height'],
        th: ['scope', 'colspan', 'rowspan'], td: ['colspan', 'rowspan'] },
      allowedSchemes: ['https', 'http', 'mailto', 'tel'],
      allowProtocolRelative: false,
    });
  }
  if (Array.isArray(value)) return value.map(sanitizeCmsData);
  if (value && typeof value === 'object') {
    return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, sanitizeCmsData(item)]));
  }
  return value;
}

interface PortalSettingsResponse {
  denomination?: string;
  presentation?: string;
  region?: string;
  departement?: string;
  arrondissement?: string;
  address?: string;
  telephone?: string;
  email?: string;
  facebook?: string;
  hours?: Array<{ day?: string; value?: string }>;
}

export async function getPortalSettings(): Promise<PortalSettings> {
  const remote = await fetchCmsJson<PortalSettingsResponse>('/wp-json/ck/v1/portal-settings');
  if (!remote) return fallbackSettings;

  const hours = Array.isArray(remote.hours)
    ? remote.hours
        .filter((entry) => entry?.day && entry?.value)
        .map((entry) => ({ day: entry.day as string, value: entry.value as string }))
    : [];

  return {
    ...fallbackSettings,
    denomination: remote.denomination?.trim() || fallbackSettings.denomination,
    presentation: remote.presentation?.trim() || fallbackSettings.presentation,
    region: remote.region?.trim() || fallbackSettings.region,
    departement: remote.departement?.trim() || fallbackSettings.departement,
    arrondissement: remote.arrondissement?.trim() || fallbackSettings.arrondissement,
    address: remote.address?.trim() || fallbackSettings.address,
    telephone: remote.telephone?.trim() || fallbackSettings.telephone,
    email: remote.email?.trim() || fallbackSettings.email,
    facebook: remote.facebook?.trim() || fallbackSettings.facebook,
    hours: hours.length > 0 ? hours : fallbackSettings.hours,
  };
}

export async function getPortalServices(): Promise<PortalService[]> {
  const services = await fetchCmsJson<PortalService[]>('/wp-json/wp/v2/ck_service?per_page=100&orderby=menu_order&order=asc');
  return Array.isArray(services) ? services : [];
}

export async function getPortalAgents(): Promise<PortalPerson[]> {
  const agents = await fetchCmsJson<PortalPerson[]>('/wp-json/wp/v2/ck_agent?per_page=100&orderby=title&order=asc');
  return Array.isArray(agents) ? agents : [];
}

export async function getPortalCouncilMembers(): Promise<PortalPerson[]> {
  const members = await fetchCmsJson<PortalPerson[]>('/wp-json/wp/v2/ck_elu?per_page=100&orderby=title&order=asc');
  return Array.isArray(members) ? members : [];
}

export async function getPortalCommissions(): Promise<PortalCommission[]> {
  const commissions = await fetchCmsJson<PortalCommission[]>('/wp-json/wp/v2/ck_commission?per_page=100&orderby=title&order=asc');
  return Array.isArray(commissions) ? commissions : [];
}

export async function getPortalSessions(): Promise<PortalSession[]> {
  const sessions = await fetchCmsJson<PortalSession[]>('/wp-json/wp/v2/ck_session?per_page=100&orderby=date&order=desc');
  return Array.isArray(sessions) ? sessions : [];
}

export async function getPortalProjects(): Promise<PortalProject[]> {
  const projects = await fetchCmsJson<PortalProject[]>('/wp-json/wp/v2/ck_projet?per_page=100&orderby=date&order=desc');
  return Array.isArray(projects) ? projects : [];
}

export async function getPortalMarkets(): Promise<PortalMarket[]> {
  const markets = await fetchCmsJson<PortalMarket[]>('/wp-json/wp/v2/ck_marche?per_page=100&orderby=date&order=desc');
  return Array.isArray(markets) ? markets : [];
}

export async function getPortalEvents(): Promise<PortalEvent[]> {
  const events = await fetchCmsJson<PortalEvent[]>('/wp-json/wp/v2/ck_evenement?per_page=100&orderby=date&order=asc');
  if (!Array.isArray(events)) return [];
  // Ordre chronologique selon la date de début saisie (à défaut, la date de publication).
  const start = (event: PortalEvent) => parseAlertDate(event.evenement?.date_debut)?.getTime() ?? Date.parse(event.date);
  return [...events].sort((a, b) => start(a) - start(b));
}

/** Convertit une date ACF `Y-m-d H:i:s` (heure de Kafountine = UTC) en Date. */
export function parseAlertDate(value?: string): Date | null {
  if (!value) return null;
  const date = new Date(`${value.trim().replace(' ', 'T')}Z`);
  return Number.isNaN(date.getTime()) ? null : date;
}

const ALERT_PRIORITY_RANK: Record<string, number> = { urgent: 0, important: 1, information: 2 };

/** Une alerte est active tant qu’elle n’est pas « Levée » et que sa date de fin n’est pas passée. */
export function isAlertActive(alert: PortalAlert, now = new Date()): boolean {
  if (alert.alerte?.statut === 'levee') return false;
  const end = parseAlertDate(alert.alerte?.date_fin);
  return !end || end.getTime() > now.getTime();
}

export async function getPortalAlerts(options: { includeInactive?: boolean } = {}): Promise<PortalAlert[]> {
  const alerts = await fetchCmsJson<PortalAlert[]>('/wp-json/wp/v2/ck_alerte?per_page=100&orderby=date&order=desc');
  if (!Array.isArray(alerts)) return [];
  const list = options.includeInactive ? alerts : alerts.filter((alert) => isAlertActive(alert));
  // Les alertes urgentes d’abord, puis les plus récentes.
  return list
    .map((alert, index) => ({ alert, index }))
    .sort((a, b) => (ALERT_PRIORITY_RANK[a.alert.alerte?.priorite ?? ''] ?? 2) - (ALERT_PRIORITY_RANK[b.alert.alerte?.priorite ?? ''] ?? 2) || a.index - b.index)
    .map(({ alert }) => alert);
}

export async function getPortalActualites(options: { showExpiredFallback?: boolean } = {}): Promise<PortalActualite[]> {
  const actualites = await fetchCmsJson<PortalActualite[]>('/wp-json/wp/v2/actualites?per_page=12&orderby=date&order=desc');
  if (!Array.isArray(actualites)) return [];

  const now = Date.now();
  const isFeatured = (value: boolean | string | undefined): boolean =>
    value === true || value === '1' || value === 'true' || value === 'oui' || value === 'yes';

  const sorted = actualites
    .sort((a, b) => Number(isFeatured(b.acf?.a_la_une)) - Number(isFeatured(a.acf?.a_la_une)));
  const active = sorted
    .filter((actualite) => {
      const expiration = actualite.acf?.date_expiration;
      return !expiration || Number.isNaN(Date.parse(expiration)) || Date.parse(expiration) >= now;
    });

  // L’accueil doit rester informatif si toutes les actualités ont dépassé leur date
  // d’expiration. Les pages d’archives continuent, elles, à respecter ce filtre.
  return active.length > 0 || !options.showExpiredFallback ? active : sorted;
}

export async function getPortalDemarches(): Promise<PortalDemarche[]> {
  const demarches = await fetchCmsJson<PortalDemarche[]>('/wp-json/wp/v2/ck_demarche?per_page=100&orderby=title&order=asc');
  return Array.isArray(demarches) ? demarches : [];
}

export async function getPortalDemarcheFamilies(): Promise<PortalTerm[]> {
  const families = await fetchCmsJson<PortalTerm[]>('/wp-json/wp/v2/ck_famille_demarche?per_page=100&orderby=name&order=asc');
  return Array.isArray(families) ? families : [];
}

export async function getPortalDocuments(): Promise<PortalDocument[]> {
  const documents = await fetchCmsJson<PortalDocument[]>('/wp-json/wp/v2/ck_document?per_page=100&orderby=date&order=desc');
  return Array.isArray(documents) ? documents : [];
}

export async function getPortalDocumentTypes(): Promise<PortalTerm[]> {
  const types = await fetchCmsJson<PortalTerm[]>('/wp-json/wp/v2/ck_type_document?per_page=100&orderby=name&order=asc');
  return Array.isArray(types) ? types : [];
}

export async function getPortalZones(): Promise<PortalZone[]> {
  const zones = await fetchCmsJson<PortalZone[]>('/wp-json/wp/v2/ck_zone?per_page=100&orderby=name&order=asc');
  return Array.isArray(zones) ? zones : [];
}

export interface PortalSearchEntry {
  title: string;
  excerpt: string;
  type: string;
  href: string;
}

export function stripHtml(value: string): string {
  return value.replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim();
}

function searchText(value: { rendered: string }): string {
  return stripHtml(value.rendered || '');
}

export async function getPortalSearchEntries(): Promise<PortalSearchEntry[]> {
  const [services, agents, members, commissions, sessions, zones, projects, markets, demarches, events, alerts, documents] = await Promise.all([
    getPortalServices(),
    getPortalAgents(),
    getPortalCouncilMembers(),
    getPortalCommissions(),
    getPortalSessions(),
    getPortalZones(),
    getPortalProjects(),
    getPortalMarkets(),
    getPortalDemarches(),
    getPortalEvents(),
    getPortalAlerts(),
    getPortalDocuments(),
  ]);

  return [
    ...services.map((service) => ({
      title: searchText(service.title),
      excerpt: [serviceUtilite(service), ...(service.service?.documents ?? [])].filter(Boolean).join(' · '),
      type: 'Service municipal',
      href: `/services/${service.slug}/`,
    })),
    ...agents.map((agent) => ({
      title: searchText(agent.title),
      excerpt: searchText(agent.excerpt) || searchText(agent.content),
      type: 'Agent municipal',
      href: `/mairie/agents/${agent.slug}/`,
    })),
    ...members.map((member) => ({
      title: searchText(member.title),
      excerpt: searchText(member.excerpt) || searchText(member.content),
      type: 'Élu municipal',
      href: `/conseil/elus/${member.slug}/`,
    })),
    ...commissions.map((commission) => ({
      title: searchText(commission.title),
      excerpt: searchText(commission.excerpt) || searchText(commission.content),
      type: 'Commission municipale',
      href: `/conseil/commissions/${commission.slug}/`,
    })),
    ...sessions.map((session) => ({
      title: searchText(session.title),
      excerpt: searchText(session.excerpt) || searchText(session.content),
      type: 'Session du conseil municipal',
      href: `/conseil/sessions/${session.slug}/`,
    })),
    ...zones.map((zone) => ({
      title: zone.name,
      excerpt: `${zone.count} contenus territoriaux associés`,
      type: 'Village ou zone',
      href: '/villages/',
    })),
    ...projects.map((project) => ({
      title: searchText(project.title),
      excerpt: searchText(project.excerpt) || searchText(project.content),
      type: 'Projet municipal',
      href: `/projets/${project.slug}/`,
    })),
    ...markets.map((market) => ({
      title: searchText(market.title),
      excerpt: searchText(market.excerpt) || searchText(market.content) || [market.marche?.reference, searchText({ rendered: market.marche?.objet ?? '' })].filter(Boolean).join(' · ').slice(0, 220),
      type: 'Marché public',
      href: `/transparence/marches/${market.slug}/`,
    })),
    ...demarches.map((demarche) => ({
      title: searchText(demarche.title),
      excerpt: searchText(demarche.excerpt) || searchText(demarche.content),
      type: 'Démarche administrative',
      href: `/demarches/${demarche.slug}/`,
    })),
    ...events.map((event) => ({
      title: searchText(event.title),
      excerpt: searchText(event.excerpt) || stripHtml(event.evenement?.description ?? '').slice(0, 220) || searchText(event.content),
      type: 'Événement communal',
      href: `/agenda/${event.slug}/`,
    })),
    ...alerts.map((alert) => ({
      title: searchText(alert.title),
      excerpt: searchText(alert.excerpt) || searchText(alert.content) || (alert.alerte?.consignes ?? '').slice(0, 220),
      type: 'Alerte communale',
      href: '/participer/',
    })),
    ...documents.map((document) => ({
      title: searchText(document.title),
      excerpt: searchText(document.excerpt) || searchText(document.content),
      type: 'Document public',
      href: '/transparence/documents/',
    })),
  ].filter((entry) => entry.title.length > 0);
}
