/* Ce que LogNavAK reprend du lecteur de NOTAM de Loxodrome : la lecture de
   la geometrie ecrite dans le texte (zones, positions, rayons, arcs, points
   « RDL .../... ARP »). Compile par construire_notam.py. */
export { parseNotams } from '$lib/notam/parser';
export { notamShapes } from '$lib/notam/geometry';
