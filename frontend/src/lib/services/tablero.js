import { request } from './api.js';
import { session } from '#lib/stores/session.svelte.js';

const BASE = '/tablero';

/**
 * URL publica del reporte de Power BI publicado.
 * Se configura por variable de entorno (frontend/.env) y nunca en el codigo.
 */
export function urlEmbed() {
	return import.meta.env.VITE_POWERBI_EMBED_URL ?? '';
}

export function hayEmbed() {
	return urlEmbed().length > 0;
}

export async function estado() {
	return request(`${BASE}/estado`);
}
