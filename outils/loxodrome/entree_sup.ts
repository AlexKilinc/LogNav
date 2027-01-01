/* Ce que LogNavAK reprend de Loxodrome pour les zones des SUP AIP :
   lecture du releve fr-supaip (loadSupAip), et etat d'activite d'une zone
   a un instant donne (resolveActivity). La construction des regles d'une
   zone reprend supaipVolumes / zoneStanding (src/lib/nav/alertVolumes.ts),
   sans le reste de ce module, qui tire l'etat de l'application. */
import {
	loadSupAip, zoneSchedule, supZoneSun, supDays, validityEmpty,
	type SupAip, type SupAipZone,
} from '$lib/data/supaip';

import { resolveActivity, nextChange, type ActivityRule, type ZoneActivity } from '$lib/data/activity';
import { dayCloseMs, dayOpenMs } from '$lib/data/civilDays';

const DAY_MS = 86_400_000;
function dayStartMs(iso: string): number | null {
	const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
	if (!m) return null;
	return Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
}

export async function lireSup(raw: unknown): Promise<SupAip[]> {
	(globalThis as unknown as { __LOXO_SUP_BRUT: unknown }).__LOXO_SUP_BRUT = raw;
	try {
		return await loadSupAip('/data/fr-supaip.json');
	} finally {
		(globalThis as unknown as { __LOXO_SUP_BRUT: unknown }).__LOXO_SUP_BRUT = null;
	}
}

function zoneStanding(sup: SupAip, zone: SupAipZone): ActivityRule[] {
	if (zone.standing.length === 0 || validityEmpty(sup)) return [];
	const { validFrom, validTo } = sup;
	return zone.standing.map((st): ActivityRule => {
		const r: ActivityRule = { ...st, mode: st.mode ?? 'firm', standing: true };
		if (validFrom && validTo) {
			r.date = validFrom;
			r.dateTo = validTo;
		} else if (validTo) {
			r.dateTo = validTo;
		} else if (validFrom) {
			const first = dayStartMs(validFrom);
			r.startMs = first === null ? undefined : dayOpenMs(first, r.civil);
		}
		return r;
	});
}

/** Les regles d'activite d'une zone, comme supaipVolumes les construit. */
export function activiteZone(sup: SupAip, zone: SupAipZone): ZoneActivity {
	const schedule = zoneSchedule(sup, zone);
	const standing = zoneStanding(sup, zone);
	if (schedule || standing.length > 0) {
		return {
			rules: [...(schedule ?? []).map((a): ActivityRule => ({ ...a, mode: a.mode ?? 'firm' })), ...standing],
			sun: supZoneSun(sup, zone),
		};
	}
	if (validityEmpty(sup)) return { rules: [] };
	const days = supDays(sup);
	const from = sup.validFrom ? dayStartMs(sup.validFrom) : null;
	const to = sup.validTo ? dayStartMs(sup.validTo) : null;
	return from != null || to != null
		? { rules: [{ mode: 'firm', startMs: from != null ? dayOpenMs(from, days) : 0,
			endMs: to != null ? dayCloseMs(to + DAY_MS, days) : Infinity }] }
		: { rules: [{ mode: 'unread' }] };
}

/** Etat d'une zone sur [deMs, aMs] : active, activable ou inactive, avec la
 *  periode en cause. Sans briefing NOTAM fourni, une zone « activable par
 *  NOTAM » reste activable : on ne la declare jamais inactive a l'aveugle. */
export function etatZone(act: ZoneActivity, deMs: number, aMs: number) {
	return resolveActivity({ rules: act.rules, sun: act.sun }, deMs, aMs);
}

export { nextChange };
