/* Ce que LogNavAK reprend du lecteur de NOTAM de Loxodrome. Compile par
   construire_notam.py en un seul bloc, window.LoxoNotam.
   - v.733 : la geometrie ecrite dans le texte (zones, positions, rayons,
     arcs, points « RDL .../... ARP ») ;
   - v.735 : ce qu'un NOTAM ferme ou change sur un terrain (aerodrome,
     pistes, distances declarees, carburant, frequences, services hors
     service) et la table francaise des Q-codes. */
export { parseNotams } from '$lib/notam/parser';
export { notamShapes } from '$lib/notam/geometry';
export { parseAerodromeClosure } from '$lib/notam/aerodromeClosure';
export { parseRunwayChange, closedRunwayEnds } from '$lib/notam/runwayChange';
export { parseDeclaredDistances } from '$lib/notam/declaredDistance';
export { parseFuelChange } from '$lib/notam/fuelChange';
export { parseFreqAssignments, allReplacements } from '$lib/notam/freqChange';
export { parseServiceClosure, isAuthoritativeClosure } from '$lib/notam/serviceClosure';
export { classifyServiceStatus } from '$lib/notam/serviceStatus';
export {
	isAerodromeQCode,
	isRunwayQCode,
	isDeclaredDistanceQCode,
	isFuelQCode,
	isFrequencyChangeQCode,
	isFlightInfoServiceQCode,
	isUnserviceableCondition,
	isRestoredCondition,
	isReplacedCondition,
} from '$lib/notam/qcode';
export { qcode as qcodeFr } from '$lib/i18n/fr/qcode';
