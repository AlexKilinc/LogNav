/* LogNavAK : remplace src/lib/data/fetchData.ts de Loxodrome. Le releve est
   deja en memoire (bloc SUP_GEO) : il n'y a rien a telecharger. */
export async function readDataJson<T>(_url: string): Promise<T> {
	return (globalThis as unknown as { __LOXO_SUP_BRUT: T }).__LOXO_SUP_BRUT;
}
export async function readDataJsonSoft<T>(_url: string): Promise<T | null> {
	return null;
}
