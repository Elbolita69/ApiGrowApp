function guardada(clave) {
	try {
		return (localStorage.getItem(clave) || '').trim();
	} catch {
		return '';
	}
}

// En la web la API se consume por el proxy de Vite ('/api').
// En la app movil se usa la URL base configurada (compilada o guardada
// por el usuario en el dispositivo).
const URL_FASTAPI = (guardada('growapp_api_base') || import.meta.env.VITE_API_URL || '').replace(/\/$/, '');
const URL_EXPRESS = (guardada('growapp_express_base') || import.meta.env.VITE_EXPRESS_URL || '').replace(/\/$/, '');

export const BASE_FASTAPI = URL_FASTAPI || '/api';
export const BASE_EXPRESS = URL_EXPRESS || '/api-express';

export const CLAVE_API_BASE = 'growapp_api_base';
export const CLAVE_EXPRESS_BASE = 'growapp_express_base';
