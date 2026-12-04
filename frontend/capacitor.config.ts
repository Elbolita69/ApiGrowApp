import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
	appId: 'co.growapp.movil',
	appName: 'GrowApp',
	webDir: 'build',
	server: {
		// La app se sirve como https://localhost y consume las APIs publicadas
		// en Render por HTTPS (no hay trafico http en claro).
		androidScheme: 'https'
	}
};

export default config;
