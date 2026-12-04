import { BASE_FASTAPI, request } from './api.js';
import { session } from '#lib/stores/session.svelte.js';

const BASE = '/reportes';

function query(criterios) {
	const params = new URLSearchParams();
	for (const [clave, valor] of Object.entries(criterios ?? {})) {
		if (valor === null || valor === undefined || valor === '') continue;
		params.set(clave, valor);
	}
	const cadena = params.toString();
	return cadena ? `?${cadena}` : '';
}

export async function buscar(criterios) {
	return request(`${BASE}/buscar${query(criterios)}`);
}

export async function opciones() {
	return request(`${BASE}/opciones`);
}

export async function enviar(criterios, destinatario, adjuntos) {
	return request(`${BASE}/enviar`, {
		method: 'POST',
		body: {
			...(criterios ?? {}),
			destinatario,
			adjuntos: adjuntos ?? ['pdf']
		}
	});
}

async function descargar(criterios, formato) {
	const url = `${BASE_FASTAPI}${BASE}/exportar${query({ ...(criterios ?? {}), formato })}`;
	const headers = {};
	if (session.token) headers.Authorization = `Bearer ${session.token}`;

	const res = await fetch(url, { headers });
	if (!res.ok) {
		let detalle = `Error ${res.status}: no se pudo generar el archivo.`;
		try {
			const cuerpo = await res.json();
			if (cuerpo?.detail) {
				detalle = typeof cuerpo.detail === 'string' ? cuerpo.detail : JSON.stringify(cuerpo.detail);
			}
		} catch {
		}
		throw new Error(detalle);
	}

	const blob = await res.blob();
	const disposicion = res.headers.get('content-disposition') ?? '';
	const coincidencia = /filename="?([^";]+)"?/i.exec(disposicion);
	const nombre = coincidencia ? coincidencia[1] : `reporte.${formato}`;
	return { blob, nombre };
}

export async function exportar(criterios, formato) {
	return descargar(criterios, formato);
}
