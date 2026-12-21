import type { PortalDemarche } from './content';

const fcfa = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 0 });

/** Coût lisible : « Gratuit », « 500 FCFA », « Tarif variable », « À vérifier auprès de la mairie ». */
export function demarcheCout(demarche: PortalDemarche): string {
  const f = demarche.demarche;
  switch (f?.cout_type?.value) {
    case 'gratuit':
      return 'Gratuit';
    case 'fixe':
      return f.cout_montant !== null ? `${fcfa.format(f.cout_montant).replace(/ | /g, ' ')} FCFA` : 'Montant fixe';
    case 'variable':
      return 'Tarif variable';
    case 'a_verifier':
      return 'À vérifier auprès de la mairie';
    default:
      return '';
  }
}

/** Délai lisible. */
export function demarcheDelai(demarche: PortalDemarche): string {
  const f = demarche.demarche;
  switch (f?.delai_type?.value) {
    case 'connu':
      return f.delai_valeur || 'Délai annoncé par le service';
    case 'variable':
      return f.delai_precision ? `Variable (${f.delai_precision})` : 'Délai variable';
    case 'immediat':
      return 'Délivrance immédiate';
    default:
      return '';
  }
}

/** Mode de dépôt court, pour les cartes. */
export function demarcheDepotCourt(demarche: PortalDemarche): string {
  switch (demarche.demarche?.mode_depot?.value) {
    case 'physique':
      return 'Dépôt au guichet';
    case 'mixte':
      return 'En ligne + guichet';
    case 'en_ligne':
      return '100 % en ligne';
    default:
      return '';
  }
}

/** Démarches liées à un service municipal (lien inverse service → démarches). */
export function demarchesDuService(demarches: PortalDemarche[], serviceId: number): PortalDemarche[] {
  return demarches.filter((demarche) => demarche.demarche?.service?.id === serviceId);
}
