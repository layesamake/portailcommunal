import type { PortalMarket, PortalMarketFile } from './content';

/** Natures de publication d'un marché public (mêmes valeurs que le champ ACF « nature »). */
export const MARKET_NATURES: Record<string, string> = {
  avis_appel: 'Avis d’appel à concurrence',
  consultation: 'Avis / dossier de consultation',
  rectificatif: 'Avis rectificatif',
  attribution_provisoire: 'Attribution provisoire',
  attribution_definitive: 'Attribution définitive',
  resultat_cloture: 'Résultat / clôture',
  autre: 'Autre publication',
};

function parseParts(value?: string): number[] | null {
  const match = value?.match(/^(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{2}):(\d{2}))?/);
  if (!match) return null;
  return match.slice(1).map((part) => Number(part ?? 0));
}

/** « 15 janvier 2027 » depuis une date Y-m-d (ou Y-m-d H:i:s). */
export function formatMarketDate(value?: string): string {
  const parts = parseParts(value);
  if (!parts) return '';
  const [year, month, day] = parts;
  return new Intl.DateTimeFormat('fr-FR', { dateStyle: 'long' }).format(new Date(year, month - 1, day));
}

/** « 15 janvier 2027 à 12 h 00 » depuis Y-m-d H:i:s. */
export function formatMarketDateTime(value?: string): string {
  const parts = parseParts(value);
  if (!parts) return '';
  const [, , , hour, minute] = parts;
  const date = formatMarketDate(value);
  return hour || minute ? `${date} à ${String(hour).padStart(2, '0')} h ${String(minute).padStart(2, '0')}` : date;
}

/** Date affichée : date de publication saisie, sinon date WordPress. */
export function marketDisplayDate(market: PortalMarket): string {
  return formatMarketDate(market.marche?.date_publication) || formatMarketDate(market.date) || 'Date non renseignée';
}

/** Vrai si la date limite de dépôt est passée (heure locale de Kafountine, UTC+0). */
export function isMarketDeadlinePassed(market: PortalMarket, now = new Date()): boolean {
  const parts = parseParts(market.marche?.date_limite);
  if (!parts) return false;
  const [year, month, day, hour, minute] = parts;
  return Date.UTC(year, month - 1, day, hour, minute) < now.getTime();
}

export function marketNatureValues(market: PortalMarket): string[] {
  return (market.marche?.natures ?? []).map((nature) => nature.value);
}

export function marketNatureLabels(market: PortalMarket): string[] {
  return (market.marche?.natures ?? []).map((nature) =>
    nature.value === 'autre' && market.marche?.autre_precision ? market.marche.autre_precision : nature.label,
  );
}

export interface MarketDownload {
  label: string;
  file: PortalMarketFile;
}

/** Pièces PDF à télécharger, sans doublon : dossier de consultation puis pièces de chaque nature. */
export function marketDownloads(market: PortalMarket): MarketDownload[] {
  const downloads: MarketDownload[] = [];
  const seen = new Set<number>();
  const add = (label: string, file: PortalMarketFile | null | undefined) => {
    if (!file?.url || seen.has(file.id)) return;
    seen.add(file.id);
    downloads.push({ label, file });
  };
  add('Dossier de consultation', market.marche?.dossier);
  for (const nature of market.marche?.natures ?? []) add(nature.label, nature.piece);
  return downloads;
}

export function formatFileSize(bytes: number): string {
  if (!bytes) return '';
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} Ko`;
  return `${(bytes / (1024 * 1024)).toFixed(1).replace('.', ',')} Mo`;
}
