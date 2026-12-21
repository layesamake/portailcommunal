import snapshot from '../data/municipal-publications.json';

export const municipalSections = {
  mairie: 'La mairie',
  services: 'Démarches et services',
  projets: 'Projets et réalisations',
  transparence: 'Transparence',
  'vie-communale': 'Vie communale',
  participation: 'Participation citoyenne',
} as const;
export type MunicipalSection = keyof typeof municipalSections;
export interface MunicipalPublication {
  section: MunicipalSection;
  slug: string;
  title: string;
  summary: string;
  body: string;
  published_at: string;
}
export const municipalPublications = snapshot as MunicipalPublication[];
