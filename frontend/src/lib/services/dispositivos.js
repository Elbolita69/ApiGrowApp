import { request } from './api.js';

const BASE = '/dispositivos';

// Ultimas lecturas de cada sensor y actuadores del invernadero.
export async function panel(greenhouseId) {
	return request(`${BASE}/panel/${greenhouseId}`);
}

// IDs de los invernaderos que tienen un ESP32 en linea.
export async function conectados() {
	return request(`${BASE}/conectados`);
}

// accion: 'encender' | 'apagar'. El ESP32 la aplica en su siguiente consulta.
export async function accion(actuatorId, accion) {
	return request(`${BASE}/actuadores/${actuatorId}/accion`, {
		method: 'POST',
		body: { accion }
	});
}
