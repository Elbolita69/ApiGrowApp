export const COLORES = {
	alta: 'danger',
	media: 'warning',
	baja: 'secondary',
	activa: 'danger',
	reconocida: 'warning',
	resuelta: 'success',
	exitoso: 'success',
	parcial: 'warning',
	fallido: 'danger',
	activo: 'success',
	inactivo: 'secondary',
	creciendo: 'success',
	floracion: 'info',
	cosechado: 'primary',
	perdido: 'danger',
	administrador: 'warning',
	operador: 'info',
	agronomo: 'success',
	automatico: 'info',
	manual: 'secondary'
};

export const colorDe = (texto) => COLORES[String(texto).toLowerCase()] ?? 'secondary';

export function esc(valor) {
	return String(valor ?? '')
		.replace(/&/g, '&amp;')
		.replace(/</g, '&lt;')
		.replace(/>/g, '&gt;')
		.replace(/"/g, '&quot;')
		.replace(/'/g, '&#39;');
}

export const badgeHtml = (texto) => `<span class="badge text-bg-${colorDe(texto)}">${esc(texto)}</span>`;

// Toda la hora que ve el usuario es la de Colombia (UTC-5).
const ZONA = 'America/Bogota';

// La base de datos guarda los instantes en UTC: un valor sin zona
// (por ejemplo "2026-12-08T20:36:22") es UTC, y uno con offset ya trae el
// instante. En los dos casos se muestra en hora de Colombia.
function aFecha(v) {
	if (!v) return null;
	const s = String(v).trim();
	const tieneZona = /(?:Z|[+-]\d{2}:?\d{2})$/i.test(s);
	const d = new Date(tieneZona ? s : `${s}Z`);
	return Number.isNaN(d.getTime()) ? null : d;
}

export function fechaHora(v) {
	if (!v) return '';
	const d = aFecha(v);
	if (!d) return String(v);
	return d.toLocaleString('es-CO', { dateStyle: 'short', timeStyle: 'short', timeZone: ZONA });
}

export function fecha(v) {
	if (!v) return '';
	const [a, m, d] = String(v).slice(0, 10).split('-');
	return a && m && d ? `${d}/${m}/${a}` : String(v);
}

export const numero = (v) =>
	v === null || v === undefined || v === '' ? '' : new Intl.NumberFormat('es-CO', { maximumFractionDigits: 2 }).format(Number(v));

export function aInputFechaHora(v) {
	const d = aFecha(v);
	if (!d) return '';
	const partes = new Intl.DateTimeFormat('en-CA', {
		timeZone: ZONA,
		year: 'numeric',
		month: '2-digit',
		day: '2-digit',
		hour: '2-digit',
		minute: '2-digit',
		hour12: false
	}).formatToParts(d);
	const p = {};
	for (const { type, value } of partes) p[type] = value;
	const h = p.hour === '24' ? '00' : p.hour;
	return `${p.year}-${p.month}-${p.day}T${h}:${p.minute}`;
}
