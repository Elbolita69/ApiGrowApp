import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
	appId: 'co.growapp.movil',
	appName: 'GrowApp',
	webDir: 'build',
	server: {
		androidScheme: 'https'
	}
};

export default config;
