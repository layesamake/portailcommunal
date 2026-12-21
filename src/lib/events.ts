import { parseAlertDate, type PortalEvent } from './content';

/** Les heures saisies dans le CMS sont celles de Kafountine (UTC+0). */
const dateFmt = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'long', timeZone: 'UTC' });
const timeFmt = new Intl.DateTimeFormat('fr-FR', { hour: '2-digit', minute: '2-digit', timeZone: 'UTC' });
const dayFmt = new Intl.DateTimeFormat('fr-FR', { day: '2-digit', timeZone: 'UTC' });
const monthFmt = new Intl.DateTimeFormat('fr-FR', { month: 'short', timeZone: 'UTC' });

const hour = (date: Date) => timeFmt.format(date).replace(':', ' h ');

/** Début de l'événement : date saisie, à défaut date de publication. */
export function eventStart(event: PortalEvent): Date {
  return parseAlertDate(event.evenement?.date_debut) ?? new Date(event.date);
}

export function eventEnd(event: PortalEvent): Date | null {
  return parseAlertDate(event.evenement?.date_fin);
}

/** « 12 janvier 2027 à 09 h 00 » si l'heure est connue. */
export function formatEventStart(event: PortalEvent): string {
  const start = parseAlertDate(event.evenement?.date_debut);
  return start ? `${dateFmt.format(start)} à ${hour(start)}` : dateFmt.format(new Date(event.date));
}

/** « Le 12 janvier 2027, de 09 h 00 à 13 h 00 » ou « Du … au … ». */
export function formatEventPeriod(event: PortalEvent): string {
  const start = parseAlertDate(event.evenement?.date_debut);
  const end = eventEnd(event);
  if (!start) return formatEventStart(event);
  if (!end) return `Le ${dateFmt.format(start)} à ${hour(start)}`;
  if (dateFmt.format(start) === dateFmt.format(end)) return `Le ${dateFmt.format(start)}, de ${hour(start)} à ${hour(end)}`;
  return `Du ${dateFmt.format(start)} à ${hour(start)} au ${dateFmt.format(end)} à ${hour(end)}`;
}

export function eventDay(event: PortalEvent): string {
  return dayFmt.format(eventStart(event));
}

export function eventMonth(event: PortalEvent): string {
  return monthFmt.format(eventStart(event)).replace('.', '');
}

/** Vrai tant que l'événement n'est pas terminé (fin, à défaut début + 1 jour). */
export function isEventUpcoming(event: PortalEvent, now = Date.now()): boolean {
  const end = eventEnd(event)?.getTime() ?? eventStart(event).getTime() + 86_400_000;
  return end >= now;
}

/** Fin de l'événement en ISO, pour masquer côté navigateur les événements passés. */
export function eventEndIso(event: PortalEvent): string {
  return new Date(eventEnd(event)?.getTime() ?? eventStart(event).getTime() + 86_400_000).toISOString();
}
