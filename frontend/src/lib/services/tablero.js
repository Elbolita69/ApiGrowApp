import { request } from './api.js';
import { session } from '#lib/stores/session.svelte.js';

const BASE = '/tablero';

export function urlEmbed() {
	return import.meta.env.VITE_POWERBI_EMBED_URL ?? '';
}

export function hayEmbed() {
	return urlEmbed().length > 0;
}

export async function estado() {
	return request(`${BASE}/estado`);
}
