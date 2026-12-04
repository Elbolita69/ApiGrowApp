function guardada(clave) {
	try {
		return (localStorage.getItem(clave) || '').trim();
	} catch {
		return '';
	}
}

const URL_FASTAPI = (guardada('growapp_api_base') || import.meta.env.VITE_API_URL || '').replace(/\/$/, '');
const URL_EXPRESS = (guardada('growapp_express_base') || import.meta.env.VITE_EXPRESS_URL || '').replace(/\/$/, '');

export const BASE_FASTAPI = URL_FASTAPI || '/api';
export const BASE_EXPRESS = URL_EXPRESS || '/api-express';

export const CLAVE_API_BASE = 'growapp_api_base';
export const CLAVE_EXPRESS_BASE = 'growapp_express_base';
